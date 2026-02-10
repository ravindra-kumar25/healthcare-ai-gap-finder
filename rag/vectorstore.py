"""Vector store management for clinical guidelines using ChromaDB.

This module handles initialization, loading, and querying of ChromaDB collections
for clinical guideline embeddings.
"""

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

import chromadb
from chromadb.config import Settings

logger = logging.getLogger(__name__)


class VectorStore:
    """Manages ChromaDB vector store for clinical guidelines.

    Provides methods for initializing collections, similarity search,
    filtering by metadata, and health checks.
    """

    def __init__(
        self,
        db_path: str = "./data/chromadb",
        collection_name: str = "clinical_guidelines",
    ) -> None:
        """Initialize ChromaDB vector store.

        Args:
            db_path: Path to ChromaDB persistent storage directory
            collection_name: Name of the collection to use/create
        """
        self.db_path = Path(db_path)
        self.collection_name = collection_name
        self.client: Optional[chromadb.Client] = None
        self.collection: Optional[Any] = None

        self._initialize_db()

    def _initialize_db(self) -> None:
        """Initialize ChromaDB client and collection."""
        try:
            self.db_path.mkdir(parents=True, exist_ok=True)

            settings = Settings(
                chroma_db_impl="duckdb+parquet",
                persist_directory=str(self.db_path),
                anonymized_telemetry=False,
            )

            self.client = chromadb.Client(settings)
            logger.info(f"ChromaDB client initialized at {self.db_path}")

            # Get or create collection
            self.collection = self.client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"},
            )
            logger.info(
                f"Collection '{self.collection_name}' initialized/loaded"
            )

        except Exception as e:
            logger.error(f"Failed to initialize ChromaDB: {e}")
            raise

    def add_documents(
        self,
        ids: List[str],
        embeddings: List[List[float]],
        documents: List[str],
        metadatas: List[Dict[str, Any]],
    ) -> None:
        """Add documents to the collection.

        Args:
            ids: Unique document identifiers
            embeddings: Document embeddings (already computed)
            documents: Document text content
            metadatas: Document metadata dictionaries

        Raises:
            RuntimeError: If collection is not initialized
        """
        if not self.collection:
            raise RuntimeError("Collection not initialized")

        try:
            self.collection.add(
                ids=ids,
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas,
            )
            logger.info(f"Added {len(ids)} documents to collection")
        except Exception as e:
            logger.error(f"Failed to add documents: {e}")
            raise

    def similarity_search(
        self,
        embedding: List[float],
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """Perform similarity search in the vector store.

        Args:
            embedding: Query embedding vector
            top_k: Number of top results to return
            filters: Optional metadata filters for query

        Returns:
            List of search results with documents and metadata

        Raises:
            RuntimeError: If collection is not initialized
        """
        if not self.collection:
            raise RuntimeError("Collection not initialized")

        try:
            where_filter = filters if filters else None

            results = self.collection.query(
                query_embeddings=[embedding],
                n_results=top_k,
                where=where_filter,
            )

            # Transform results to structured format
            if not results or not results["documents"] or not results["documents"][0]:
                logger.debug("No documents found for query")
                return []

            output = []
            for i, doc in enumerate(results["documents"][0]):
                output.append(
                    {
                        "content": doc,
                        "metadata": results["metadatas"][0][i],
                        "distance": results["distances"][0][i],
                        "id": results["ids"][0][i],
                    }
                )

            logger.debug(f"Found {len(output)} similar documents")
            return output

        except Exception as e:
            logger.error(f"Similarity search failed: {e}")
            raise

    def similarity_search_by_text(
        self,
        query_text: str,
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """Similarity search using text query (requires external embedding).

        This method requires the caller to provide an embedding function.
        Prefer using similarity_search() with pre-computed embeddings.

        Args:
            query_text: Text to search for
            top_k: Number of top results to return
            filters: Optional metadata filters

        Returns:
            List of search results (requires embedding to be computed externally)
        """
        logger.debug(f"Text-based search called for: {query_text[:100]}")
        return []

    def get_collection_stats(self) -> Dict[str, Any]:
        """Get statistics about the current collection.

        Returns:
            Dictionary with collection statistics

        Raises:
            RuntimeError: If collection is not initialized
        """
        if not self.collection:
            raise RuntimeError("Collection not initialized")

        try:
            count = self.collection.count()
            return {
                "collection_name": self.collection_name,
                "document_count": count,
                "db_path": str(self.db_path),
            }
        except Exception as e:
            logger.error(f"Failed to get collection stats: {e}")
            raise

    def health_check(self) -> bool:
        """Check if vector store is healthy and accessible.

        Returns:
            True if healthy, False otherwise
        """
        try:
            if not self.collection:
                logger.warning("Collection not initialized")
                return False

            # Try to get stats as a health check
            stats = self.get_collection_stats()
            logger.info(
                f"Health check passed. Documents: {stats['document_count']}"
            )
            return True

        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return False

    def clear_collection(self) -> None:
        """Clear all documents from the collection.

        WARNING: This operation cannot be undone.
        """
        if not self.collection:
            raise RuntimeError("Collection not initialized")

        try:
            # Delete all documents by getting IDs and deleting them
            docs = self.collection.get()
            if docs and docs["ids"]:
                self.collection.delete(ids=docs["ids"])
                logger.warning(f"Cleared {len(docs['ids'])} documents from collection")
        except Exception as e:
            logger.error(f"Failed to clear collection: {e}")
            raise

    def close(self) -> None:
        """Close the ChromaDB connection."""
        try:
            if self.client:
                self.client.reset()
                logger.info("ChromaDB client closed")
        except Exception as e:
            logger.error(f"Error closing ChromaDB: {e}")
