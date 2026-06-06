"""
db.py : PostgreSQL(pgvector)への接続だけを担当する小さなモジュール。
"""
import os
import psycopg2


def get_connection():
    """DBへの接続を1本作って返す。環境変数は docker-compose.yml で渡している。"""
    return psycopg2.connect(
        host=os.getenv("POSTGRES_HOST", "db"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.getenv("POSTGRES_DB", "ragdb"),
        user=os.getenv("POSTGRES_USER", "raguser"),
        password=os.getenv("POSTGRES_PASSWORD", "ragpass"),
    )
