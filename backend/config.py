"""
Ayurvedic Intelligence System — Configuration
───────────────────────────────────────────────
Centralises every tuneable setting and secret.
Values are read from environment variables (or a .env file).
"""

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DATA_DIR = BASE_DIR / "data"


class Settings(BaseSettings):
    """Application-wide settings loaded from environment / .env file."""

    # ── Application ──────────────────────────────────────────────
    app_name: str = "Ayurvedic Intelligence System"
    app_version: str = "0.1.0"
    debug: bool = False

    # ── Groq LLM ─────────────────────────────────────────────────
    groq_api_key: str = Field(
        default="gsk_PLACEHOLDER",
        description="Groq Cloud API key for Llama-3 inference",
    )
    groq_model: str = Field(default="llama-3.3-70b-versatile")

    # ── FAISS (Vector Store) ─────────────────────────────────────
    faiss_index_path: str = Field(
        default=str(DEFAULT_DATA_DIR / "faiss_index"),
        description="Directory where the FAISS index is persisted",
    )

    # ── Embedding Model ──────────────────────────────────────────
    embedding_model_name: str = Field(
        default="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        description="HuggingFace model id for sentence embeddings",
    )

    # ── CORS (Frontend) ──────────────────────────────────────────
    cors_origins: list[str] = Field(
        default=["http://localhost:3000", "http://localhost:5173"],
        description="Allowed CORS origins for the React frontend",
    )

    # ── Paths / Misc ─────────────────────────────────────────────
    data_dir: str = Field(
        default=str(DEFAULT_DATA_DIR),
        description="Root directory for raw texts, chunks, etc.",
    )
    graph_taxonomy_path: str = Field(
        default=str(DEFAULT_DATA_DIR / "bootstrap" / "ayurvedic_taxonomy.json"),
        description="Bootstrap taxonomy JSON used to seed the knowledge graph.",
    )
    pubmed_manifest_path: str = Field(
        default=str(DEFAULT_DATA_DIR / "pubmed" / "papers.jsonl"),
        description="JSONL manifest written by the PubMed scraper.",
    )
    pubmed_corpus_dir: str = Field(
        default=str(DEFAULT_DATA_DIR / "corpus" / "pubmed"),
        description="Directory for text exports of scraped PubMed papers.",
    )

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


# Singleton instance — import this wherever settings are needed.
settings = Settings()
