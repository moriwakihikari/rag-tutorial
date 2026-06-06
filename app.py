"""
app.py : Streamlit製の画面。Pythonを書くだけでWeb UIになる。
         「データ投入 → 質問 → 検索結果の表示 → 回答」の流れを目で見て体験できる。
"""
import glob

import streamlit as st

import rag

st.set_page_config(page_title="ドキュメントQ&Aボット", page_icon="📚", layout="wide")
st.title("📚 ドキュメントQ&Aボット (RAG学習用)")
st.caption("質問 → ベクトル検索(pgvector) → ローカルLLM(Ollama)が回答 という流れを体験できます")


def safe_count() -> int:
    """DBがまだ起動中だとエラーになるので、優しく0扱いにする。"""
    try:
        return rag.count_documents()
    except Exception as e:
        st.sidebar.error(f"DBに接続できません: {e}")
        return 0


# ------------------------------------------------------------
#  サイドバー: ① データを入れる (insert)
# ------------------------------------------------------------
with st.sidebar:
    st.header("① データを入れる")
    st.metric("DBに保存中のチャンク数", safe_count())

    if st.button("📥 サンプル資料を取り込む", use_container_width=True):
        files = sorted(glob.glob("sample_docs/*.md") + glob.glob("sample_docs/*.txt"))
        if not files:
            st.warning("sample_docs フォルダに資料がありません。")
        else:
            total = 0
            for f in files:
                with open(f, encoding="utf-8") as fp:
                    text = fp.read()
                n = rag.ingest_document(source=f, text=text)
                total += n
                st.write(f"・`{f}` → {n} チャンク保存")
            st.success(f"合計 {total} チャンクを保存しました(文章→ベクトル化→DB保存)")

    uploaded = st.file_uploader("自分のテキストを追加 (.txt / .md)", type=["txt", "md"])
    if uploaded is not None and st.button("このファイルを取り込む", use_container_width=True):
        text = uploaded.read().decode("utf-8")
        n = rag.ingest_document(source=uploaded.name, text=text)
        st.success(f"`{uploaded.name}` を {n} チャンク保存しました")

    st.divider()
    if st.button("🗑️ DBを空にする", use_container_width=True):
        rag.clear_documents()
        st.warning("全データを削除しました")


# ------------------------------------------------------------
#  メイン: ② 質問する (検索 → 生成)
# ------------------------------------------------------------
st.header("② 質問する")
query = st.text_input("質問を入力してください", placeholder="例: この資料の主題は何ですか？")
k = st.slider("検索する関連チャンク数 (k)", min_value=1, max_value=10, value=3,
              help="質問に近い文章を上位何件まで取ってくるか")

if query:
    if safe_count() == 0:
        st.error("先に左のサイドバーから資料を取り込んでください。")
    else:
        # --- 検索 ---
        with st.spinner("① 質問をベクトル化して、近い文章をDBから検索中..."):
            results = rag.search(query, k=k)

        st.subheader("🔎 ベクトル検索でヒットした文章")
        st.caption("これらをLLMに「参考情報」として渡します。類似度が高いほど質問に意味が近い文章です。")
        for i, (source, content, similarity) in enumerate(results, 1):
            with st.expander(f"#{i}　類似度 {similarity:.3f}　(出典: {source})"):
                st.write(content)

        # --- 生成 ---
        with st.spinner("② 取得した文章をもとに、ローカルLLMが回答を生成中..."):
            answer = rag.generate_answer(query, results)

        st.subheader("🤖 回答")
        st.write(answer)
