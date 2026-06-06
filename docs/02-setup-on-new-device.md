# 別の端末で続きをやるときの手順（引き継ぎメモ）

このプロジェクトを新しいPCで動かすための最短手順。詳しい説明はリポジトリ直下の `README.md` も参照。

## 前提として必要なもの
- **Docker**（Docker Desktop または OrbStack）が動いていること
- **Ollama**（ローカルLLM実行ツール）
- ディスク空き **5GB以上**（モデル＋イメージ用）

## 手順

### 1. リポジトリを取得
```bash
git clone https://github.com/moriwakihikari/rag-tutorial.git
cd rag-tutorial
```

### 2. Ollama を入れてモデルを取得
```bash
brew install ollama          # Homebrewが無ければ https://ollama.com からDL
ollama pull nomic-embed-text # 埋め込みモデル（約274MB）
ollama pull llama3.2:3b      # LLM（約2GB）
ollama list                  # 2つ表示されればOK
```
`ollama serve` が常駐していること（brew版は自動起動が多い。動いてなければ別ターミナルで `ollama serve`）。

### 3. 起動
```bash
docker compose up --build
```
`You can now view your Streamlit app` が出たら成功。

### 4. ブラウザで開く
http://localhost:8501
→ 左の「📥 サンプル資料を取り込む」→ 質問を入力して試す。

### 終了 / リセット
```bash
docker compose down      # 停止（DBデータは残る）
docker compose down -v   # データも消して完全リセット
```

---

## 接続情報（DBeaver や psql で中を覗くとき）

> ⚠️ ホストポートは **5434**（5432ではない）。元の開発機で5432/5433が別プロジェクトと衝突したため変更した。
> 新しい端末で衝突しないなら `docker-compose.yml` の `"5434:5432"` を `"5432:5432"` に戻してもよい。

| 項目 | 値 |
|---|---|
| Host | `localhost` |
| Port | `5434` |
| Database | `ragdb` |
| User | `raguser` |
| Password | `ragpass` |

psqlで覗く場合（コンテナ内に入る方法なのでポート番号は不要）:
```bash
docker compose exec db psql -U raguser -d ragdb
```
```sql
SELECT COUNT(*) FROM documents;                          -- 何件入ってる？
SELECT id, source, left(content,40), embedding FROM documents LIMIT 5;  -- ベクトルの現物を見る
```

---

## 構成のおさらい

| 役割 | 使うもの | どこで動く |
|---|---|---|
| ベクトルDB | pgvector (PostgreSQL拡張) | Dockerコンテナ |
| Web画面 | Streamlit | Dockerコンテナ |
| 埋め込み | nomic-embed-text | Mac本体のOllama |
| LLM | llama3.2:3b | Mac本体のOllama |

LLMはMac本体のOllamaで動かし、コンテナから `host.docker.internal:11434` で接続している
（MacのGPUを使えて速いため）。

---

## コードを変えたらGitHubへ
```bash
git add -A
git commit -m "変更内容"
git push
```
> 元の端末では `gh` のアカウントが `moriwakihikari` と `cin-moriwaki` の2つある。
> このリポジトリは `moriwakihikari` 側。pushでアカウントを間違えないよう注意。
