"""Example usage of RAG layer components.

This script demonstrates how to use the RAG layer for document ingestion,
vector storage, and retrieval-augmented generation.
"""

import logging
from pathlib import Path

from rag.chain import RAGChainBuilder
from rag.config import get_config
from rag.ingest import DocumentIngestor
from rag.vectorstore import VectorStore


def setup_logging() -> None:
    """Configure logging for demo."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )


def demo_vectorstore() -> None:
    """Demonstrate vector store functionality."""
    print("\n" + "=" * 60)
    print("DEMO: Vector Store Operations")
    print("=" * 60)

    config = get_config()
    vectorstore = VectorStore(
        db_path=str(config.vectorstore.db_path),
        collection_name=config.vectorstore.collection_name,
    )

    # Check health
    print("\n1. Health Check:")
    is_healthy = vectorstore.health_check()
    print(f"   Vector store healthy: {is_healthy}")

    # Get statistics
    print("\n2. Collection Statistics:")
    stats = vectorstore.get_collection_stats()
    print(f"   Collection name: {stats['collection_name']}")
    print(f"   Document count: {stats['document_count']}")
    print(f"   Database path: {stats['db_path']}")

    # Add sample documents
    print("\n3. Adding Sample Documents:")
    sample_ids = ["cancer_screening_1", "diabetes_screening_1"]
    sample_embeddings = [
        [0.1, 0.2, 0.3, 0.4, 0.5],
        [0.5, 0.6, 0.7, 0.8, 0.9],
    ]
    sample_documents = [
        "Colorectal cancer screening is recommended for all adults ages 50-75",
        "Type 2 diabetes screening is recommended for adults 40-70 years with obesity",
    ]
    sample_metadatas = [
        {"source": "USPSTF_Cancer_Screening.pdf", "page": 45},
        {"source": "USPSTF_Diabetes_Screening.pdf", "page": 23},
    ]

    try:
        vectorstore.add_documents(
            ids=sample_ids,
            embeddings=sample_embeddings,
            documents=sample_documents,
            metadatas=sample_metadatas,
        )
        print(f"   Added {len(sample_ids)} sample documents")
    except Exception as e:
        print(f"   Error adding documents: {e}")

    # Search
    print("\n4. Similarity Search:")
    query_embedding = [0.1, 0.2, 0.3, 0.4, 0.5]  # Similar to first document
    try:
        results = vectorstore.similarity_search(
            embedding=query_embedding,
            top_k=2,
        )
        print(f"   Found {len(results)} matching documents:")
        for i, result in enumerate(results, 1):
            print(f"   {i}. {result['content'][:60]}...")
            print(f"      Source: {result['metadata']['source']}")
    except Exception as e:
        print(f"   Error searching: {e}")


def demo_document_ingestor() -> None:
    """Demonstrate document ingestor functionality."""
    print("\n" + "=" * 60)
    print("DEMO: Document Ingestion")
    print("=" * 60)

    config = get_config()

    # Check if guidelines directory exists
    guidelines_dir = Path(config.guidelines_dir)
    print(f"\n1. Guidelines Directory: {guidelines_dir}")
    print(f"   Exists: {guidelines_dir.exists()}")

    if not guidelines_dir.exists():
        print("\n   To set up:")
        print("   1. Create rag/guidelines/ directory")
        print("   2. Add PDF/text clinical guideline documents")
        print("   3. See rag/guidelines/README.md for download sources")
        return

    # List files
    supported_files = []
    for ext in DocumentIngestor.SUPPORTED_EXTENSIONS:
        supported_files.extend(guidelines_dir.glob(f"*{ext}"))

    print(f"\n2. Documents Found: {len(supported_files)}")
    for file in supported_files:
        print(f"   - {file.name} ({file.stat().st_size / 1024:.1f} KB)")

    if supported_files:
        print("\n3. Ingestion Setup:")
        print("   To ingest documents, run:")
        print("   $ python -m rag.ingest --guidelines-dir ./rag/guidelines/")
    else:
        print("\n   No documents found. Add PDF/text files to this directory.")


def demo_rag_chain() -> None:
    """Demonstrate RAG chain functionality."""
    print("\n" + "=" * 60)
    print("DEMO: RAG Chain")
    print("=" * 60)

    config = get_config()

    try:
        # Initialize vector store
        vectorstore = VectorStore(
            db_path=str(config.vectorstore.db_path),
        )

        # Check if vector store has documents
        stats = vectorstore.get_collection_stats()
        if stats["document_count"] == 0:
            print("\n⚠ Vector store is empty!")
            print("\nTo use RAG chain:")
            print("1. Prepare clinical guideline documents")
            print("2. Run: python -m rag.ingest --guidelines-dir ./rag/guidelines/")
            print("3. Try again")
            return

        print(f"\n1. Vector Store Status:")
        print(f"   Documents loaded: {stats['document_count']}")

        # Try to build RAG chain
        print("\n2. Building RAG Chain:")
        try:
            builder = RAGChainBuilder(vectorstore)
            chain = builder.build()
            print("   ✓ RAG chain built successfully")

            # Example queries
            print("\n3. Example Queries:")
            example_questions = [
                "What cancer screenings are recommended for adults over 50?",
                "What are the guidelines for diabetes screening?",
                "How should hypertension be managed?",
            ]

            for i, question in enumerate(example_questions, 1):
                print(f"\n   Q{i}: {question}")
                print(f"   Status: Ready to query (requires OPENAI_API_KEY)")

        except ImportError as e:
            print(f"   ✗ Missing dependency: {e}")
            print("   Install with: pip install -r requirements-rag.txt")

    except Exception as e:
        print(f"\n✗ Error: {e}")
        print("   Check logs for details")


def demo_configuration() -> None:
    """Demonstrate configuration management."""
    print("\n" + "=" * 60)
    print("DEMO: Configuration")
    print("=" * 60)

    config = get_config()

    print("\n1. Vector Store Configuration:")
    print(f"   Database path: {config.vectorstore.db_path}")
    print(f"   Collection name: {config.vectorstore.collection_name}")
    print(f"   Persist: {config.vectorstore.persist}")

    print("\n2. Embedding Configuration:")
    print(f"   Model: {config.embedding.model_name}")
    print(f"   Device: {config.embedding.device}")

    print("\n3. LLM Configuration:")
    print(f"   Backend: {config.llm.backend}")
    print(f"   Model: {config.llm.model_name}")
    print(f"   Temperature: {config.llm.temperature}")

    print("\n4. RAG Configuration:")
    print(f"   Top-K: {config.rag.top_k}")
    print(f"   Confidence threshold: {config.rag.confidence_threshold}")

    print("\n5. Setting from Environment Variables:")
    print("   CHROMADB_PATH - Vector store location")
    print("   EMBEDDING_MODEL - Embedding model name")
    print("   LLM_BACKEND - LLM backend (openai, ollama)")
    print("   OPENAI_API_KEY - OpenAI API key")


def demo_usage_examples() -> None:
    """Show code examples for common tasks."""
    print("\n" + "=" * 60)
    print("DEMO: Usage Examples")
    print("=" * 60)

    examples = {
        "Initialize Vector Store": """
from rag.vectorstore import VectorStore

vectorstore = VectorStore(db_path="./data/chromadb")
if vectorstore.health_check():
    print("Vector store ready")
""",
        "Ingest Documents": """
from rag.ingest import DocumentIngestor
from rag.vectorstore import VectorStore

vectorstore = VectorStore()
ingestor = DocumentIngestor(vectorstore)
stats = ingestor.ingest_directory("./rag/guidelines")
print(f"Ingested {stats['total_chunks']} chunks")
""",
        "Query RAG Chain": """
from rag.chain import RAGChainBuilder
from rag.vectorstore import VectorStore

vectorstore = VectorStore()
builder = RAGChainBuilder(vectorstore)
chain = builder.with_openai_llm().build()

response = chain.query("What cancer screenings are recommended?")
print(response['answer'])
for source in response['sources']:
    print(f"- {source['source_name']} (page {source['page']})")
""",
        "Configure Custom Settings": """
from rag.chain import RAGChainBuilder
from rag.vectorstore import VectorStore

vectorstore = VectorStore()
chain = RAGChainBuilder(vectorstore) \
    .with_ollama_llm(model_name="llama2") \
    .with_top_k(3) \
    .build()

response = chain.query("Your question here")
""",
    }

    for title, code in examples.items():
        print(f"\n{title}:")
        print("-" * 40)
        print(code.strip())


def main() -> None:
    """Run all demonstrations."""
    setup_logging()

    print("\n" + "=" * 60)
    print("RAG LAYER DEMONSTRATION")
    print("=" * 60)

    # Run demos
    demo_configuration()
    demo_vectorstore()
    demo_document_ingestor()
    demo_rag_chain()
    demo_usage_examples()

    print("\n" + "=" * 60)
    print("Next Steps:")
    print("=" * 60)
    print("""
1. Prepare clinical guidelines:
   - Create rag/guidelines/ directory
   - Add PDF/text documents (see rag/guidelines/README.md)

2. Ingest documents:
   python -m rag.ingest --guidelines-dir ./rag/guidelines/

3. Start Streamlit dashboard:
   streamlit run dashboard/app.py

4. Try the AI Advisor page!

For more information, see RAG_SETUP.md
    """)


if __name__ == "__main__":
    main()
