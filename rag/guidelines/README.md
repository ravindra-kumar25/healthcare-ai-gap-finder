# Clinical Guidelines Repository

This directory contains clinical guideline documents used by the AI Advisor for retrieval-augmented generation. These guidelines form the knowledge base for answering healthcare questions.

## Supported File Formats

- PDF documents (.pdf)
- Text files (.txt)
- Markdown files (.md)

## Recommended Guidelines to Download

### 1. USPSTF (U.S. Preventive Services Task Force) Recommendations

The USPSTF provides evidence-based preventive care recommendations graded A and B.

**A and B Recommendations Summary:**
- Download from: https://www.uspreventiveservicestaskforce.org/uspstf/
- Includes: Cancer screening, cardiovascular disease, infectious disease, mental health, and other preventive services
- Key documents to add:
  - USPSTF_Screening_Recommendations.pdf
  - USPSTF_A_Recommendations.pdf
  - USPSTF_B_Recommendations.pdf

**Coverage:**
- Colorectal cancer screening
- Breast cancer screening
- Cervical cancer screening
- Prostate cancer screening
- Type 2 diabetes screening
- Cardiovascular disease screening
- Lung cancer screening (smokers)
- Osteoporosis screening
- Depression screening

### 2. CDC Clinical Practice Guidelines

The Centers for Disease Control and Prevention provides clinical practice guidelines for various conditions.

**Download locations:**
- CDC Prevention Guidelines: https://www.cdc.gov/hiv/guidelines/
- Chronic Disease Guidelines: https://www.cdc.gov/mmwr/
- Immunization Schedules: https://www.cdc.gov/vaccines/schedules/

**Key documents:**
- CDC_Hypertension_Management.pdf
- CDC_Diabetes_Management.pdf
- CDC_Chronic_Disease_Prevention.pdf
- CDC_Immunization_Guidelines.pdf

**Coverage:**
- HIV prevention and treatment
- Sexually transmitted infections
- Immunizations
- Chronic disease management
- Infection control

### 3. CMS Preventive Services Guidelines

Medicare and Medicaid Services guidelines for preventive care coverage.

**Download from:**
- CMS Preventive Services: https://www.cms.gov/Outreach-and-Education/Outreach/NPC
- Medicare Preventive Services: https://www.medicare.gov/coverage/preventive-care-services
- Medicaid Services: https://www.medicaid.gov/

**Key documents:**
- CMS_Preventive_Services.pdf
- Medicare_Covered_Preventive_Services.pdf

**Coverage:**
- Covered preventive services
- Screening intervals
- Coverage policies
- Reimbursement guidelines

## Setup Instructions

### Option 1: Manual Download and Setup

1. Visit the websites above and download the PDF documents
2. Place them in this directory (`rag/guidelines/`)
3. Run the ingestion pipeline:
   ```bash
   python -m rag.ingest --guidelines-dir ./rag/guidelines/
   ```

### Option 2: Using curl (Linux/Mac)

Example for downloading USPSTF recommendations:

```bash
# Create guidelines directory if it doesn't exist
mkdir -p rag/guidelines

# Download USPSTF guidelines (example - actual URLs may vary)
curl -o rag/guidelines/USPSTF_Recommendations.pdf \
  "https://www.uspreventiveservicestaskforce.org/uspstf/documentation/uspstf-methods"
```

### Option 3: Using a Document Aggregator Script

```python
# download_guidelines.py
import requests
from pathlib import Path

urls = {
    "USPSTF_A_Recommendations.pdf": "https://...",
    "CDC_Guidelines.pdf": "https://...",
    # Add more URLs
}

guidelines_dir = Path("rag/guidelines")
guidelines_dir.mkdir(exist_ok=True)

for filename, url in urls.items():
    print(f"Downloading {filename}...")
    response = requests.get(url)
    (guidelines_dir / filename).write_bytes(response.content)
    print(f"Saved {filename}")
```

## Ingestion Process

After adding documents, ingest them using:

```bash
# Basic ingestion
python -m rag.ingest --guidelines-dir ./rag/guidelines/

# With custom settings
python -m rag.ingest \
  --guidelines-dir ./rag/guidelines/ \
  --db-path ./data/chromadb \
  --chunk-size 1000 \
  --chunk-overlap 200 \
  --log-level INFO

# Clear existing embeddings and re-ingest
python -m rag.ingest \
  --guidelines-dir ./rag/guidelines/ \
  --clear-existing
```

## Supported Embedding Models

The ingestion pipeline supports these embedding models via sentence-transformers:

- `sentence-transformers/all-MiniLM-L6-v2` (default) - Fast, good quality
- `sentence-transformers/all-mpnet-base-v2` - Larger, higher quality
- `sentence-transformers/paraphrase-MiniLM-L6-v2` - Good for semantic similarity
- `sentence-transformers/healthcare-bio-v0` - Healthcare-specific (if available)

Use `--embedding-model` flag during ingestion:

```bash
python -m rag.ingest \
  --guidelines-dir ./rag/guidelines/ \
  --embedding-model sentence-transformers/all-mpnet-base-v2
```

## Document Organization

For better organization and filtering, consider this structure:

```
rag/guidelines/
├── uspstf/
│   ├── cancer_screening.pdf
│   ├── cardiovascular.pdf
│   └── diabetes_screening.pdf
├── cdc/
│   ├── hypertension.pdf
│   ├── diabetes.pdf
│   └── chronic_disease.pdf
├── cms/
│   ├── preventive_services.pdf
│   └── coverage_guidelines.pdf
└── README.md
```

The ingestion pipeline will recursively find all PDF/text files.

## Metadata Tracking

When documents are ingested, the following metadata is tracked:

- `source`: Full path to the document
- `source_name`: Document filename
- `chunk_index`: Position of the chunk within the document
- `page`: Page number (for PDFs)
- `chunk_size`: Size of the text chunk in characters

This metadata is used for:
- Source citation in answers
- Filtering by document
- Quality assessment

## Updating Guidelines

To update guidelines with newer versions:

1. Replace or add new PDF files in this directory
2. Run ingestion with `--clear-existing` flag to rebuild the database:
   ```bash
   python -m rag.ingest --guidelines-dir ./rag/guidelines/ --clear-existing
   ```
3. Verify the update in the AI Advisor interface

## Checking Ingestion Status

After running ingestion, you can verify the status:

```bash
# List database contents (requires Python)
python -c "
from rag.vectorstore import VectorStore
store = VectorStore()
stats = store.get_collection_stats()
print(f'Documents in store: {stats[\"document_count\"]}')
print(f'Health check: {store.health_check()}')
"
```

## Important Notes

1. **Document Quality**: Ensure PDFs are text-searchable (not scans)
2. **Size Limits**: Very large PDFs (>100MB) may take time to process
3. **Copyright**: Ensure you have the right to use downloaded documents
4. **Updates**: Update guidelines regularly to maintain current recommendations
5. **Privacy**: Do not include documents with sensitive patient information

## Troubleshooting

### "No files found" error
- Ensure files are in `rag/guidelines/` directory
- Check file extensions are `.pdf`, `.txt`, or `.md`
- Use absolute paths with `--guidelines-dir`

### Slow ingestion
- Large PDFs take longer; consider splitting them
- Use simpler embedding model with `--embedding-model`
- Reduce `--chunk-size` for faster processing

### "PDF not readable" error
- Verify PDF is not a scanned image
- Try converting with external tools first
- Check file is not corrupted

## Additional Resources

- USPSTF: https://www.uspreventiveservicestaskforce.org/
- CDC: https://www.cdc.gov/
- CMS: https://www.cms.gov/
- HealthyPeople 2030: https://health.gov/healthypeople
- NIH Guidelines: https://www.nih.gov/
