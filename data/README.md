# Healthcare AI Gap Finder - Data Pipeline

This directory contains the complete data ingestion and transformation pipeline for identifying rural healthcare gaps and suggesting where AI interventions could help.

## Overview

The pipeline fetches public healthcare data from multiple federal sources, cleans and standardizes it, merges datasets by county, and calculates a comprehensive "gap score" that identifies areas most in need of healthcare access improvements.

### Data Sources

1. **HRSA Health Professional Shortage Areas (HPSAs)**
   - Source: https://data.hrsa.gov/api
   - Data: Federal designations for areas with shortages of healthcare providers
   - Types: Primary Care, Dental, Mental Health HPSAs

2. **CMS Provider of Services Database**
   - Source: https://data.cms.gov
   - Data: Medicare/Medicaid enrolled facilities and provider information
   - Includes: Hospitals, nursing facilities, dialysis centers, home health agencies

3. **US Census Bureau Data**
   - Source: https://api.census.gov
   - Data: County-level population totals and demographic information
   - Requires: Free API key from https://api.census.gov/data/key_signup.html

4. **USDA Rural-Urban Continuum Codes (RUCC)**
   - Source: https://www.ers.usda.gov
   - Data: Classification of counties from urban (code 1) to remote rural (code 9)

## Directory Structure

```
data/
├── scripts/
│   ├── __init__.py           # Package initialization
│   ├── config.py             # Configuration, constants, and settings
│   ├── download_data.py      # Data download pipeline
│   └── transform_data.py     # Data transformation and gap scoring
├── raw/                       # Raw CSV downloads (created by download_data.py)
│   ├── hrsa_hpsa.csv
│   ├── cms_providers.csv
│   ├── census_population.csv
│   └── census_rural_urban.csv
├── processed/                 # Processed parquet files (created by transform_data.py)
│   ├── providers_clean.parquet
│   ├── hpsa_clean.parquet
│   ├── population_clean.parquet
│   ├── healthcare_gaps_merged.parquet
│   ├── healthcare_gaps_with_scores.parquet
│   ├── summary_statistics.json
│   └── gap_analysis_summary.json
└── logs/                      # Processing logs
```

## Quick Start

### Prerequisites

```bash
pip install pandas scipy requests
```

### Step 1: Download Data

```python
from scripts.download_data import download_all_data
import os

# Optional: set Census API key (get free key from census.gov/developers)
os.environ["CENSUS_API_KEY"] = "your_api_key_here"

# Download all datasets
results = download_all_data()
```

This creates CSV files in `data/raw/`:
- `hrsa_hpsa.csv` - Health Professional Shortage Areas
- `cms_providers.csv` - Healthcare facility locations and types
- `census_population.csv` - County population data
- `census_rural_urban.csv` - Rural-urban classification codes

### Step 2: Transform Data

```python
from scripts.transform_data import transform_all_data

# Transform and calculate gap scores
success = transform_all_data()
```

This creates processed files in `data/processed/`:
- Cleaned and standardized parquet files for each dataset
- Merged county-level analysis file
- Gap-scored dataset with component breakdowns
- Summary statistics JSON files

## Configuration

Edit `scripts/config.py` to customize:

### API Endpoints
- Modify URLs if data sources change
- Add new data source endpoints

### Column Mappings
- `HPSA_COLUMN_MAPPING` - HRSA response field mappings
- `CMS_PROVIDER_COLUMN_MAPPING` - Provider database field mappings
- `CENSUS_COLUMN_MAPPING` - Census API response mappings

### Provider Type Classifications
Map facility types to categories:
- Hospital (general acute care)
- Rural Hospital (Critical Access Hospitals)
- Nursing Facility
- Mental Health
- FQHC (Federally Qualified Health Centers)
- etc.

### Gap Scoring Configuration

The `GapScoringConfig` class controls how gap scores are calculated:

```python
@dataclass
class GapScoringConfig:
    provider_shortage_weight: float = 0.35        # 35% weight
    geographic_isolation_weight: float = 0.30     # 30% weight
    population_vulnerability_weight: float = 0.20 # 20% weight
    rural_status_weight: float = 0.15             # 15% weight

    max_accessible_distance_miles: float = 30.0
    provider_ratio_threshold: float = 10.0        # providers per 10,000 people

    gap_score_low: float = 25.0
    gap_score_medium: float = 50.0
    gap_score_high: float = 75.0
```

## Gap Score Algorithm

The gap score (0-100) combines four factors:

### 1. Provider Shortage Score (35% weight)
- Compares actual provider-to-population ratio against threshold
- Lower ratio = higher shortage score
- Formula: `100 * (1 - actual_ratio / threshold_ratio)`

**Example:**
- Threshold: 10 providers per 10,000 people
- Actual: 5 providers per 10,000 people
- Score: `100 * (1 - 5/10) = 50`

### 2. Geographic Isolation Score (30% weight)
- Based on number of healthcare facilities in county
- Fewer facilities = higher isolation score
- Scale:
  - 10+ providers: 0 (well-served)
  - 5-9 providers: 25
  - 1-4 providers: 60
  - 0 providers: 100 (isolated)

### 3. Population Vulnerability Score (20% weight)
- Small populations face challenges sustaining healthcare services
- Scale based on county population:
  - < 5,000: 100 (very vulnerable)
  - 5,000-10,000: 75
  - 10,000-25,000: 50
  - 25,000-50,000: 25
  - > 50,000: 0 (stable)

### 4. Rural Status Score (15% weight)
- Uses Census Bureau Rural-Urban Continuum Codes
- Codes 1-3: Metro area (score: 0)
- Codes 4-6: Micropolitan/Rural (score: 50)
- Codes 7-9: Remote rural (score: 100)

### Final Gap Score

```
gap_score = (shortage × 0.35) + (isolation × 0.30) +
            (vulnerability × 0.20) + (rural × 0.15)
```

### Gap Level Categories

- **0-25: Low Gap** - Adequate healthcare access
- **25-50: Medium Gap** - Some access challenges
- **50-75: High Gap** - Significant access challenges
- **75-100: Critical Gap** - Severe access challenges (priority for AI intervention)

## Understanding Healthcare Terminology

### HPSA (Health Professional Shortage Area)
Federal designation for geographic areas, facilities, or populations with shortages of healthcare professionals. Can be:
- **Primary Care HPSA**: Shortage of primary care physicians
- **Dental HPSA**: Shortage of dental professionals
- **Mental Health/Substance Use Disorder HPSA**: Shortage of mental health providers

### FIPS Codes
Standardized geographic identifiers:
- **County FIPS**: 5 digits (2-digit state code + 3-digit county code)
  - Example: 06001 = Alameda County, California
- **State FIPS**: 2 digits
  - Example: 06 = California

### Critical Access Hospital (CAH)
Rural hospital designation under Medicare. Key characteristics:
- Located >35 miles from nearest hospital (or mountainous/isolated)
- ≤25 acute care beds
- Average length of stay ≤96 hours
- Receives special Medicare reimbursement

### Rural-Urban Continuum Code (RUCC)
Census Bureau classification of county urbanization (1-9 scale):
1. Large metro (1M+ population)
2. Metro (250K-1M)
3. Metro (<250K)
4. Micropolitan (10K-50K)
5. Small town (2.5K-10K)
6. Rural (<2.5K)
7. Rural (>2.5K, adjacent to metro)
8. Rural (>2.5K, not adjacent)
9. Rural (<2.5K, not adjacent)

## Output Files

### Processed Data Files (Parquet Format)

**providers_clean.parquet**
- Cleaned CMS Provider data
- Columns: provider_id, facility_name, provider_type, county_fips, latitude, longitude, etc.

**hpsa_clean.parquet**
- Cleaned HRSA HPSA data
- Columns: hpsa_id, hpsa_name, shortage_type, county_fips, population_served, etc.

**population_clean.parquet**
- Cleaned Census population data
- Columns: county_fips, county_name, total_population, rural_urban_code, state_fips

**healthcare_gaps_merged.parquet**
- County-level merged dataset with provider counts, HPSA flags, population
- Columns: county_fips, county_name, total_population, total_providers, hpsa_count, shortage_types

**healthcare_gaps_with_scores.parquet**
- Complete gap analysis with calculated scores
- Columns: (all from merged) + shortage_score, isolation_score, vulnerability_score, rural_score, gap_score, gap_level

### Summary Statistics (JSON)

**summary_statistics.json**
Contains:
- Dataset overview (total counties, providers, population)
- Gap score statistics (mean, median, std, percentiles)
- Gap level distribution
- Top 20 counties by gap score
- Component score means

**gap_analysis_summary.json**
Contains:
- Top 20 critical gap counties
- AI intervention recommendations
- Suggested focus areas

## Data Quality Checks

The pipeline performs automatic validation:

1. **FIPS Code Validation**
   - Must be 5 digits for county codes
   - Must be numeric
   - Must be in valid range (01001-72999)

2. **Geographic Coordinate Validation**
   - Latitude: -90 to 90
   - Longitude: -180 to 180

3. **Missing Value Handling**
   - Drops rows with missing critical fields
   - Removes columns with >30% nulls
   - Fills missing provider counts with 0

4. **Minimum Record Count**
   - Warns if datasets have <100 records
   - Logs data quality issues during processing

## Logging

Logs are created in `data/logs/` with timestamps:
- `download_*.log` - Data download process logs
- `transform_*.log` - Data transformation process logs

Each log includes:
- Timestamp
- Processing step
- Record counts and statistics
- Error messages and warnings
- Data quality issues

## API Keys and Authentication

### Census Bureau API Key (Optional but Recommended)

1. Visit: https://api.census.gov/data/key_signup.html
2. Enter your email and organization
3. You'll receive a free API key
4. Set environment variable: `export CENSUS_API_KEY=your_key_here`
5. Or pass directly: `download_all_data(census_api_key="your_key")`

### HRSA and CMS APIs

Public APIs without authentication required. May implement rate limiting.
Configured retry logic handles rate limit errors gracefully.

## Troubleshooting

### Common Issues

**"No Census data returned"**
- Census API requires valid parameters
- Check that API key is set if required by Census
- Verify internet connection

**"Invalid FIPS codes"**
- Some records may have malformed FIPS codes
- These are automatically cleaned/removed
- Check logs for details on removed records

**"No providers found in county"**
- Some rural counties may have no Medicare/Medicaid providers
- These still appear in final output with provider counts = 0
- Gap score will be high due to isolation score

**Memory issues with large datasets**
- Parquet format is more memory-efficient than CSV
- Consider processing by state instead of all-at-once
- Reduce batch size in config

## Advanced Usage

### Custom Gap Scoring

```python
from scripts.config import GapScoringConfig
from scripts.transform_data import transform_all_data

# Create custom scoring config
custom_config = GapScoringConfig(
    provider_shortage_weight=0.40,  # Prioritize shortage
    geographic_isolation_weight=0.25,
    population_vulnerability_weight=0.20,
    rural_status_weight=0.15,
    max_accessible_distance_miles=25.0,  # More restrictive
    provider_ratio_threshold=15.0,  # Higher threshold
)

# Transform with custom weights
transform_all_data(config=custom_config)
```

### Filtering High-Gap Counties

```python
import pandas as pd

# Load scored data
df = pd.read_parquet("processed/healthcare_gaps_with_scores.parquet")

# Find critical gap counties
critical = df[df["gap_level"] == "critical"].sort_values("gap_score", ascending=False)

# Focus on rural counties with provider shortage
rural_shortage = df[
    (df["rural_urban_code"] >= 4) &
    (df["shortage_score"] > 75)
].sort_values("gap_score", ascending=False)

print(critical.head(10))
```

### Integration with AI Intervention Tools

The gap scores identify priority areas for:
- **Telemedicine AI** - High isolation scores suggest candidates
- **AI-powered scheduling** - Shortage scores identify resource constraints
- **Clinical decision support** - Vulnerable populations benefit most
- **Predictive health analytics** - Rural areas with less preventive care

## References

- HRSA HPSA Data: https://data.hrsa.gov
- CMS Provider Data: https://data.cms.gov
- Census API: https://api.census.gov
- Rural-Urban Codes: https://www.ers.usda.gov/webdocs/DataFiles/
- FIPS Codes: https://www.census.gov/geographies/reference-files/

## License

These data processing scripts are provided for analysis of publicly available government data.
All source data is in the public domain.
