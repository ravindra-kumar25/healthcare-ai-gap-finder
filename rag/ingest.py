"""Document ingestion and embedding pipeline for clinical guidelines.

This module handles loading PDF/text documents, chunking, embedding,
and storing them in ChromaDB.
"""

import argparse
import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from langchain.document_loaders import PyPDFLoader, TextLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from tqdm import tqdm

from rag.vectorstore import VectorStore

logger = logging.getLogger(__name__)


class DocumentIngestor:
    """Handles document ingestion, chunking, and embedding for clinical guidelines.

    Supports PDF and text files, with configurable chunking strategy
    and embedding generation.
    """

    SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md"}

    def __init__(
        self,
        vectorstore: VectorStore,
        embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2",
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
    ) -> None:
        """Initialize document ingestor.

        Args:
            vectorstore: VectorStore instance for storing embeddings
            embedding_model: Model identifier for embeddings
            chunk_size: Size of text chunks in characters
            chunk_overlap: Overlap between chunks in characters
        """
        self.vectorstore = vectorstore
        self.embedding_model = embedding_model
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

        self._initialize_embedder()

        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", ". ", " ", ""],
        )
        logger.info(
            f"DocumentIngestor initialized with model: {embedding_model}"
        )

    def _initialize_embedder(self) -> None:
        """Initialize the embedding model.

        Uses sentence-transformers by default. Can be extended
        to support OpenAI embeddings.
        """
        try:
            from sentence_transformers import SentenceTransformer

            logger.info(f"Loading embedding model: {self.embedding_model}")
            self.embedder = SentenceTransformer(self.embedding_model)
            logger.info("Embedding model loaded successfully")

        except ImportError:
            logger.error("sentence-transformers not installed")
            raise
        except Exception as e:
            logger.error(f"Failed to load embedding model: {e}")
            raise

    def _load_document(self, file_path: Path) -> List[Dict[str, Any]]:
        """Load a single document file.

        Args:
            file_path: Path to the document

        Returns:
            List of document objects with content and metadata

        Raises:
            ValueError: If file type is not supported
        """
        if file_path.suffix.lower() not in self.SUPPORTED_EXTENSIONS:
            raise ValueError(
                f"Unsupported file type: {file_path.suffix}. "
                f"Supported: {self.SUPPORTED_EXTENSIONS}"
            )

        try:
            if file_path.suffix.lower() == ".pdf":
                loader = PyPDFLoader(str(file_path))
                docs = loader.load()
                logger.debug(f"Loaded PDF: {file_path.name} ({len(docs)} pages)")

            else:  # .txt or .md
                loader = TextLoader(str(file_path), encoding="utf-8")
                docs = loader.load()
                logger.debug(f"Loaded text file: {file_path.name}")

            return docs

        except Exception as e:
            logger.error(f"Failed to load document {file_path}: {e}")
            raise

    def _generate_chunk_id(
        self, source: str, chunk_idx: int
    ) -> str:
        """Generate a unique ID for a chunk.

        Args:
            source: Source document name
            chunk_idx: Chunk index

        Returns:
            Unique chunk ID
        """
        return f"{Path(source).stem}_{chunk_idx}"

    def ingest_directory(
        self,
        guidelines_dir: str,
        recursive: bool = True,
    ) -> Dict[str, Any]:
        """Ingest all documents from a directory.

        Args:
            guidelines_dir: Path to directory containing guidelines
            recursive: Whether to search subdirectories

        Returns:
            Dictionary with ingestion statistics
        """
        guidelines_path = Path(guidelines_dir)

        if not guidelines_path.exists():
            raise FileNotFoundError(f"Guidelines directory not found: {guidelines_dir}")

        # Find all supported files
        if recursive:
            files = list(guidelines_path.rglob("*"))
        else:
            files = list(guidelines_path.glob("*"))

        files = [
            f for f in files
            if f.is_file() and f.suffix.lower() in self.SUPPORTED_EXTENSIONS
        ]

        if not files:
            logger.warning(f"No supported files found in {guidelines_dir}")
            return {
                "total_documents": 0,
                "total_chunks": 0,
                "total_embeddings": 0,
                "files_processed": [],
            }

        logger.info(f"Found {len(files)} files to ingest")

        stats = {
            "total_documents": 0,
            "total_chunks": 0,
            "total_embeddings": 0,
            "files_processed": [],
        }

        for file_path in tqdm(files, desc="Ingesting documents"):
            try:
                file_stats = self.ingest_file(file_path)
                stats["total_documents"] += 1
                stats["total_chunks"] += file_stats["chunks"]
                stats["total_embeddings"] += file_stats["embeddings"]
                stats["files_processed"].append(
                    {
                        "filename": file_path.name,
                        "chunks": file_stats["chunks"],
                    }
                )
            except Exception as e:
                logger.error(f"Error ingesting {file_path}: {e}")
                continue

        logger.info(
            f"Ingestion complete: {stats['total_chunks']} chunks "
            f"from {stats['total_documents']} documents"
        )

        return stats

    def ingest_file(self, file_path: Path) -> Dict[str, int]:
        """Ingest a single file and store embeddings.

        Args:
            file_path: Path to the file to ingest

        Returns:
            Dictionary with chunk and embedding counts
        """
        file_path = Path(file_path)
        logger.info(f"Ingesting file: {file_path}")

        # Load document
        docs = self._load_document(file_path)

        # Split into chunks
        chunks = self.text_splitter.split_documents(docs)
        logger.debug(f"Split into {len(chunks)} chunks")

        if not chunks:
            logger.warning(f"No chunks created from {file_path}")
            return {"chunks": 0, "embeddings": 0}

        # Generate embeddings and metadata
        ids = []
        embeddings = []
        documents = []
        metadatas = []

        for idx, chunk in enumerate(chunks):
            chunk_id = self._generate_chunk_id(file_path.name, idx)
            chunk_text = chunk.page_content

            try:
                # Generate embedding
                embedding = self.embedder.encode(
                    chunk_text,
                    convert_to_numpy=False,
                )

                # Prepare metadata
                metadata = {
                    "source": str(file_path),
                    "source_name": file_path.name,
                    "chunk_index": idx,
                    "chunk_size": len(chunk_text),
                }

                # Add original document metadata if available
                if chunk.metadata:
                    metadata.update(chunk.metadata)

                ids.append(chunk_id)
                embeddings.append(embedding)
                documents.append(chunk_text)
                metadatas.append(metadata)

            except Exception as e:
                logger.error(f"Failed to embed chunk {chunk_id}: {e}")
                continue

        # Store in vector database
        if ids:
            self.vectorstore.add_documents(
                ids=ids,
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas,
            )
            logger.info(
                f"Stored {len(ids)} embeddings for {file_path.name}"
            )

        return {"chunks": len(ids), "embeddings": len(ids)}


def setup_logging(log_level: str = "INFO") -> None:
    """Configure logging for the ingestion process.

    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR)
    """
    logging.basicConfig(
        level=getattr(logging, log_level),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )


def main() -> None:
    """CLI interface for document ingestion."""
    parser = argparse.ArgumentParser(
        description="Ingest clinical guidelines into ChromaDB"
    )
    parser.add_argument(
        "--guidelines-dir",
        type=str,
        default="./rag/guidelines",
        help="Directory containing guideline documents",
    )
    parser.add_argument(
        "--db-path",
        type=str,
        default="./data/chromadb",
        help="Path to ChromaDB storage",
    )
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=1000,
        help="Character size for document chunks",
    )
    parser.add_argument(
        "--chunk-overlap",
        type=int,
        default=200,
        help="Character overlap between chunks",
    )
    parser.add_argument(
        "--embedding-model",
        type=str,
        default="sentence-transformers/all-MiniLM-L6-v2",
        help="Embedding model to use",
    )
    parser.add_argument(
        "--log-level",
        type=str,
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging level",
    )
    parser.add_argument(
        "--clear-existing",
        action="store_true",
        help="Clear existing embeddings before ingesting",
    )

    args = parser.parse_args()

    # Setup logging
    setup_logging(args.log_level)
    logger.info("Starting document ingestion pipeline")

    try:
        # Initialize vector store
        vectorstore = VectorStore(
            db_path=args.db_path,
            collection_name="clinical_guidelines",
        )

        # Clear if requested
        if args.clear_existing:
            logger.warning("Clearing existing embeddings")
            vectorstore.clear_collection()

        # Initialize ingestor
        ingestor = DocumentIngestor(
            vectorstore=vectorstore,
            embedding_model=args.embedding_model,
            chunk_size=args.chunk_size,
            chunk_overlap=args.chunk_overlap,
        )

        # Ingest directory
        stats = ingestor.ingest_directory(args.guidelines_dir)

        # Print summary
        print("\n" + "=" * 60)
        print("INGESTION SUMMARY")
        print("=" * 60)
        print(f"Total documents processed: {stats['total_documents']}")
        print(f"Total chunks created: {stats['total_chunks']}")
        print(f"Total embeddings stored: {stats['total_embeddings']}")

        if stats["files_processed"]:
            print("\nFiles processed:")
            for file_info in stats["files_processed"]:
                print(f"  - {file_info['filename']}: {file_info['chunks']} chunks")

        # Health check
        if vectorstore.health_check():
            collection_stats = vectorstore.get_collection_stats()
            print(f"\nVector store health: OK")
            print(f"Total documents in store: {collection_stats['document_count']}")
        else:
            print("\nVector store health: FAILED")

        print("=" * 60)

    except Exception as e:
        logger.error(f"Ingestion pipeline failed: {e}")
        raise


if __name__ == "__main__":
    main()
