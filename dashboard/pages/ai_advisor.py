"""Streamlit page for AI Advisor RAG Q&A interface.

Provides a chat-style interface for asking questions about clinical guidelines
with source citations and demo mode support.
"""

import logging
from pathlib import Path
from typing import Any, Dict, Optional

import streamlit as st

logger = logging.getLogger(__name__)


def get_rag_chain() -> Optional[Any]:
    """Get or initialize RAG chain from session state.

    Returns:
        RAGChain instance or None if not initialized
    """
    if "rag_chain" not in st.session_state:
        st.session_state.rag_chain = None

    return st.session_state.rag_chain


def initialize_rag_chain() -> None:
    """Initialize RAG chain with vector store and LLM."""
    try:
        from rag.chain import RAGChain, RAGChainBuilder
        from rag.vectorstore import VectorStore

        # Check if vector store has documents
        vectorstore = VectorStore(db_path="./data/chromadb")

        stats = vectorstore.get_collection_stats()
        if stats["document_count"] == 0:
            st.warning("No clinical guidelines loaded. Please ingest documents first.")
            return

        # Build RAG chain
        builder = RAGChainBuilder(vectorstore)
        builder.with_openai_llm(temperature=0.3)
        rag_chain = builder.build()

        st.session_state.rag_chain = rag_chain
        st.success(f"RAG chain initialized with {stats['document_count']} documents")

    except ImportError as e:
        st.error(f"Missing dependencies: {e}")
    except Exception as e:
        st.error(f"Error initializing RAG chain: {e}")
        logger.error(f"RAG initialization failed: {e}")


def get_demo_response(question: str) -> Dict[str, Any]:
    """Generate a demo response when vector store is not available.

    Args:
        question: User question

    Returns:
        Demo response dictionary
    """
    demo_responses = {
        "cancer screenings": {
            "answer": "According to USPSTF guidelines for cancer screening:\n\n"
            "- Colorectal Cancer: Screening recommended for adults ages 50-75\n"
            "- Breast Cancer: Biennial mammography for women ages 50-74\n"
            "- Cervical Cancer: Screening for women ages 21-65 every 3-5 years\n\n"
            "These recommendations are based on evidence of benefit and appropriate for rural healthcare settings with proper referral pathways.",
            "sources": [
                {
                    "source_name": "USPSTF_Screening_Guidelines.pdf",
                    "content": "USPSTF A and B Recommendations for Cancer Screening",
                    "page": 45,
                }
            ],
            "confidence": 0.85,
        },
        "diabetes screening": {
            "answer": "USPSTF recommends screening for type 2 diabetes in asymptomatic adults ages 40-70 years who are overweight or obese. The recommendation applies to: "
            "- HbA1c test, "
            "- Fasting plasma glucose test, "
            "- 2-hour plasma glucose test after an oral glucose load.\n\n"
            "For rural settings with limited lab capacity, consider mobile screening or partnership with regional labs.",
            "sources": [
                {
                    "source_name": "USPSTF_Diabetes_Screening.pdf",
                    "content": "Type 2 Diabetes Screening Recommendations",
                    "page": 23,
                }
            ],
            "confidence": 0.88,
        },
        "hypertension management": {
            "answer": "For hypertension management in resource-limited settings:\n\n"
            "1. Blood pressure measurement at each visit\n"
            "2. Lifestyle modifications: diet, exercise, weight loss\n"
            "3. First-line pharmacotherapy:\n"
            "   - ACE inhibitors or ARBs (especially if diabetic)\n"
            "   - Diuretics\n"
            "   - Calcium channel blockers\n\n"
            "Specialist consultation recommended for resistant hypertension or complications.",
            "sources": [
                {
                    "source_name": "CDC_Hypertension_Management.pdf",
                    "content": "Blood Pressure Management Guidelines",
                    "page": 12,
                }
            ],
            "confidence": 0.82,
        },
    }

    # Find matching response
    question_lower = question.lower()
    for key, response in demo_responses.items():
        if key in question_lower:
            return response

    # Default demo response
    return {
        "answer": "This is a demo response. To get real answers from clinical guidelines, "
        "please ingest your clinical guideline documents using the 'Ingest Guidelines' page.",
        "sources": [],
        "confidence": 0.0,
    }


def render_setup_instructions() -> None:
    """Render instructions for setting up the RAG system."""
    st.info(
        """
    The AI Advisor is currently in demo mode. To enable full functionality:

    1. **Prepare your guidelines**: Place PDF/text clinical guidelines in `rag/guidelines/`
    2. **Ingest documents**: Run the ingest pipeline:
       ```bash
       python -m rag.ingest --guidelines-dir ./rag/guidelines/
       ```
    3. **Verify setup**: Check the Ingest Guidelines page for status
    4. **Restart the app**: Reload this page to load the RAG chain

    **Suggested guidelines to add:**
    - USPSTF A and B Recommendations
    - CDC Clinical Practice Guidelines
    - CMS Preventive Services Guidelines
    """
    )


def render_suggested_questions() -> None:
    """Render suggested questions in sidebar."""
    st.sidebar.subheader("Suggested Questions")

    suggested = [
        "What cancer screenings are recommended for adults over 50?",
        "What are the USPSTF recommendations for diabetes screening?",
        "How should hypertension be managed in patients without access to specialists?",
        "What are the guidelines for cardiovascular disease prevention?",
        "How can rural clinics implement preventive care protocols?",
        "What screening intervals are recommended for chronic disease management?",
    ]

    st.sidebar.markdown("**Try asking about:**")
    for i, question in enumerate(suggested, 1):
        if st.sidebar.button(
            question,
            key=f"suggested_{i}",
            use_container_width=True,
        ):
            st.session_state.current_question = question
            st.rerun()


def render_source_citation(source: Dict[str, Any]) -> None:
    """Render a single source citation.

    Args:
        source: Source dictionary with document metadata
    """
    with st.container(border=True):
        col1, col2 = st.columns([3, 1])

        with col1:
            source_name = source.get("source_name", "Unknown Source")
            st.markdown(f"**{source_name}**")

            content = source.get("content", "")
            if content:
                st.caption(content[:200] + "..." if len(content) > 200 else content)

        with col2:
            page = source.get("page")
            if page is not None:
                st.caption(f"Page {page}")


def render_response(response: Dict[str, Any]) -> None:
    """Render the RAG response with sources and confidence.

    Args:
        response: Response dictionary from RAGChain.query()
    """
    # Answer
    st.markdown("### Answer")
    st.markdown(response["answer"])

    # Confidence
    confidence = response.get("confidence", 0.0)
    col1, col2, col3 = st.columns([2, 2, 2])

    with col1:
        confidence_pct = f"{confidence * 100:.0f}%"
        if confidence >= 0.8:
            st.success(f"✓ High Confidence: {confidence_pct}")
        elif confidence >= 0.6:
            st.info(f"⚠ Medium Confidence: {confidence_pct}")
        else:
            st.warning(f"⚠ Low Confidence: {confidence_pct}")

    with col2:
        num_sources = response.get("num_sources", 0)
        st.metric("Sources Used", num_sources)

    # Sources
    sources = response.get("sources", [])
    if sources:
        st.markdown("### Source Citations")
        for source in sources:
            render_source_citation(source)
    else:
        st.info("No source documents found for this query.")


def main() -> None:
    """Main Streamlit application."""
    st.set_page_config(
        page_title="AI Advisor",
        page_icon="🏥",
        layout="wide",
    )

    st.title("🏥 Clinical Guideline AI Advisor")
    st.markdown(
        "Ask questions about clinical guidelines for rural healthcare providers. "
        "Answers are grounded in evidence-based sources."
    )

    # Initialize session state
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    if "current_question" not in st.session_state:
        st.session_state.current_question = ""

    # Sidebar
    st.sidebar.title("Settings")

    # Suggested questions
    render_suggested_questions()

    st.sidebar.divider()

    # Demo mode
    demo_mode = st.sidebar.checkbox(
        "Demo Mode",
        value=False,
        help="Show example responses (use when guidelines not loaded)",
    )

    # Try to initialize RAG chain
    if not demo_mode:
        if st.sidebar.button("Load RAG Chain", use_container_width=True):
            initialize_rag_chain()
            st.rerun()

        rag_chain = get_rag_chain()

        if rag_chain is None:
            st.sidebar.warning("RAG chain not loaded. Click 'Load RAG Chain' to initialize.")
            render_setup_instructions()
            demo_mode = True  # Fall back to demo mode

    # Main chat interface
    st.divider()

    # Display chat history
    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # Question input
    col1, col2 = st.columns([4, 1])

    with col1:
        question = st.text_input(
            "Ask a clinical guideline question:",
            placeholder="e.g., What are the screening recommendations for colorectal cancer?",
            key="question_input",
            value=st.session_state.current_question,
        )

    with col2:
        submit_button = st.button("Ask", use_container_width=True)

    # Process question
    if submit_button and question:
        # Add question to chat
        st.session_state.chat_history.append(
            {
                "role": "user",
                "content": question,
            }
        )

        st.session_state.current_question = ""

        # Get response
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                if demo_mode:
                    response = get_demo_response(question)
                else:
                    rag_chain = get_rag_chain()
                    if rag_chain:
                        response = rag_chain.query(question)
                    else:
                        response = {
                            "answer": "RAG chain not initialized. Please click 'Load RAG Chain' in the sidebar.",
                            "sources": [],
                            "confidence": 0.0,
                        }

            # Render response
            render_response(response)

            # Add to chat history
            st.session_state.chat_history.append(
                {
                    "role": "assistant",
                    "content": f"**Answer:** {response['answer']}\n\n"
                    f"**Confidence:** {response.get('confidence', 0)*100:.0f}%",
                }
            )

        st.rerun()

    # Footer
    st.divider()
    st.caption(
        "AI Advisor uses clinical guidelines to provide evidence-based answers. "
        "Always verify with healthcare professionals for clinical decisions."
    )


if __name__ == "__main__":
    main()
