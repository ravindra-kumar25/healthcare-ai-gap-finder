# RAG Layer Quick Start Guide

Get the RAG system up and running in 5 minutes.

## Prerequisites

- Python 3.8+
- pip package manager
- ~500MB disk space for vector store

## Step 1: Install Dependencies (2 minutes)

```bash
cd /sessions/vigilant-happy-tesla/mnt/outputs/healthcare-ai-gap-finder

pip install -r requirements-rag.txt
```

## Step 2: Download Clinical Guidelines (1 minute)

Option A: Using the demo (no downloads needed):
- The system includes demo responses for testing

Option B: Add your own guidelines:

```bash
# Create guidelines directory
mkdir -p rag/guidelines

# Download USPSTF recommendations
# Visit: https://www.uspreventiveservicestaskforce.org/
# Save PDFs to rag/guidelines/

# Or place any clinical guideline PDFs here
```

See `rag/guidelines/README.md` for specific download links.

## Step 3: Ingest Documents (1 minute)

```bash
# If you added documents
python -m rag.ingest --guidelines-dir ./rag/guidelines/

# Or skip this if using demo mode
```

## Step 4: Verify Setup (30 seconds)

```bash
python examples/rag_demo.py
```

Should output configuration and vector store status.

## Step 5: Start Dashboard (30 seconds)

```bash
streamlit run dashboard/app.py
```

Navigate to:
- Local: http://localhost:8501
- Go to "AI Advisor" page in sidebar

## Demo Mode

The system includes built-in demo responses when no documents are loaded:

1. Enable "Demo Mode" in the AI Advisor sidebar
2. Try suggested questions
3. See example responses with citations

## Using in Code

```python
from rag.chain import RAGChainBuilder
from rag.vectorstore import VectorStore

# Initialize
vectorstore = VectorStore()
chain = RAGChainBuilder(vectorstore).with_openai_llm().build()

# Query (requires OPENAI_API_KEY environment variable)
response = chain.query("What cancer screenings are recommended?")

# Print answer
print(response['answer'])

# Print sources
for source in response['sources']:
    print(f"- {source['source_name']} (page {source['page']})")

# Print confidence
print(f"Confidence: {response['confidence']:.0%}")
```

## Configuration

### Set OpenAI API Key

```bash
export OPENAI_API_KEY="sk-..."
```

### Use Local LLM (Ollama)

```bash
# Install and start Ollama
# https://ollama.ai/

# Pull a model
ollama pull llama2

# Use in code
from rag.chain import RAGChainBuilder
from rag.vectorstore import VectorStore

vectorstore = VectorStore()
chain = RAGChainBuilder(vectorstore) \
    .with_ollama_llm(model_name="llama2") \
    .build()
```

### Adjust Settings

Environment variables:
```bash
export CHROMADB_PATH="./data/chromadb"
export LLM_TEMPERATURE="0.3"
export RAG_TOP_K="5"
```

## Common Tasks

### Add More Documents

```bash
# 1. Add PDFs to rag/guidelines/
# 2. Re-ingest
python -m rag.ingest --clear-existing --guidelines-dir ./rag/guidelines/

# 3. Restart dashboard
streamlit run dashboard/app.py
```

### Check Vector Store Status

```python
from rag.vectorstore import VectorStore

store = VectorStore()
print(store.health_check())
stats = store.get_collection_stats()
print(f"Documents: {stats['document_count']}")
```

### Run Tests

```bash
pytest tests/test_rag.py -v
```

### View Detailed Logs

```bash
export RAG_VERBOSE="true"
python examples/rag_demo.py
```

## Troubleshooting

### "No documents found" error

1. Check if documents are in `rag/guidelines/`
2. Run: `python -m rag.ingest --guidelines-dir ./rag/guidelines/`
3. Verify with: `python examples/rag_demo.py`

### OpenAI API error

```bash
# Verify API key is set
echo $OPENAI_API_KEY

# Test with direct API call
python -c "import openai; openai.api_key = 'sk-...'; print('OK')"
```

### Slow responses

1. Use local Ollama instead of OpenAI
2. Reduce `RAG_TOP_K`: `export RAG_TOP_K="3"`
3. Use faster embedding model: `--embedding-model sentence-transformers/all-MiniLM-L6-v2`

### Out of memory

- Use smaller embedding model
- Reduce `CHUNK_SIZE`
- Process documents in smaller batches

## Next Steps

1. Read `RAG_SETUP.md` for detailed configuration
2. See `rag/guidelines/README.md` for official guideline sources
3. Explore `examples/rag_demo.py` for more code examples
4. Review test cases in `tests/test_rag.py`

## Architecture Overview

```
User Question
    ↓
Embedding (SentenceTransformer)
    ↓
Vector Search (ChromaDB)
    ↓
Retrieved Documents
    ↓
LLM Prompt Chain (OpenAI/Ollama)
    ↓
Grounded Answer with Citations
```

## File Organization

```
healthcare-ai-gap-finder/
├── rag/
│   ├── __init__.py                    # Module exports
│   ├── vectorstore.py                 # ChromaDB wrapper
│   ├── ingest.py                      # Document ingestion
│   ├── chain.py                       # RAG chain
│   ├── config.py                      # Configuration
│   ├── guidelines/                    # Clinical documents
│   │   └── README.md                  # Download instructions
├── dashboard/pages/
│   └── ai_advisor.py                  # Streamlit Q&A interface
├── examples/
│   └── rag_demo.py                    # Demo script
├── tests/
│   └── test_rag.py                    # Unit tests
├── RAG_SETUP.md                       # Comprehensive guide
├── RAG_IMPLEMENTATION_SUMMARY.md      # Implementation details
├── QUICKSTART_RAG.md                  # This file
└── requirements-rag.txt               # Python dependencies
```

## Tips for Best Results

1. **Start with demo mode** to understand the interface
2. **Add official guidelines** from USPSTF, CDC, CMS
3. **Use temperature=0.3** for factual answers
4. **Test with real questions** before deployment
5. **Monitor confidence scores** - review low confidence answers
6. **Update guidelines regularly** as recommendations change
7. **Review source citations** to ensure accuracy

## Getting Help

- Check `RAG_SETUP.md` for detailed documentation
- Review code examples in `examples/`
- See test cases in `tests/`
- Check docstrings in source files for API details

## Summary

You now have a fully functional RAG system for answering healthcare questions using clinical guidelines!

**Key components:**
- Vector store for document search
- Document ingestion pipeline
- LLM integration for generation
- Streamlit dashboard for user interaction
- Demo mode for testing

**Next actions:**
1. ✓ Install dependencies
2. ✓ Run demo
3. → Add guidelines (optional)
4. → Ingest documents (optional)
5. → Start dashboard
6. → Ask questions!
