"""Configuration settings for RAG layer.

This module provides configuration management for RAG components
including vector store, embeddings, and LLM settings.
"""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass
class VectorStoreConfig:
    """Configuration for ChromaDB vector store."""

    db_path: str = field(
        default_factory=lambda: os.getenv(
            "CHROMADB_PATH", "./data/chromadb"
        )
    )
    collection_name: str = "clinical_guidelines"
    persist: bool = True
    anonymized_telemetry: bool = False


@dataclass
class EmbeddingConfig:
    """Configuration for embedding models."""

    model_name: str = field(
        default_factory=lambda: os.getenv(
            "EMBEDDING_MODEL",
            "sentence-transformers/all-MiniLM-L6-v2",
        )
    )
    device: str = field(
        default_factory=lambda: os.getenv("EMBEDDING_DEVICE", "cpu")
    )
    cache_folder: Optional[str] = field(
        default_factory=lambda: os.getenv("EMBEDDING_CACHE", None)
    )


@dataclass
class IngestConfig:
    """Configuration for document ingestion."""

    chunk_size: int = int(os.getenv("CHUNK_SIZE", "1000"))
    chunk_overlap: int = int(os.getenv("CHUNK_OVERLAP", "200"))
    batch_size: int = int(os.getenv("INGEST_BATCH_SIZE", "100"))
    recursive: bool = True
    supported_extensions: set = field(
        default_factory=lambda: {".pdf", ".txt", ".md"}
    )


@dataclass
class LLMConfig:
    """Configuration for Language Model."""

    backend: str = field(
        default_factory=lambda: os.getenv("LLM_BACKEND", "openai")
    )
    model_name: str = field(
        default_factory=lambda: os.getenv(
            "LLM_MODEL", "gpt-3.5-turbo"
        )
    )
    temperature: float = float(os.getenv("LLM_TEMPERATURE", "0.3"))
    max_tokens: Optional[int] = int(
        os.getenv("LLM_MAX_TOKENS", "1024")
    )
    api_key: Optional[str] = field(
        default_factory=lambda: os.getenv("OPENAI_API_KEY")
    )
    base_url: Optional[str] = field(
        default_factory=lambda: os.getenv(
            "OLLAMA_BASE_URL", "http://localhost:11434"
        )
    )


@dataclass
class RAGConfig:
    """Configuration for RAG chain."""

    top_k: int = int(os.getenv("RAG_TOP_K", "5"))
    enable_citations: bool = True
    confidence_threshold: float = 0.5
    include_metadata: bool = True
    verbose: bool = os.getenv("RAG_VERBOSE", "false").lower() == "true"


@dataclass
class AppConfig:
    """Top-level application configuration."""

    vectorstore: VectorStoreConfig = field(default_factory=VectorStoreConfig)
    embedding: EmbeddingConfig = field(default_factory=EmbeddingConfig)
    ingest: IngestConfig = field(default_factory=IngestConfig)
    llm: LLMConfig = field(default_factory=LLMConfig)
    rag: RAGConfig = field(default_factory=RAGConfig)

    # Paths
    project_root: Path = field(
        default_factory=lambda: Path(__file__).parent.parent
    )
    guidelines_dir: Path = field(
        default_factory=lambda: Path(
            os.getenv("GUIDELINES_DIR", "./rag/guidelines")
        )
    )

    def to_dict(self) -> dict:
        """Convert configuration to dictionary."""
        return {
            "vectorstore": self.vectorstore.__dict__,
            "embedding": self.embedding.__dict__,
            "ingest": self.ingest.__dict__,
            "llm": self.llm.__dict__,
            "rag": self.rag.__dict__,
            "paths": {
                "project_root": str(self.project_root),
                "guidelines_dir": str(self.guidelines_dir),
            },
        }


# Default configuration instance
config = AppConfig()


def get_config() -> AppConfig:
    """Get the default configuration.

    Returns:
        AppConfig instance
    """
    return config


def load_config_from_env() -> AppConfig:
    """Load configuration from environment variables.

    Returns:
        AppConfig instance with values from environment
    """
    return AppConfig()
