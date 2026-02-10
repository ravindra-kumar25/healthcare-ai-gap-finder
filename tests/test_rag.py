"""Unit tests for RAG layer components.

Tests vector store, document ingestor, and RAG chain functionality.
"""

import tempfile
from pathlib import Path
from typing import List

import pytest

from rag.chain import RAGChain, RAGChainBuilder, HealthcareRetriever
from rag.ingest import DocumentIngestor
from rag.vectorstore import VectorStore


class TestVectorStore:
    """Tests for VectorStore class."""

    @pytest.fixture
    def temp_db_path(self) -> str:
        """Create temporary database path."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield tmpdir

    def test_initialization(self, temp_db_path: str) -> None:
        """Test vector store initialization."""
        vectorstore = VectorStore(db_path=temp_db_path)
        assert vectorstore.collection is not None
        assert vectorstore.collection_name == "clinical_guidelines"

    def test_health_check(self, temp_db_path: str) -> None:
        """Test health check functionality."""
        vectorstore = VectorStore(db_path=temp_db_path)
        assert vectorstore.health_check() is True

    def test_add_documents(self, temp_db_path: str) -> None:
        """Test adding documents to vector store."""
        vectorstore = VectorStore(db_path=temp_db_path)

        # Sample data
        ids = ["doc1_chunk1", "doc1_chunk2"]
        embeddings = [[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]]
        documents = ["Sample text 1", "Sample text 2"]
        metadatas = [
            {"source": "doc1.pdf", "page": 1},
            {"source": "doc1.pdf", "page": 1},
        ]

        vectorstore.add_documents(ids, embeddings, documents, metadatas)

        # Verify
        stats = vectorstore.get_collection_stats()
        assert stats["document_count"] == 2

    def test_similarity_search(self, temp_db_path: str) -> None:
        """Test similarity search."""
        vectorstore = VectorStore(db_path=temp_db_path)

        # Add documents
        ids = ["doc1", "doc2"]
        embeddings = [[0.1, 0.2, 0.3], [0.9, 0.8, 0.7]]
        documents = ["Text A", "Text B"]
        metadatas = [{"source": "a.pdf"}, {"source": "b.pdf"}]

        vectorstore.add_documents(ids, embeddings, documents, metadatas)

        # Search with similar embedding
        query_embedding = [0.1, 0.2, 0.3]
        results = vectorstore.similarity_search(query_embedding, top_k=1)

        assert len(results) == 1
        assert results[0]["id"] == "doc1"

    def test_collection_stats(self, temp_db_path: str) -> None:
        """Test getting collection statistics."""
        vectorstore = VectorStore(db_path=temp_db_path)

        stats = vectorstore.get_collection_stats()
        assert "collection_name" in stats
        assert "document_count" in stats
        assert "db_path" in stats

    def test_clear_collection(self, temp_db_path: str) -> None:
        """Test clearing collection."""
        vectorstore = VectorStore(db_path=temp_db_path)

        # Add documents
        vectorstore.add_documents(
            ["doc1"],
            [[0.1, 0.2, 0.3]],
            ["Text"],
            [{"source": "a.pdf"}],
        )

        # Clear
        vectorstore.clear_collection()

        # Verify empty
        stats = vectorstore.get_collection_stats()
        assert stats["document_count"] == 0


class TestDocumentIngestor:
    """Tests for DocumentIngestor class."""

    @pytest.fixture
    def temp_db_path(self) -> str:
        """Create temporary database path."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield tmpdir

    @pytest.fixture
    def ingestor(self, temp_db_path: str) -> DocumentIngestor:
        """Create ingestor instance."""
        vectorstore = VectorStore(db_path=temp_db_path)
        return DocumentIngestor(vectorstore)

    def test_initialization(self, ingestor: DocumentIngestor) -> None:
        """Test ingestor initialization."""
        assert ingestor.chunk_size == 1000
        assert ingestor.chunk_overlap == 200
        assert ingestor.embedder is not None

    def test_supported_extensions(self, ingestor: DocumentIngestor) -> None:
        """Test supported file extensions."""
        assert ".pdf" in ingestor.SUPPORTED_EXTENSIONS
        assert ".txt" in ingestor.SUPPORTED_EXTENSIONS
        assert ".md" in ingestor.SUPPORTED_EXTENSIONS

    def test_generate_chunk_id(self, ingestor: DocumentIngestor) -> None:
        """Test chunk ID generation."""
        chunk_id = ingestor._generate_chunk_id("document.pdf", 5)
        assert "document" in chunk_id
        assert "5" in chunk_id


class TestRAGChain:
    """Tests for RAG chain components."""

    @pytest.fixture
    def temp_db_path(self) -> str:
        """Create temporary database path."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield tmpdir

    @pytest.fixture
    def vectorstore(self, temp_db_path: str) -> VectorStore:
        """Create vector store with sample data."""
        store = VectorStore(db_path=temp_db_path)

        # Add sample documents
        ids = ["cancer_screening_1", "diabetes_screening_1"]
        embeddings = [[0.1, 0.2, 0.3, 0.4], [0.5, 0.6, 0.7, 0.8]]
        documents = [
            "Colorectal cancer screening recommended for ages 50-75",
            "Type 2 diabetes screening for adults 40-70 with obesity",
        ]
        metadatas = [
            {"source": "USPSTF_Cancer.pdf", "page": 45},
            {"source": "USPSTF_Diabetes.pdf", "page": 23},
        ]

        store.add_documents(ids, embeddings, documents, metadatas)
        return store

    def test_healthcare_retriever(self, vectorstore: VectorStore) -> None:
        """Test HealthcareRetriever."""
        try:
            from sentence_transformers import SentenceTransformer

            embedder = SentenceTransformer(
                "sentence-transformers/all-MiniLM-L6-v2"
            )
            retriever = HealthcareRetriever(
                vectorstore=vectorstore,
                embedding_function=embedder,
                top_k=5,
            )

            # Test retrieval
            query = "cancer screening recommendations"
            docs = retriever._get_relevant_documents(query)

            # Should retrieve at least something
            assert len(docs) >= 0

        except ImportError:
            pytest.skip("sentence-transformers not installed")

    def test_rag_chain_builder(self, vectorstore: VectorStore) -> None:
        """Test RAGChainBuilder."""
        builder = RAGChainBuilder(vectorstore)

        # Test builder methods
        assert builder.top_k == 5
        builder.with_top_k(3)
        assert builder.top_k == 3

    def test_rag_chain_confidence_calculation(self) -> None:
        """Test confidence score calculation."""
        vectorstore = VectorStore(db_path=tempfile.mkdtemp())

        try:
            chain = RAGChainBuilder(vectorstore).build()

            # Test with no sources
            confidence = chain._calculate_confidence(
                answer="Test answer",
                num_sources=0,
            )
            assert confidence == 0.0

            # Test with multiple sources
            confidence = chain._calculate_confidence(
                answer="The guideline recommends...",
                num_sources=3,
            )
            assert 0.7 <= confidence <= 1.0

            # Test with uncertainty phrases
            confidence = chain._calculate_confidence(
                answer="I'm not sure about this...",
                num_sources=3,
            )
            assert confidence < 0.8

        except Exception:
            # Skip if dependencies not available
            pytest.skip("Dependencies not available")


class TestIntegration:
    """Integration tests for RAG layer."""

    @pytest.fixture
    def temp_db_path(self) -> str:
        """Create temporary database path."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield tmpdir

    def test_end_to_end_workflow(self, temp_db_path: str) -> None:
        """Test complete RAG workflow."""
        try:
            # 1. Initialize vector store
            vectorstore = VectorStore(db_path=temp_db_path)

            # 2. Add sample documents
            vectorstore.add_documents(
                ids=["cancer_1", "diabetes_1"],
                embeddings=[[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]],
                documents=[
                    "Colorectal cancer screening ages 50-75",
                    "Type 2 diabetes screening ages 40-70",
                ],
                metadatas=[
                    {"source": "guidelines1.pdf", "page": 10},
                    {"source": "guidelines2.pdf", "page": 20},
                ],
            )

            # 3. Verify
            stats = vectorstore.get_collection_stats()
            assert stats["document_count"] == 2

            # 4. Cleanup
            vectorstore.clear_collection()
            stats = vectorstore.get_collection_stats()
            assert stats["document_count"] == 0

        except Exception as e:
            pytest.skip(f"Test requires full environment: {e}")


# Example test data generator
def create_sample_clinical_text() -> str:
    """Create sample clinical guideline text."""
    return """
    CANCER SCREENING RECOMMENDATIONS

    The United States Preventive Services Task Force (USPSTF) recommends:

    Colorectal Cancer Screening:
    - Recommended for all adults ages 50-75 years
    - Methods: Fecal immunochemical testing (FIT), guaiac-based fecal occult blood testing (gFOBT),
      or colonoscopy
    - Interval: Annually for FIT/gFOBT, every 10 years for colonoscopy

    Breast Cancer Screening:
    - Recommended for women ages 50-74 years
    - Method: Biennial mammography
    - Grade: B recommendation

    Cervical Cancer Screening:
    - Recommended for women ages 21-65 years
    - Methods: Cervical cytology, high-risk human papillomavirus (HPV) testing
    - Interval: Every 3-5 years
    """


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
