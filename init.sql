-- ============================================================
--  DB起動時に一度だけ実行される初期化SQL
-- ============================================================

-- pgvector拡張を有効化する。これで「vector」という型と、
-- ベクトル同士の距離を測る演算子(<=> など)が使えるようになる。
CREATE EXTENSION IF NOT EXISTS vector;

-- 文章のかけら(チャンク)を1行=1チャンクで保存するテーブル。
--   content   : 元の文章そのもの
--   embedding : その文章をベクトル化した数値の並び(=座標)
--               nomic-embed-text は 768個の数値を返すので vector(768)
CREATE TABLE IF NOT EXISTS documents (
    id        SERIAL PRIMARY KEY,
    source    TEXT,            -- どのファイル由来か(出典表示用)
    content   TEXT,            -- 文章そのもの
    embedding vector(768)      -- 文章の意味を表す768次元のベクトル
);
