"""
Configuration module for healthcare AI gap finder data pipeline.

Contains API endpoints, column mappings, constants, and configuration
parameters used throughout the data ingestion and transformation process.
"""

from typing import Dict, List, Optional
from dataclasses import dataclass
from pathlib import Path


# ============================================================================
# API ENDPOINTS
# ============================================================================

HRSA_API_BASE_URL = "https://data.hrsa.gov/api"

# HRSA HPSA (Health Professional Shortage Area) dataset
# HPSAs are federal designations for areas with shortages of healthcare providers
HRSA_HPSA_ENDPOINT = f"{HRSA_API_BASE_URL}/v1/hpsas"

# CMS Provider of Services (POS) database
# Contains facility types, locations, and provider information
CMS_POS_BASE_URL = "https://data.cms.gov"
CMS_PROVIDER_ENDPOINT = "https://www.cms.gov/OpenPayments/PublicRecord"

# Census Bureau API for population data and rural/urban classification
# Used to identify rural vs urban areas
CENSUS_API_BASE_URL = "https://api.census.gov/data"
CENSUS_FIPS_ENDPOINT = f"{CENSUS_API_BASE_URL}/2020/dec/dhc"


# ============================================================================
# DATA PATHS
# ============================================================================

DATA_DIR = Path(__file__).parent.parent
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
LOGS_DIR = DATA_DIR / "logs"

# Create directories if they don't exist
RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
LOGS_DIR.mkdir(parents=True, exist_ok=True)

# Raw data file paths
HRSA_HPSA_RAW = RAW_DATA_DIR / "hrsa_hpsa.csv"
CMS_PROVIDERS_RAW = RAW_DATA_DIR / "cms_providers.csv"
CENSUS_POPULATION_RAW = RAW_DATA_DIR / "census_population.csv"
CENSUS_RURAL_URBAN_RAW = RAW_DATA_DIR / "census_rural_urban.csv"

# Processed data file paths (parquet format for efficiency)
PROVIDERS_PROCESSED = PROCESSED_DATA_DIR / "providers_clean.parquet"
HPSA_PROCESSED = PROCESSED_DATA_DIR / "hpsa_clean.parquet"
POPULATION_PROCESSED = PROCESSED_DATA_DIR / "population_clean.parquet"
GAPS_MERGED = PROCESSED_DATA_DIR / "healthcare_gaps_merged.parquet"
GAPS_SCORED = PROCESSED_DATA_DIR / "healthcare_gaps_with_scores.parquet"

# Summary statistics output
SUMMARY_STATS_JSON = PROCESSED_DATA_DIR / "summary_statistics.json"
GAP_SUMMARY_JSON = PROCESSED_DATA_DIR / "gap_analysis_summary.json"


# ============================================================================
# COLUMN MAPPINGS AND STANDARDIZATION
# ============================================================================

# HPSA data column mappings
# These map raw HRSA API response fields to standardized column names
HPSA_COLUMN_MAPPING = {
    "hpsaId": "hpsa_id",
    "hpsaName": "hpsa_name",
    "hpsaShortageAreaType": "shortage_type",  # Primary Care, Dental, Mental Health, etc.
    "countyCode": "county_fips",
    "stateCode": "state_fips",
    "stateName": "state_name",
    "populationServed": "population_served",
    "providerToPopulationRatio": "provider_ratio",
}

# CMS Provider of Services column mappings
# Healthcare provider facility information standardization
CMS_PROVIDER_COLUMN_MAPPING = {
    "CMS_CERTIFICATION_NUMBER": "provider_id",
    "FACILITY_NAME": "facility_name",
    "PROVIDER_TYPE_CODE": "provider_type_code",
    "PROVIDER_TYPE_DESCRIPTION": "provider_type",
    "ADDRESS": "address",
    "CITY": "city",
    "STATE": "state",
    "ZIP_CODE": "zip_code",
    "COUNTY_CODE": "county_fips",
    "COUNTY_NAME": "county_name",
    "LATITUDE": "latitude",
    "LONGITUDE": "longitude",
    "TELEPHONE_NUMBER": "phone",
}

# Census data column mappings
# Population demographics and geographic classifications
CENSUS_COLUMN_MAPPING = {
    "FIPS": "county_fips",
    "NAME": "county_name",
    "POPULATION": "total_population",
    "RURAL_URBAN_CONTINUUM": "rural_urban_code",
    "STATE_FIPS": "state_fips",
}


# ============================================================================
# PROVIDER TYPE CLASSIFICATIONS
# ============================================================================

# CMS provider types relevant to healthcare gaps
# Used to categorize facilities for gap analysis
PROVIDER_TYPE_CATEGORIES = {
    "hospital": [1, 2],  # General acute care hospitals
    "rural_hospital": [4],  # Critical access hospitals (CAHs)
    "nursing_facility": [6],  # Skilled nursing facilities
    "mental_health": [23],  # Psychiatric hospitals
    "fqhc": [50],  # Federally Qualified Health Centers
    "physician_office": [70],  # Physician offices
    "urgent_care": [71],  # Urgent care centers
    "ambulatory_surgery": [72],  # Ambulatory surgical centers
}

# Provider type codes to descriptive names
PROVIDER_TYPE_DESCRIPTIONS = {
    1: "General Acute Care Hospital",
    2: "Short-term General Hospital",
    4: "Critical Access Hospital",
    6: "Skilled Nursing Facility",
    23: "Psychiatric Hospital",
    50: "FQHC",
    70: "Physician Office",
    71: "Urgent Care Center",
    72: "Ambulatory Surgical Center",
}


# ============================================================================
# SHORTAGE AREA TYPE CLASSIFICATIONS
# ============================================================================

# HPSA shortage area types
# Health Professional Shortage Areas defined by federal criteria
SHORTAGE_AREA_TYPES = {
    "PRIMARY_CARE": "Primary Care HPSA",
    "DENTAL": "Dental HPSA",
    "MENTAL_HEALTH": "Mental Health/Substance Use Disorder HPSA",
    "PSYCHIATRY": "Psychiatry HPSA",
}

# Rural-Urban Continuum Codes (Census Bureau)
# Classification of counties from urban to rural
RURAL_URBAN_CONTINUUM_CODES = {
    1: "Large metro (1M+ population)",
    2: "Metro (250K-1M population)",
    3: "Metro (<250K population)",
    4: "Micropolitan (10K-50K population)",
    5: "Small town (2.5K-10K population)",
    6: "Rural (<2.5K population)",
    7: "Rural (>2.5K adjacent to metro)",
    8: "Rural (>2.5K not adjacent)",
    9: "Rural (<2.5K not adjacent)",
}

# Rural classification threshold
# Counties with code >= RURAL_THRESHOLD are considered rural
RURAL_THRESHOLD = 4


# ============================================================================
# GAP SCORING CONFIGURATION
# ============================================================================

# Weights for gap score calculation
# These weights combine multiple factors to create a comprehensive gap score
@dataclass
class GapScoringConfig:
    """Configuration for healthcare gap scoring algorithm."""

    # Provider shortage weight (0-1): importance of provider-to-population ratio
    provider_shortage_weight: float = 0.35

    # Geographic isolation weight (0-1): importance of distance to nearest facility
    geographic_isolation_weight: float = 0.30

    # Population vulnerability weight (0-1): importance of population characteristics
    population_vulnerability_weight: float = 0.20

    # Rural classification weight (0-1): importance of rural status
    rural_status_weight: float = 0.15

    # Minimum population threshold for gap analysis
    min_population: int = 100

    # Maximum facility distance (miles) to consider "accessible"
    max_accessible_distance_miles: float = 30.0

    # Provider-to-population ratio threshold (providers per 10,000 people)
    # Below this is considered a shortage
    provider_ratio_threshold: float = 10.0

    # Gap score ranges for categorization
    gap_score_low: float = 25.0
    gap_score_medium: float = 50.0
    gap_score_high: float = 75.0


# ============================================================================
# DATA DOWNLOAD CONFIGURATION
# ============================================================================

@dataclass
class DownloadConfig:
    """Configuration for data download process."""

    # Maximum retries for API requests
    max_retries: int = 3

    # Retry delay in seconds
    retry_delay: int = 5

    # Connection timeout in seconds
    timeout: int = 30

    # Batch size for API requests (if paginated)
    batch_size: int = 1000

    # Enable SSL verification (set to False for development only)
    verify_ssl: bool = True

    # User-Agent header for HTTP requests
    user_agent: str = "HealthcareAIGapFinder/1.0 (Analysis Tool)"

    # Log API responses for debugging
    log_responses: bool = False


# ============================================================================
# DATA VALIDATION CONFIGURATION
# ============================================================================

# Required columns for each dataset
REQUIRED_COLUMNS_PROVIDERS = [
    "provider_id",
    "facility_name",
    "provider_type_code",
    "county_fips",
    "state_fips",
    "latitude",
    "longitude",
]

REQUIRED_COLUMNS_HPSA = [
    "hpsa_id",
    "hpsa_name",
    "shortage_type",
    "county_fips",
    "state_fips",
    "population_served",
]

REQUIRED_COLUMNS_POPULATION = [
    "county_fips",
    "state_fips",
    "total_population",
    "rural_urban_code",
]

# FIPS code validation
# County FIPS codes are 5-digit codes (2-digit state + 3-digit county)
FIPS_CODE_LENGTH = 5
MIN_FIPS_CODE = 1001  # Minimum valid FIPS code (Alabama)
MAX_FIPS_CODE = 72999  # Maximum valid FIPS code (Virgin Islands)


# ============================================================================
# LOGGING CONFIGURATION
# ============================================================================

LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
LOG_LEVEL = "INFO"  # Options: DEBUG, INFO, WARNING, ERROR, CRITICAL


# ============================================================================
# CONSTANTS
# ============================================================================

# Miles per degree of latitude (constant)
MILES_PER_DEGREE_LAT = 69.0

# Miles per degree of longitude (varies by latitude, average)
MILES_PER_DEGREE_LON = 54.6

# Data quality thresholds
MIN_RECORDS_PER_DATASET = 100
MAX_NULL_PERCENTAGE = 0.30  # Maximum percentage of nulls allowed (30%)

# Output formatting
JSON_INDENT = 2
PARQUET_COMPRESSION = "snappy"  # Options: "snappy", "gzip", "brotli"
