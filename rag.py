"""
rag.py : RAGの心臓部。ここを読めば「RAGとは何か」が全部わかるように書いています。

RAGの流れ(全体像):
  【準備(insert)】 文章 → 小さく分割 → 埋め込みモデルでベクトル化 → DBに保存
  【質問(search)】 質問 → ベクトル化 → DB内で「近いベクトル」を検索
  【回答(generate)】 検索で得た文章 + 質問 → LLM → 回答を生成
"""
import os
import requests

from db import get_connection

# --- 接続先やモデル名(docker-compose.yml の environment で渡している) ---
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://host.docker.internal:11434")
EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")  # 文章→ベクトル変換用
LLM_MODEL = os.getenv("LLM_MODEL", "llama3.2:3b")           # 回答生成用


# ============================================================
#  ① 埋め込み: 文章を「ベクトル(数値の並び)」に変換する
# ============================================================
def embed(text: str) -> list[float]:
    """
    1つの文章をOllamaの埋め込みモデルに渡し、ベクトルを受け取って返す。
    ※ここがRAGの肝。LLMではなく「埋め込みモデル」という別のAIが担当する。
    ※返ってくるのは [0.12, -0.34, ...] のような768個の数値。
    """
    res = requests.post(
        f"{OLLAMA_HOST}/api/embeddings",
        json={"model": EMBED_MODEL, "prompt": text},
        timeout=120,
    )
    res.raise_for_status()
    return res.json()["embedding"]


def _to_vector_literal(vec: list[float]) -> str:
    """Pythonのリストを、pgvectorが理解できる文字列 '[0.1,0.2,...]' に整える。"""
    return "[" + ",".join(str(x) for x in vec) + "]"


# ============================================================
#  ② 分割(チャンク化): 長い文章を検索しやすい小さな塊に切る
# ============================================================
def chunk_text(text: str, size: int = 300, overlap: int = 50) -> list[str]:
    """
    長文をそのままベクトル化すると意味がぼやけるので、小さく区切る。
    overlap(重なり)を持たせることで、区切り目で文脈が切れるのを防ぐ。
    ※学習用にあえて「文字数で切る」シンプル実装にしている。
    """
    chunks = []
    start = 0
    while start < len(text):
        end = start + size
        chunks.append(text[start:end])
        start = end - overlap   # 少し戻して重なりを作る
    return [c.strip() for c in chunks if c.strip()]


# ============================================================
#  ③ 保存(insert): 文章をベクトル化してDBに入れる
# ============================================================
def ingest_document(source: str, text: str) -> int:
    """1つの文書を分割→ベクトル化→DBへ保存。保存したチャンク数を返す。"""
    conn = get_connection()
    cur = conn.cursor()
    count = 0
    for chunk in chunk_text(text):
        vec = embed(chunk)                       # 文章 → ベクトル
        cur.execute(
            # embedding 列にベクトルを保存。%s::vector で型を vector に変換している
            "INSERT INTO documents (source, content, embedding) VALUES (%s, %s, %s::vector)",
            (source, chunk, _to_vector_literal(vec)),
        )
        count += 1
    conn.commit()
    cur.close()
    conn.close()
    return count


# ============================================================
#  ④ 検索(search): 質問に意味が近い文章をDBから取り出す
# ============================================================
def search(query: str, k: int = 3) -> list[tuple]:
    """
    質問をベクトル化し、DB内の全ベクトルとの「距離」を測って近い順にk件返す。
    返り値: [(source, content, similarity), ...]  similarityは1に近いほど類似。

    SQLの肝:
      embedding <=> %s   ← <=> は「コサイン距離」演算子(小さいほど近い)
      ORDER BY ... LIMIT ← 近い順に並べて上位k件だけ取る
    """
    qvec = _to_vector_literal(embed(query))      # 質問 → ベクトル(保存はしない!)
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT
            source,
            content,
            1 - (embedding <=> %s::vector) AS similarity  -- 距離→類似度(見やすく変換)
        FROM documents
        ORDER BY embedding <=> %s::vector                 -- 近い順に並べる
        LIMIT %s
        """,
        (qvec, qvec, k),
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows


# ============================================================
#  ⑤ 生成(generate): 検索結果を根拠にLLMが回答を作る
# ============================================================
def generate_answer(query: str, contexts: list[tuple]) -> str:
    """
    検索で得た文章(contexts)を「参考情報」としてプロンプトに詰め込み、
    LLMに質問と一緒に渡して回答を作らせる。これが "Retrieval-Augmented Generation"。
    """
    context_text = "\n\n".join(f"[出典: {src}]\n{content}" for src, content, _ in contexts)
    prompt = f"""あなたは親切なアシスタントです。以下の【参考情報】だけを根拠に、日本語で簡潔に質問へ答えてください。
参考情報に答えが見つからない場合は、推測せず「資料には記載がありません」と答えてください。

【参考情報】
{context_text}

【質問】
{query}

【回答】"""

    res = requests.post(
        f"{OLLAMA_HOST}/api/generate",
        json={"model": LLM_MODEL, "prompt": prompt, "stream": False},
        timeout=300,
    )
    res.raise_for_status()
    return res.json()["response"].strip()


# ============================================================
#  おまけ: DBの中身を数えたり消したり(画面の操作用)
# ============================================================
def count_documents() -> int:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM documents")
    n = cur.fetchone()[0]
    cur.close()
    conn.close()
    return n


def clear_documents() -> None:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM documents")
    conn.commit()
    cur.close()
    conn.close()
