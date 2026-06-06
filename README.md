# 📚 RAG × ベクトルDB 学習用サンプル（ドキュメントQ&Aボット）

「自分の資料を読み込ませて、質問すると資料に基づいて答えてくれる」ボットを、
**全部ローカル・無料・Docker一発起動**で動かしながら、RAGとベクトルDBの仕組みを理解するための教材です。

> 📖 **まず読むと理解が進むドキュメント**
> - [docs/01-rag-basics.md](docs/01-rag-basics.md) … RAGとベクトルDBとは何か（概念・よくある誤解の整理）
> - [docs/02-setup-on-new-device.md](docs/02-setup-on-new-device.md) … 別の端末で続きをやるときの手順

## 構成

| 役割 | 使うもの | どこで動く |
|---|---|---|
| ベクトルDB | **pgvector**（PostgreSQL拡張） | Dockerコンテナ |
| Web画面 | **Streamlit**（Pythonだけで画面が作れる） | Dockerコンテナ |
| 埋め込みモデル（文章→ベクトル） | **nomic-embed-text** | Mac本体のOllama |
| LLM（回答生成） | **llama3.2:3b** | Mac本体のOllama |

> LLMはMacのGPU(Metal)を使うと速いので、コンテナではなく**Mac本体のOllama**で動かし、
> コンテナの中のアプリから接続する構成にしています。

```
質問 ──▶ [埋め込みモデル] ──▶ ベクトル ──▶ pgvectorで近い文章を検索
                                                    │
              検索でヒットした文章 + 質問 ──▶ [LLM] ──▶ 回答
```

---

## セットアップ手順

### 0. 前提
- **Docker Desktop** が起動していること
- ディスクの空きが **5GB以上**（モデル＋イメージ用）あること

### 1. Ollama をMac本体にインストール
```bash
brew install ollama        # Homebrewが無ければ https://ollama.com からDLでもOK
```

### 2. Ollama を起動して、必要なモデルを2つ取得
```bash
ollama serve               # 別ターミナルで起動したままにする（既に動いていれば不要）

ollama pull nomic-embed-text   # 埋め込みモデル（約274MB）
ollama pull llama3.2:3b        # LLM（約2GB）
```
> 初回はダウンロードに少し時間がかかります。完了後 `ollama list` で2つ表示されればOK。

### 3. アプリを起動
このフォルダで：
```bash
docker compose up --build
```
初回はイメージのビルドで数分かかります。`You can now view your Streamlit app` と出れば成功。

### 4. ブラウザで開く
http://localhost:8501

1. 左サイドバーの **「📥 サンプル資料を取り込む」** を押す（文章がベクトル化されDBに保存される）
2. 右側の質問欄に入力して試す。例：
   - 「Studyspaceの平日の営業時間は？」
   - 「学生割引はありますか？」
   - 「スタンダードプランの料金は？」
   - 「カレーは持ち込めますか？」

検索でヒットした文章（＝LLMに渡す根拠）と、その類似度スコアも画面に表示されます。

### 終了
```bash
docker compose down          # 停止（データは残る）
docker compose down -v       # データも消して完全リセット
```

---

## 🔍 学びのポイント（ソースを読む順番）

| 見る場所 | 学べること |
|---|---|
| `rag.py` の `embed()` | 文章が「ベクトル(数値の並び)」に変わる瞬間 |
| `rag.py` の `chunk_text()` | なぜ長文を小さく分割するのか |
| `rag.py` の `search()` のSQL | `<=>`(距離演算子) と `ORDER BY ... LIMIT` で「近い順に取る」仕組み |
| `rag.py` の `generate_answer()` | 検索結果をプロンプトに詰めてLLMに渡す（RAGのRとG） |
| `init.sql` | `vector(768)` 型のテーブル定義 |

### DBの中身をSQLで直接覗いてみる（理解が深まります）
別ターミナルで：
```bash
docker compose exec db psql -U raguser -d ragdb
```
```sql
-- 何件保存されている？
SELECT COUNT(*) FROM documents;

-- 文章とベクトルの「最初のほう」を見てみる（ベクトルは長いので一部だけ）
SELECT id, source, left(content, 30) AS content_head,
       left(embedding::text, 60) AS embedding_head
FROM documents LIMIT 5;

-- 「営業時間」というキーワードに近い文章を、距離つきで手動検索
-- （本来は埋め込みモデルでベクトル化した値を使うが、雰囲気を見るだけ）
\q   -- 終了
```

---

## つまずいたら
- **回答欄でエラー / つながらない** → `ollama serve` が動いているか、`ollama list` に2モデルあるか確認。
- **回答が遅い** → 初回はモデルがメモリに載るため遅いです。2回目以降は速くなります。重ければ `llama3.2:3b` のままでOK、軽くしたい場合も同等が最軽量クラスです。
- **ディスク不足** → `docker system prune` で不要イメージを掃除できます。

## 次のステップ（興味が続いたら）
- チャンクサイズ(`chunk_text`の`size`)を変えて検索精度の変化を体感する
- 距離演算子を `<=>`(コサイン) から `<->`(ユークリッド) に変えて挙動を比べる
- 件数が増えたとき用に pgvector のインデックス(HNSW)を貼ってみる
- ベクトル検索の限界を感じたら **GraphRAG（Neo4j）** へ
