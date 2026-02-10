# RAG Layer Setup and Usage Guide

## Overview

The RAG (Retrieval-Augmented Generation) layer enables the healthcare AI gap finder to answer natural language questions about clinical guidelines. It combines document retrieval with LLM-based generation to provide grounded, evidence-based answers with proper citations.

## Architecture

```
User Question
    ↓
Query Embedding (SentenceTransformer)
    ↓
Vector Store Search (ChromaDB)
    ↓
Retrieved Documents + Context
    ↓
LLM Prompt Chain (OpenAI/Ollama)
    ↓
Grounded Answer with Citations
```

## Components

### 1. Vector Store (`rag/vectorstore.py`)

**Class:** `VectorStore`

Manages persistent ChromaDB collection for clinical guideline embeddings.

**Key Methods:**
- `__init__()`: Initialize database at specified path
- `add_documents()`: Store embeddings and documents
- `similarity_search()`: Find relevant documents by vector similarity
- `get_collection_stats()`: Get database statistics
- `health_check()`: Verify vector store health
- `clear_collection()`: Reset all documents

**Configuration:**
```python
from rag.vectorstore import VectorStore

vectorstore = VectorStore(
    db_path="./data/chromadb",
    collection_name="clinical_guidelines"
)

# Verify health
if vectorstore.health_check():
    stats = vectorstore.get_collection_stats()
    print(f"Documents: {stats['document_count']}")
```

### 2. Document Ingestor (`rag/ingest.py`)

**Class:** `DocumentIngestor`

Handles document loading, chunking, embedding, and storage.

**Key Methods:**
- `ingest_directory()`: Process all documents in a directory
- `ingest_file()`: Process a single document
- `_load_document()`: Load PDF or text file
- `_generate_embeddings()`: Create vector embeddings

**Supported Formats:**
- PDF (.pdf) - requires PyPDF2
- Text (.txt)
- Markdown (.md)

**Usage:**

```python
from rag.ingest import DocumentIngestor
from rag.vectorstore import VectorStore

vectorstore = VectorStore()
ingestor = DocumentIngestor(
    vectorstore=vectorstore,
    embedding_model="sentence-transformers/all-MiniLM-L6-v2",
    chunk_size=1000,
    chunk_overlap=200
)

# Ingest all documents
stats = ingestor.ingest_directory("./rag/guidelines")
print(f"Processed {stats['total_chunks']} chunks")
```

**CLI Usage:**

```bash
# Basic ingestion
python -m rag.ingest --guidelines-dir ./rag/guidelines/

# Advanced options
python -m rag.ingest \
    --guidelines-dir ./rag/guidelines/ \
    --db-path ./data/chromadb \
    --chunk-size 1000 \
    --chunk-overlap 200 \
    --embedding-model sentence-transformers/all-MiniLM-L6-v2 \
    --log-level INFO \
    --clear-existing

# Options:
#   --guidelines-dir PATH          Directory with guideline PDFs (default: ./rag/guidelines/)
#   --db-path PATH                 ChromaDB storage path (default: ./data/chromadb)
#   --chunk-size INT               Text chunk size (default: 1000)
#   --chunk-overlap INT            Overlap between chunks (default: 200)
#   --embedding-model STR          Embedding model name (default: all-MiniLM-L6-v2)
#   --log-level {DEBUG,INFO,WARNING,ERROR}  Logging level
#   --clear-existing               Clear before ingesting
```

### 3. RAG Chain (`rag/chain.py`)

**Classes:**
- `HealthcareRetriever`: LangChain-compatible retriever for ChromaDB
- `RAGChain`: Main RAG chain for question-answering
- `RAGChainBuilder`: Builder pattern for flexible configuration

**Key Methods:**

```python
from rag.chain import RAGChain, RAGChainBuilder
from rag.vectorstore import VectorStore

# Initialize with builder pattern
vectorstore = VectorStore()
builder = RAGChainBuilder(vectorstore)

# Option 1: OpenAI LLM
chain = builder \
    .with_openai_llm(model_name="gpt-3.5-turbo", temperature=0.3) \
    .with_top_k(5) \
    .build()

# Option 2: Ollama for local inference
chain = builder \
    .with_ollama_llm(model_name="llama2", base_url="http://localhost:11434") \
    .with_top_k(5) \
    .build()

# Query
response = chain.query("What cancer screenings are recommended for adults over 50?")

# Response structure:
# {
#     "answer": "...",
#     "sources": [
#         {
#             "content": "...",
#             "source": "path/to/document.pdf",
#             "source_name": "document.pdf",
#             "page": 45,
#             "chunk_index": 3
#         }
#     ],
#     "confidence": 0.85,
#     "num_sources": 3
# }
```

**Prompting Strategy:**

The RAG chain uses a healthcare-specific prompt template:

```
You are a healthcare AI advisor helping rural healthcare providers and patients understand clinical guidelines.

Your role is to:
1. Answer questions using ONLY the provided clinical guidelines and evidence
2. Always cite the specific guideline or source document
3. Be clear about what you know and what you don't
4. Provide practical advice suited to resource-limited settings
5. Admit uncertainty rather than speculate

If the guidelines don't contain relevant information, say: "I don't have relevant guidelines for this question. Please consult with a healthcare provider."
```

**Confidence Calculation:**

The confidence score (0.0-1.0) is calculated based on:
- Number of source documents (more = higher confidence)
- Uncertainty language in the answer (reduces confidence)
- Quality of retrieval match

## Installation

### Requirements

```txt
langchain>=0.0.300
chromadb>=0.3.21
sentence-transformers>=2.2.0
openai>=0.27.0  # For OpenAI LLM
pypdf>=3.8.0    # For PDF support
tqdm>=4.65.0    # For progress bars
```

### Setup Steps

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Prepare guidelines directory:**
   ```bash
   mkdir -p rag/guidelines
   # Add PDF/text files here
   ```

3. **Download clinical guidelines:**
   - See `rag/guidelines/README.md` for sources
   - Recommended: USPSTF, CDC, CMS guidelines

4. **Ingest documents:**
   ```bash
   python -m rag.ingest --guidelines-dir ./rag/guidelines/
   ```

5. **Verify setup:**
   ```bash
   python -c "
   from rag.vectorstore import VectorStore
   store = VectorStore()
   print('Health check:', store.health_check())
   print('Documents:', store.get_collection_stats())
   "
   ```

## Usage in Streamlit Dashboard

The RAG chain is integrated into the dashboard via the AI Advisor page.

**File:** `dashboard/pages/ai_advisor.py`

**Features:**
- Chat-style interface
- Suggested questions sidebar
- Source citations with page numbers
- Confidence indicators
- Demo mode (when guidelines not loaded)
- Setup instructions

**Starting the dashboard:**
```bash
streamlit run dashboard/app.py
```

## Configuration

### Environment Variables

```bash
# OpenAI API Key (required for GPT models)
export OPENAI_API_KEY="sk-..."

# Vector store path (default: ./data/chromadb)
export CHROMADB_PATH="./data/chromadb"

# Embedding model (default: sentence-transformers/all-MiniLM-L6-v2)
export EMBEDDING_MODEL="sentence-transformers/all-mpnet-base-v2"

# LLM temperature (default: 0.3)
export LLM_TEMPERATURE="0.3"
```

### Custom Embedding Models

Supported embedding models from sentence-transformers:

| Model | Size | Speed | Quality | Use Case |
|-------|------|-------|---------|----------|
| all-MiniLM-L6-v2 | 80MB | Fast | Good | Default, recommended |
| all-mpnet-base-v2 | 440MB | Slower | Excellent | High accuracy needed |
| paraphrase-MiniLM-L6-v2 | 80MB | Fast | Good | Semantic similarity |
| healthcare-bio-v0 | Custom | Varies | Domain-specific | If available |

Change in ingestion:
```bash
python -m rag.ingest \
    --embedding-model sentence-transformers/all-mpnet-base-v2
```

### LLM Backends

**OpenAI (Recommended for production):**
```python
builder.with_openai_llm(
    model_name="gpt-3.5-turbo",
    temperature=0.3,
    api_key="sk-..."
)
```

**Ollama (Local, privacy-focused):**
```bash
# Start Ollama server
ollama serve

# In another terminal, pull a model
ollama pull llama2

# Use in RAG chain
builder.with_ollama_llm(
    model_name="llama2",
    base_url="http://localhost:11434"
)
```

**Azure OpenAI:**
```python
from langchain.llms import AzureOpenAI

azure_llm = AzureOpenAI(
    deployment_name="gpt-35-turbo",
    model_name="gpt-3.5-turbo",
    temperature=0.3
)
rag_chain = RAGChain(vectorstore, llm=azure_llm)
```

## Performance Tuning

### Chunk Size and Overlap

```python
# For detailed documents (medical guidelines)
ingestor = DocumentIngestor(
    vectorstore=vectorstore,
    chunk_size=1000,      # Larger chunks preserve context
    chunk_overlap=200     # More overlap catches cross-chunk concepts
)

# For shorter documents
ingestor = DocumentIngestor(
    vectorstore=vectorstore,
    chunk_size=500,
    chunk_overlap=100
)
```

### Top-K Retrieval

```python
# Balance precision vs. context
chain = RAGChainBuilder(vectorstore) \
    .with_top_k(3)   # Fewer results, faster, more focused
    .build()

chain = RAGChainBuilder(vectorstore) \
    .with_top_k(10)  # More results, slower, broader context
    .build()
```

### Temperature Control

```python
# More deterministic answers (healthcare context)
builder.with_openai_llm(temperature=0.2)

# More creative/varied answers
builder.with_openai_llm(temperature=0.7)
```

## Monitoring and Debugging

### Enable Logging

```python
import logging

logging.basicConfig(level=logging.DEBUG)
```

### Vector Store Health

```python
from rag.vectorstore import VectorStore

vectorstore = VectorStore()

# Check health
is_healthy = vectorstore.health_check()

# Get statistics
stats = vectorstore.get_collection_stats()
print(f"Documents: {stats['document_count']}")
print(f"Path: {stats['db_path']}")

# List recent documents
docs = vectorstore.collection.get(limit=5)
for doc_id in docs['ids']:
    print(f"- {doc_id}")
```

### Trace RAG Calls

```python
from rag.chain import RAGChain

# Responses include metadata
response = chain.query("What are the diabetes screening guidelines?")

print(f"Answer confidence: {response['confidence']}")
print(f"Sources used: {response['num_sources']}")
print(f"Source documents:")
for source in response['sources']:
    print(f"  - {source['source_name']} (page {source['page']})")
```

## Troubleshooting

### "No documents found" in queries

```python
# Check vector store population
vectorstore = VectorStore()
stats = vectorstore.get_collection_stats()
if stats['document_count'] == 0:
    # Run ingestion
    from rag.ingest import DocumentIngestor
    ingestor = DocumentIngestor(vectorstore)
    ingestor.ingest_directory("./rag/guidelines")
```

### Slow responses

1. **Reduce top_k:** `.with_top_k(3)` instead of 10
2. **Use faster embedding model:** `all-MiniLM-L6-v2` instead of `all-mpnet-base-v2`
3. **Use local LLM:** Ollama instead of OpenAI API
4. **Optimize chunk size:** Smaller chunks process faster

### Poor answer quality

1. **Verify document quality:** PDFs must be text-searchable, not scans
2. **Check embeddings:** Ensure documents were ingested with recent embedding model
3. **Adjust temperature:** Lower temperature (0.1-0.3) for factual answers
4. **Review sources:** Check if relevant guidelines are in the vector store

### Memory issues

1. **Clear old embeddings:** `vectorstore.clear_collection()`
2. **Use smaller embedding model:** `all-MiniLM-L6-v2` uses less memory
3. **Process documents in batches** if ingesting very large corpus

## Best Practices

1. **Always verify citations:** Check that sources actually support the answer
2. **Maintain document currency:** Update guidelines regularly
3. **Use appropriate confidence thresholds:** Low confidence (< 0.6) should trigger additional verification
4. **Test with real questions:** Before deployment, test with sample clinical questions
5. **Monitor answer quality:** Track user feedback on answer accuracy
6. **Implement feedback loop:** Update vector store when new guidelines are available
7. **Cache common queries:** Implement caching for frequently asked questions
8. **Audit trail:** Log all queries and answers for compliance

## Deployment Considerations

### Production Setup

```python
# Use production-grade settings
chain = RAGChainBuilder(vectorstore) \
    .with_openai_llm(
        model_name="gpt-4",  # More reliable
        temperature=0.2      # More deterministic
    ) \
    .with_top_k(5) \
    .build()

# Implement retry logic
from tenacity import retry, stop_after_attempt

@retry(stop=stop_after_attempt(3))
def query_with_retry(question: str):
    return chain.query(question)
```

### Compliance and Safety

1. **HIPAA Considerations:** Don't log patient PHI
2. **FDA Compliance:** Mark as decision support, not clinical diagnosis
3. **Disclaimer:** Always display "Not a substitute for professional medical advice"
4. **Audit Logging:** Track all queries and responses
5. **Version Control:** Track which guidelines are in use
6. **Validation:** Implement human review for critical queries

## API Reference

### VectorStore

```python
# Initialize
vectorstore = VectorStore(db_path, collection_name)

# Add documents
vectorstore.add_documents(ids, embeddings, documents, metadatas)

# Search
results = vectorstore.similarity_search(embedding, top_k=5, filters=None)

# Stats
stats = vectorstore.get_collection_stats()

# Health
is_healthy = vectorstore.health_check()

# Management
vectorstore.clear_collection()
vectorstore.close()
```

### DocumentIngestor

```python
# Initialize
ingestor = DocumentIngestor(
    vectorstore,
    embedding_model="...",
    chunk_size=1000,
    chunk_overlap=200
)

# Ingest
stats = ingestor.ingest_directory("./rag/guidelines")
stats = ingestor.ingest_file(Path("document.pdf"))
```

### RAGChain

```python
# Query
response = chain.query(question)
responses = chain.batch_query([q1, q2, q3])

# Response format
{
    "answer": str,
    "sources": List[Dict],
    "confidence": float,
    "num_sources": int
}
```

## Additional Resources

- [LangChain Documentation](https://python.langchain.com/)
- [ChromaDB Documentation](https://docs.trychroma.com/)
- [Sentence Transformers](https://www.sbert.net/)
- [OpenAI API](https://platform.openai.com/docs/)
- [USPSTF Guidelines](https://www.uspreventiveservicestaskforce.org/)
