import os
from functools import lru_cache

import psycopg
from fastembed import TextEmbedding
from pgvector.psycopg import register_vector

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://ops:ops@127.0.0.1:5544/ops")


def connect() -> psycopg.Connection:
    conn = psycopg.connect(DATABASE_URL)
    register_vector(conn)
    return conn


@lru_cache
def _model() -> TextEmbedding:
    return TextEmbedding("BAAI/bge-small-en-v1.5")  # runs locally, no API calls


def embed_documents(texts: list[str]):
    return list(_model().embed(texts))


def embed_query(text: str):
    return next(iter(_model().query_embed(text)))
