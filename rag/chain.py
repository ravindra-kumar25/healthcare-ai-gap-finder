"""RAG chain for healthcare Q&A using clinical guidelines.

This module implements a RetrievalQA chain that answers questions
about clinical guidelines with proper citations and confidence indicators.
"""

import logging
from typing import Any, Dict, List, Optional

from langchain.callbacks.manager import CallbackManager
from langchain.callbacks.streaming_stdout import StreamingStdOutCallbackHandler
from langchain.chains import RetrievalQA
from langchain.llms.base import LLM
from langchain.prompts import PromptTemplate
from langchain.retrievers import BaseRetriever
from langchain.schema import Document
from rag.vectorstore import VectorStore

logger = logging.getLogger(__name__)


class HealthcareRetriever(BaseRetriever):
    """Custom retriever for healthcare guidelines from ChromaDB.

    Wraps VectorStore to provide LangChain-compatible retriever interface.
    """

    def __init__(
        self,
        vectorstore: VectorStore,
        embedding_function: Any,
        top_k: int = 5,
    ) -> None:
        """Initialize healthcare retriever.

        Args:
            vectorstore: ChromaDB vector store instance
            embedding_function: Function to embed query text
            top_k: Number of documents to retrieve
        """
        super().__init__()
        self.vectorstore = vectorstore
        self.embedding_function = embedding_function
        self.top_k = top_k

    def _get_relevant_documents(self, query: str) -> List[Document]:
        """Retrieve relevant documents for a query.

        Args:
            query: Query text

        Returns:
            List of relevant documents
        """
        try:
            # Embed the query
            query_embedding = self.embedding_function.encode(
                query,
                convert_to_numpy=False,
            )

            # Search vector store
            results = self.vectorstore.similarity_search(
                embedding=query_embedding,
                top_k=self.top_k,
            )

            # Convert to LangChain Document format
            documents = []
            for result in results:
                doc = Document(
                    page_content=result["content"],
                    metadata=result["metadata"],
                )
                documents.append(doc)

            logger.debug(f"Retrieved {len(documents)} documents for query")
            return documents

        except Exception as e:
            logger.error(f"Error retrieving documents: {e}")
            return []

    async def _aget_relevant_documents(self, query: str) -> List[Document]:
        """Async version of document retrieval.

        Args:
            query: Query text

        Returns:
            List of relevant documents
        """
        return self._get_relevant_documents(query)


class RAGChain:
    """RAG chain for healthcare clinical guideline Q&A.

    Combines retrieval of relevant documents with LLM-based generation
    to provide grounded answers with citations.
    """

    # Healthcare-specific prompt template
    HEALTHCARE_PROMPT_TEMPLATE = """You are a healthcare AI advisor helping rural healthcare providers and patients understand clinical guidelines.

Your role is to:
1. Answer questions using ONLY the provided clinical guidelines and evidence
2. Always cite the specific guideline or source document
3. Be clear about what you know and what you don't
4. Provide practical advice suited to resource-limited settings
5. Admit uncertainty rather than speculate

If the guidelines don't contain relevant information, say: "I don't have relevant guidelines for this question. Please consult with a healthcare provider."

Context from clinical guidelines:
{context}

Question: {question}

Answer: Provide a clear, evidence-based answer with specific citations to the guidelines above."""

    def __init__(
        self,
        vectorstore: VectorStore,
        llm: Optional[LLM] = None,
        embedding_function: Optional[Any] = None,
        top_k: int = 5,
        temperature: float = 0.3,
    ) -> None:
        """Initialize RAG chain.

        Args:
            vectorstore: ChromaDB vector store instance
            llm: LangChain LLM instance (uses OpenAI by default)
            embedding_function: Function to embed text (uses sentence-transformers by default)
            top_k: Number of documents to retrieve
            temperature: LLM temperature for response generation
        """
        self.vectorstore = vectorstore
        self.top_k = top_k
        self.temperature = temperature

        # Initialize embedding function
        if embedding_function is None:
            try:
                from sentence_transformers import SentenceTransformer

                embedding_function = SentenceTransformer(
                    "sentence-transformers/all-MiniLM-L6-v2"
                )
                logger.info("Initialized default embedding model")
            except ImportError:
                logger.error("sentence-transformers not installed")
                raise

        self.embedding_function = embedding_function

        # Initialize LLM
        if llm is None:
            llm = self._get_default_llm()

        self.llm = llm

        # Create retriever
        self.retriever = HealthcareRetriever(
            vectorstore=vectorstore,
            embedding_function=embedding_function,
            top_k=top_k,
        )

        # Create prompt
        self.prompt = PromptTemplate(
            input_variables=["context", "question"],
            template=self.HEALTHCARE_PROMPT_TEMPLATE,
        )

        # Create RAG chain
        self._create_chain()
        logger.info("RAG chain initialized successfully")

    def _get_default_llm(self) -> LLM:
        """Get default LLM (OpenAI).

        Returns:
            LangChain LLM instance
        """
        try:
            from langchain.llms import OpenAI

            logger.info("Using OpenAI as default LLM")
            return OpenAI(
                temperature=self.temperature,
                model_name="gpt-3.5-turbo",
            )
        except ImportError:
            logger.error("OpenAI not available. Install with: pip install openai")
            raise

    def _create_chain(self) -> None:
        """Create the RetrievalQA chain."""
        try:
            self.chain = RetrievalQA.from_chain_type(
                llm=self.llm,
                chain_type="stuff",
                retriever=self.retriever,
                return_source_documents=True,
                chain_type_kwargs={"prompt": self.prompt},
                verbose=False,
            )
            logger.debug("RetrievalQA chain created")
        except Exception as e:
            logger.error(f"Failed to create RAG chain: {e}")
            raise

    def query(self, question: str) -> Dict[str, Any]:
        """Answer a healthcare question using the RAG chain.

        Args:
            question: Question about clinical guidelines

        Returns:
            Dictionary with answer, sources, and confidence
        """
        try:
            logger.info(f"Processing question: {question[:100]}")

            # Run the chain
            result = self.chain({"query": question})

            # Extract answer and sources
            answer = result.get("result", "").strip()
            source_docs = result.get("source_documents", [])

            # Parse sources
            sources = self._parse_sources(source_docs)

            # Calculate confidence
            confidence = self._calculate_confidence(
                answer=answer,
                num_sources=len(sources),
            )

            response = {
                "answer": answer,
                "sources": sources,
                "confidence": confidence,
                "num_sources": len(sources),
            }

            logger.debug(f"Generated response with {len(sources)} sources")
            return response

        except Exception as e:
            logger.error(f"Error processing question: {e}")
            return {
                "answer": f"Error processing question: {str(e)}",
                "sources": [],
                "confidence": 0.0,
                "num_sources": 0,
            }

    def _parse_sources(self, source_docs: List[Document]) -> List[Dict[str, Any]]:
        """Parse source documents into structured format.

        Args:
            source_docs: List of source documents

        Returns:
            List of source dictionaries with content and metadata
        """
        sources = []

        for doc in source_docs:
            source_entry = {
                "content": doc.page_content,
                "source": doc.metadata.get("source", "Unknown"),
                "source_name": doc.metadata.get("source_name", "Unknown"),
                "page": doc.metadata.get("page", None),
                "chunk_index": doc.metadata.get("chunk_index", None),
            }
            sources.append(source_entry)

        return sources

    def _calculate_confidence(
        self,
        answer: str,
        num_sources: int,
    ) -> float:
        """Calculate confidence score for the answer.

        Args:
            answer: Generated answer
            num_sources: Number of source documents used

        Returns:
            Confidence score between 0.0 and 1.0
        """
        # Base confidence from number of sources
        if num_sources == 0:
            return 0.0
        elif num_sources == 1:
            base_confidence = 0.6
        elif num_sources <= 3:
            base_confidence = 0.8
        else:
            base_confidence = 0.95

        # Reduce confidence if answer mentions uncertainty
        uncertainty_phrases = [
            "i don't know",
            "i'm not sure",
            "unclear",
            "uncertain",
            "may",
            "might",
            "could",
        ]

        answer_lower = answer.lower()
        for phrase in uncertainty_phrases:
            if phrase in answer_lower:
                base_confidence *= 0.8
                break

        return min(base_confidence, 1.0)

    def batch_query(
        self,
        questions: List[str],
    ) -> List[Dict[str, Any]]:
        """Answer multiple questions.

        Args:
            questions: List of questions

        Returns:
            List of responses
        """
        responses = []
        for question in questions:
            response = self.query(question)
            responses.append(response)

        return responses


class RAGChainBuilder:
    """Builder for creating RAG chain with various configurations."""

    def __init__(self, vectorstore: VectorStore) -> None:
        """Initialize builder.

        Args:
            vectorstore: ChromaDB vector store instance
        """
        self.vectorstore = vectorstore
        self.llm: Optional[LLM] = None
        self.embedding_function: Optional[Any] = None
        self.top_k = 5
        self.temperature = 0.3

    def with_openai_llm(
        self,
        model_name: str = "gpt-3.5-turbo",
        temperature: Optional[float] = None,
        api_key: Optional[str] = None,
    ) -> "RAGChainBuilder":
        """Configure OpenAI LLM.

        Args:
            model_name: OpenAI model name
            temperature: Temperature for response generation
            api_key: OpenAI API key (uses env var if not provided)

        Returns:
            Self for chaining
        """
        try:
            from langchain.llms import OpenAI

            kwargs = {"model_name": model_name}
            if temperature is not None:
                kwargs["temperature"] = temperature
                self.temperature = temperature
            if api_key:
                kwargs["openai_api_key"] = api_key

            self.llm = OpenAI(**kwargs)
            logger.info(f"Configured OpenAI LLM: {model_name}")

        except ImportError:
            logger.error("OpenAI not available")
            raise

        return self

    def with_ollama_llm(
        self,
        model_name: str = "llama2",
        base_url: str = "http://localhost:11434",
        temperature: Optional[float] = None,
    ) -> "RAGChainBuilder":
        """Configure Ollama LLM for local inference.

        Args:
            model_name: Ollama model name
            base_url: Ollama server URL
            temperature: Temperature for response generation

        Returns:
            Self for chaining
        """
        try:
            from langchain.llms import Ollama

            kwargs = {
                "model": model_name,
                "base_url": base_url,
            }
            if temperature is not None:
                kwargs["temperature"] = temperature
                self.temperature = temperature

            self.llm = Ollama(**kwargs)
            logger.info(f"Configured Ollama LLM: {model_name}")

        except ImportError:
            logger.error("Ollama not available")
            raise

        return self

    def with_top_k(self, top_k: int) -> "RAGChainBuilder":
        """Set number of documents to retrieve.

        Args:
            top_k: Number of documents

        Returns:
            Self for chaining
        """
        self.top_k = top_k
        return self

    def with_embedding_function(self, embedding_function: Any) -> "RAGChainBuilder":
        """Set custom embedding function.

        Args:
            embedding_function: Function that takes text and returns embeddings

        Returns:
            Self for chaining
        """
        self.embedding_function = embedding_function
        return self

    def build(self) -> RAGChain:
        """Build the RAG chain.

        Returns:
            Configured RAGChain instance
        """
        return RAGChain(
            vectorstore=self.vectorstore,
            llm=self.llm,
            embedding_function=self.embedding_function,
            top_k=self.top_k,
            temperature=self.temperature,
        )
