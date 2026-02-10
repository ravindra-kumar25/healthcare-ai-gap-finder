"""
Data transformation module for healthcare AI gap finder.

This module handles:
- Loading raw CSV data from downloads
- Cleaning and normalizing columns (FIPS codes, facility types, etc.)
- Merging HPSA, facility location, and population data
- Calculating healthcare gap scores combining multiple factors
- Generating summary statistics

The gap score combines:
- Provider shortage severity (low provider-to-population ratio)
- Geographic isolation (distance to nearest facilities)
- Population vulnerability (rural status, population size)
"""

import json
import logging
import sys
from pathlib import Path
from typing import Dict, Tuple, Optional, List, Any
from datetime import datetime
from dataclasses import asdict

import pandas as pd
import numpy as np
from scipy.spatial.distance import cdist

from config import (
    RAW_DATA_DIR,
    PROCESSED_DATA_DIR,
    LOGS_DIR,
    HRSA_HPSA_RAW,
    CMS_PROVIDERS_RAW,
    CENSUS_POPULATION_RAW,
    CENSUS_RURAL_URBAN_RAW,
    PROVIDERS_PROCESSED,
    HPSA_PROCESSED,
    POPULATION_PROCESSED,
    GAPS_MERGED,
    GAPS_SCORED,
    SUMMARY_STATS_JSON,
    GAP_SUMMARY_JSON,
    HPSA_COLUMN_MAPPING,
    CMS_PROVIDER_COLUMN_MAPPING,
    CENSUS_COLUMN_MAPPING,
    PROVIDER_TYPE_CATEGORIES,
    PROVIDER_TYPE_DESCRIPTIONS,
    RURAL_URBAN_CONTINUUM_CODES,
    RURAL_THRESHOLD,
    GapScoringConfig,
    REQUIRED_COLUMNS_PROVIDERS,
    REQUIRED_COLUMNS_HPSA,
    REQUIRED_COLUMNS_POPULATION,
    FIPS_CODE_LENGTH,
    MIN_FIPS_CODE,
    MAX_FIPS_CODE,
    MILES_PER_DEGREE_LAT,
    MILES_PER_DEGREE_LON,
    MAX_NULL_PERCENTAGE,
    PARQUET_COMPRESSION,
    JSON_INDENT,
    LOG_FORMAT,
    LOG_DATE_FORMAT,
    LOG_LEVEL,
)


# ============================================================================
# LOGGING SETUP
# ============================================================================

def setup_logging(log_file: Optional[Path] = None) -> logging.Logger:
    """
    Configure logging for the transformation process.

    Args:
        log_file: Optional path to log file. Defaults to logs/transform.log

    Returns:
        Configured logger instance
    """
    if log_file is None:
        log_file = LOGS_DIR / f"transform_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"

    logger = logging.getLogger(__name__)
    logger.setLevel(getattr(logging, LOG_LEVEL))

    # Clear existing handlers
    logger.handlers = []

    # File handler
    file_handler = logging.FileHandler(log_file)
    file_handler.setLevel(getattr(logging, LOG_LEVEL))
    file_handler.setFormatter(logging.Formatter(LOG_FORMAT, datefmt=LOG_DATE_FORMAT))

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, LOG_LEVEL))
    console_handler.setFormatter(logging.Formatter(LOG_FORMAT, datefmt=LOG_DATE_FORMAT))

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


# ============================================================================
# DATA LOADING
# ============================================================================

def load_raw_data(file_path: Path, logger: logging.Logger) -> Optional[pd.DataFrame]:
    """
    Load raw CSV data with error handling.

    Args:
        file_path: Path to raw CSV file
        logger: Logger instance

    Returns:
        DataFrame if successful, None otherwise
    """
    try:
        if not file_path.exists():
            logger.error(f"File not found: {file_path}")
            return None

        logger.info(f"Loading {file_path.name}...")
        df = pd.read_csv(file_path)

        logger.info(f"Loaded {len(df)} rows, {len(df.columns)} columns")
        logger.debug(f"Columns: {list(df.columns)}")

        return df

    except Exception as e:
        logger.error(f"Error loading {file_path}: {e}")
        return None


# ============================================================================
# DATA CLEANING AND NORMALIZATION
# ============================================================================

def clean_fips_codes(df: pd.DataFrame, fips_column: str, logger: logging.Logger) -> pd.DataFrame:
    """
    Clean and validate FIPS codes.

    FIPS codes are standardized identifiers:
    - County FIPS: 5 digits (2-digit state + 3-digit county)
    - State FIPS: 2 digits

    Args:
        df: DataFrame with FIPS column
        fips_column: Name of FIPS code column
        logger: Logger instance

    Returns:
        DataFrame with cleaned FIPS codes
    """
    logger.info(f"Cleaning FIPS codes in '{fips_column}'...")

    # Convert to string and pad with zeros
    df[fips_column] = df[fips_column].astype(str).str.zfill(FIPS_CODE_LENGTH)

    # Validate FIPS code format (5 digits, numeric)
    valid_mask = (
        (df[fips_column].str.len() == FIPS_CODE_LENGTH) &
        (df[fips_column].str.isnumeric()) &
        (df[fips_column].astype(int) >= MIN_FIPS_CODE) &
        (df[fips_column].astype(int) <= MAX_FIPS_CODE)
    )

    invalid_count = (~valid_mask).sum()
    if invalid_count > 0:
        logger.warning(f"Removing {invalid_count} invalid FIPS codes")
        df = df[valid_mask].copy()

    logger.info(f"FIPS codes cleaned. Remaining: {len(df)} rows")

    return df


def normalize_provider_types(df: pd.DataFrame, logger: logging.Logger) -> pd.DataFrame:
    """
    Normalize and categorize provider types.

    Creates standardized provider type categories for gap analysis:
    - Hospital (general acute care)
    - Rural Hospital (Critical Access Hospitals - important for rural healthcare)
    - Nursing Facility
    - Mental Health facility
    - FQHC (Federally Qualified Health Center)
    - Physician Office
    - Urgent Care
    - Ambulatory Surgery Center

    Args:
        df: DataFrame with provider_type_code column
        logger: Logger instance

    Returns:
        DataFrame with normalized provider types
    """
    logger.info("Normalizing provider types...")

    # Map provider type codes to categories
    def categorize_provider(code):
        """Map provider type code to category."""
        try:
            code = int(code)
            for category, codes in PROVIDER_TYPE_CATEGORIES.items():
                if code in codes:
                    return category
        except (ValueError, TypeError):
            pass
        return "other"

    df["provider_category"] = df["provider_type_code"].apply(categorize_provider)

    # Add descriptive provider type if available
    if "provider_type" in df.columns:
        df["provider_type"] = df["provider_type"].fillna("Unknown")

    category_counts = df["provider_category"].value_counts()
    logger.info(f"Provider type distribution:\n{category_counts}")

    return df


def clean_geographic_data(df: pd.DataFrame, logger: logging.Logger) -> pd.DataFrame:
    """
    Clean geographic coordinates and identifiers.

    Args:
        df: DataFrame with location data
        logger: Logger instance

    Returns:
        DataFrame with cleaned geographic data
    """
    logger.info("Cleaning geographic data...")

    # Clean latitude/longitude if present
    if "latitude" in df.columns and "longitude" in df.columns:
        # Latitude range: -90 to 90
        # Longitude range: -180 to 180
        valid_coords = (
            (df["latitude"].between(-90, 90)) &
            (df["longitude"].between(-180, 180))
        )

        invalid_count = (~valid_coords).sum()
        if invalid_count > 0:
            logger.warning(f"Removing {invalid_count} rows with invalid coordinates")
            df = df[valid_coords].copy()

        # Remove rows with missing coordinates
        df = df.dropna(subset=["latitude", "longitude"])

    logger.info(f"Geographic data cleaned. Remaining: {len(df)} rows")

    return df


def standardize_column_names(df: pd.DataFrame, mapping: Dict[str, str], logger: logging.Logger) -> pd.DataFrame:
    """
    Standardize column names using provided mapping.

    Args:
        df: DataFrame to rename
        mapping: Dictionary of old_name -> new_name
        logger: Logger instance

    Returns:
        DataFrame with standardized column names
    """
    logger.info("Standardizing column names...")

    # Only rename columns that exist
    existing_mapping = {old: new for old, new in mapping.items() if old in df.columns}

    df = df.rename(columns=existing_mapping)

    logger.debug(f"Renamed {len(existing_mapping)} columns")

    return df


def handle_missing_values(df: pd.DataFrame, logger: logging.Logger) -> pd.DataFrame:
    """
    Handle missing values with appropriate strategies.

    Strategies:
    - Drop rows where critical columns are missing
    - Fill numeric columns with median values
    - Fill categorical columns with mode values

    Args:
        df: DataFrame with potential missing values
        logger: Logger instance

    Returns:
        DataFrame with handled missing values
    """
    logger.info("Handling missing values...")

    initial_rows = len(df)

    # Check null percentage by column
    null_pct = (df.isnull().sum() / len(df) * 100).sort_values(ascending=False)

    logger.info(f"Null value percentages:\n{null_pct[null_pct > 0]}")

    # Remove columns with excessive nulls
    cols_to_drop = null_pct[null_pct > MAX_NULL_PERCENTAGE * 100].index.tolist()
    if cols_to_drop:
        logger.warning(f"Dropping columns with >30% nulls: {cols_to_drop}")
        df = df.drop(columns=cols_to_drop)

    # Drop rows with critical missing values
    # Define critical columns based on what we need for analysis
    critical_cols = [col for col in df.columns if col in [
        "county_fips", "state_fips", "provider_id", "hpsa_id", "total_population"
    ]]

    df = df.dropna(subset=critical_cols, how="any")

    final_rows = len(df)
    dropped = initial_rows - final_rows

    logger.info(f"Dropped {dropped} rows with missing critical values. Remaining: {final_rows}")

    return df


# ============================================================================
# DATA PROCESSING
# ============================================================================

def process_providers_data(df: pd.DataFrame, logger: logging.Logger) -> pd.DataFrame:
    """
    Process and clean CMS provider data.

    Args:
        df: Raw provider DataFrame
        logger: Logger instance

    Returns:
        Cleaned provider DataFrame
    """
    logger.info("Processing provider data...")

    # Standardize column names
    df = standardize_column_names(df, CMS_PROVIDER_COLUMN_MAPPING, logger)

    # Clean geographic data
    df = clean_geographic_data(df, logger)

    # Clean FIPS codes
    if "county_fips" in df.columns:
        df = clean_fips_codes(df, "county_fips", logger)

    # Normalize provider types
    df = normalize_provider_types(df, logger)

    # Handle missing values
    df = handle_missing_values(df, logger)

    logger.info(f"Provider processing complete. Final: {len(df)} records")

    return df


def process_hpsa_data(df: pd.DataFrame, logger: logging.Logger) -> pd.DataFrame:
    """
    Process and clean HRSA HPSA data.

    Args:
        df: Raw HPSA DataFrame
        logger: Logger instance

    Returns:
        Cleaned HPSA DataFrame
    """
    logger.info("Processing HPSA data...")

    # Standardize column names
    df = standardize_column_names(df, HPSA_COLUMN_MAPPING, logger)

    # Clean FIPS codes
    for col in ["county_fips", "state_fips"]:
        if col in df.columns:
            df = clean_fips_codes(df, col, logger)

    # Standardize shortage types
    if "shortage_type" in df.columns:
        df["shortage_type"] = df["shortage_type"].str.strip().str.lower()

    # Handle missing values
    df = handle_missing_values(df, logger)

    logger.info(f"HPSA processing complete. Final: {len(df)} records")

    return df


def process_population_data(df: pd.DataFrame, logger: logging.Logger) -> pd.DataFrame:
    """
    Process and clean census population data.

    Args:
        df: Raw population DataFrame
        logger: Logger instance

    Returns:
        Cleaned population DataFrame
    """
    logger.info("Processing population data...")

    # Standardize column names
    df = standardize_column_names(df, CENSUS_COLUMN_MAPPING, logger)

    # Ensure numeric population
    if "total_population" in df.columns:
        df["total_population"] = pd.to_numeric(df["total_population"], errors="coerce")

    # Clean FIPS codes
    if "county_fips" in df.columns:
        df = clean_fips_codes(df, "county_fips", logger)

    # Handle missing values
    df = handle_missing_values(df, logger)

    logger.info(f"Population processing complete. Final: {len(df)} records")

    return df


# ============================================================================
# DATA MERGING AND AGGREGATION
# ============================================================================

def aggregate_providers_by_county(
    providers_df: pd.DataFrame,
    logger: logging.Logger,
) -> pd.DataFrame:
    """
    Aggregate provider data by county.

    Calculates county-level metrics:
    - Total facilities
    - Facility types present
    - Average distance metrics

    Args:
        providers_df: Processed provider DataFrame
        logger: Logger instance

    Returns:
        County-level aggregated DataFrame
    """
    logger.info("Aggregating provider data by county...")

    if "county_fips" not in providers_df.columns:
        logger.warning("No county_fips column found")
        return pd.DataFrame()

    # Count providers by type per county
    county_agg = providers_df.groupby("county_fips").agg({
        "provider_id": "count",  # Total providers
        "provider_category": lambda x: x.value_counts().to_dict(),  # Provider type breakdown
        "latitude": ["mean", "std"],  # Geographic spread
        "longitude": ["mean", "std"],
    }).reset_index()

    # Flatten multi-level columns
    county_agg.columns = [
        "_".join(col).strip("_") if col[1] else col[0]
        for col in county_agg.columns.values
    ]

    county_agg.rename(columns={"provider_id_count": "total_providers"}, inplace=True)

    logger.info(f"Aggregated to {len(county_agg)} counties")

    return county_agg


def merge_datasets(
    providers_df: pd.DataFrame,
    hpsa_df: pd.DataFrame,
    population_df: pd.DataFrame,
    logger: logging.Logger,
) -> pd.DataFrame:
    """
    Merge provider, HPSA, and population datasets by county.

    Performs left join on county_fips to maintain all population records
    while adding provider and HPSA information.

    Args:
        providers_df: Processed provider DataFrame
        hpsa_df: Processed HPSA DataFrame
        population_df: Processed population DataFrame
        logger: Logger instance

    Returns:
        Merged DataFrame with all county-level data
    """
    logger.info("Merging datasets...")

    # Aggregate providers by county
    providers_county = aggregate_providers_by_county(providers_df, logger)

    # Count HPSA designations per county
    hpsa_county = hpsa_df.groupby("county_fips").agg({
        "hpsa_id": "count",
        "shortage_type": lambda x: x.unique().tolist(),
        "population_served": "sum",
    }).reset_index()
    hpsa_county.rename(columns={"hpsa_id": "hpsa_count"}, inplace=True)

    logger.info(f"Population records: {len(population_df)}")
    logger.info(f"Provider counties: {len(providers_county)}")
    logger.info(f"HPSA counties: {len(hpsa_county)}")

    # Start with population as base (most complete geographic coverage)
    merged = population_df.copy()

    # Left join providers
    merged = merged.merge(
        providers_county,
        on="county_fips",
        how="left",
    )

    # Left join HPSA
    merged = merged.merge(
        hpsa_county,
        on="county_fips",
        how="left",
    )

    # Fill missing values
    merged["total_providers"] = merged["total_providers"].fillna(0).astype(int)
    merged["hpsa_count"] = merged["hpsa_count"].fillna(0).astype(int)

    logger.info(f"Merged dataset: {len(merged)} counties")
    logger.debug(f"Columns: {list(merged.columns)}")

    return merged


# ============================================================================
# GAP SCORING
# ============================================================================

def calculate_provider_shortage_score(
    row: pd.Series,
    config: GapScoringConfig,
) -> float:
    """
    Calculate provider shortage component of gap score.

    Compares actual provider-to-population ratio against threshold.
    Score ranges 0-100, where 100 indicates severe shortage.

    Args:
        row: Series with provider and population data
        config: Gap scoring configuration

    Returns:
        Shortage score (0-100)
    """
    if pd.isna(row.get("total_providers")) or pd.isna(row.get("total_population")):
        return 50.0  # Neutral score for missing data

    if row["total_population"] < config.min_population:
        return 0.0  # Too small to analyze

    # Calculate actual ratio
    actual_ratio = (row["total_providers"] / row["total_population"]) * 10000

    # Score based on threshold
    if actual_ratio >= config.provider_ratio_threshold:
        return 0.0  # Adequate providers

    # Normalize shortage to 0-100 scale
    shortage_score = 100.0 * (1 - (actual_ratio / config.provider_ratio_threshold))

    return min(100.0, max(0.0, shortage_score))


def calculate_geographic_isolation_score(
    row: pd.Series,
    config: GapScoringConfig,
) -> float:
    """
    Calculate geographic isolation component of gap score.

    Remote counties with few providers have higher scores.
    Score ranges 0-100, where 100 indicates extreme isolation.

    Args:
        row: Series with provider data
        config: Gap scoring configuration

    Returns:
        Isolation score (0-100)
    """
    if pd.isna(row.get("total_providers")):
        return 100.0  # No providers = maximum isolation

    providers = row["total_providers"]

    # Score based on number of providers
    # Even one provider reduces isolation significantly
    if providers >= 10:
        return 0.0
    elif providers >= 5:
        return 25.0
    elif providers >= 1:
        return 60.0
    else:
        return 100.0


def calculate_rural_status_score(
    row: pd.Series,
    config: GapScoringConfig,
) -> float:
    """
    Calculate rural status component of gap score.

    Rural areas face additional healthcare access challenges.
    Score ranges 0-100, where 100 indicates remote rural area.

    Args:
        row: Series with rural_urban_code
        config: Gap scoring configuration

    Returns:
        Rural status score (0-100)
    """
    if pd.isna(row.get("rural_urban_code")):
        return 25.0  # Unknown = neutral

    try:
        code = int(row["rural_urban_code"])

        # Rural-Urban Continuum Code scale
        # Codes 1-3: Metro areas (low score)
        # Codes 4-6: Micropolitan/Rural (medium-high score)
        # Codes 7-9: Remote Rural (high score)

        if code <= 3:
            return 0.0  # Metro area
        elif code <= 6:
            return 50.0  # Rural/micropolitan
        else:
            return 100.0  # Remote rural

    except (ValueError, TypeError):
        return 25.0  # Unknown format = neutral


def calculate_population_vulnerability_score(
    row: pd.Series,
    config: GapScoringConfig,
) -> float:
    """
    Calculate population vulnerability component of gap score.

    Smaller populations may have more difficulty sustaining healthcare services.
    Score ranges 0-100, where 100 indicates very vulnerable population.

    Args:
        row: Series with population data
        config: Gap scoring configuration

    Returns:
        Vulnerability score (0-100)
    """
    if pd.isna(row.get("total_population")):
        return 50.0  # Unknown population

    pop = row["total_population"]

    # Counties with very small populations face challenges
    # in maintaining healthcare infrastructure
    if pop < 5000:
        return 100.0
    elif pop < 10000:
        return 75.0
    elif pop < 25000:
        return 50.0
    elif pop < 50000:
        return 25.0
    else:
        return 0.0  # Large populations typically have more healthcare options


def calculate_gap_score(
    row: pd.Series,
    config: GapScoringConfig,
) -> float:
    """
    Calculate comprehensive healthcare gap score.

    Combines multiple factors using weighted average:
    - Provider shortage (35%)
    - Geographic isolation (30%)
    - Population vulnerability (20%)
    - Rural status (15%)

    Gap score ranges 0-100:
    - 0-25: Low gap (adequate healthcare access)
    - 25-50: Medium gap (some access challenges)
    - 50-75: High gap (significant access challenges)
    - 75-100: Critical gap (severe access challenges)

    Args:
        row: Series with all required data
        config: Gap scoring configuration

    Returns:
        Overall gap score (0-100)
    """
    shortage = calculate_provider_shortage_score(row, config)
    isolation = calculate_geographic_isolation_score(row, config)
    vulnerability = calculate_population_vulnerability_score(row, config)
    rural = calculate_rural_status_score(row, config)

    # Weighted average
    gap_score = (
        (shortage * config.provider_shortage_weight) +
        (isolation * config.geographic_isolation_weight) +
        (vulnerability * config.population_vulnerability_weight) +
        (rural * config.rural_status_weight)
    )

    return min(100.0, max(0.0, gap_score))


def categorize_gap_level(score: float, config: GapScoringConfig) -> str:
    """
    Categorize gap score into level.

    Args:
        score: Numerical gap score (0-100)
        config: Gap scoring configuration

    Returns:
        Gap level category
    """
    if score < config.gap_score_low:
        return "low"
    elif score < config.gap_score_medium:
        return "medium"
    elif score < config.gap_score_high:
        return "high"
    else:
        return "critical"


def add_gap_scores(
    merged_df: pd.DataFrame,
    config: GapScoringConfig,
    logger: logging.Logger,
) -> pd.DataFrame:
    """
    Calculate gap scores for all counties.

    Args:
        merged_df: Merged dataset with all required columns
        config: Gap scoring configuration
        logger: Logger instance

    Returns:
        DataFrame with added gap score columns
    """
    logger.info("Calculating healthcare gap scores...")

    merged_df = merged_df.copy()

    # Calculate component scores
    merged_df["shortage_score"] = merged_df.apply(
        lambda row: calculate_provider_shortage_score(row, config),
        axis=1,
    )

    merged_df["isolation_score"] = merged_df.apply(
        lambda row: calculate_geographic_isolation_score(row, config),
        axis=1,
    )

    merged_df["vulnerability_score"] = merged_df.apply(
        lambda row: calculate_population_vulnerability_score(row, config),
        axis=1,
    )

    merged_df["rural_score"] = merged_df.apply(
        lambda row: calculate_rural_status_score(row, config),
        axis=1,
    )

    # Calculate overall gap score
    merged_df["gap_score"] = merged_df.apply(
        lambda row: calculate_gap_score(row, config),
        axis=1,
    )

    # Categorize gap level
    merged_df["gap_level"] = merged_df["gap_score"].apply(
        lambda score: categorize_gap_level(score, config),
    )

    logger.info("Gap scores calculated")
    logger.info(f"\nGap level distribution:")
    logger.info(merged_df["gap_level"].value_counts())

    return merged_df


# ============================================================================
# SUMMARY STATISTICS
# ============================================================================

def generate_summary_statistics(
    df: pd.DataFrame,
    logger: logging.Logger,
) -> Dict[str, Any]:
    """
    Generate summary statistics for the processed dataset.

    Args:
        df: Processed DataFrame with gap scores
        logger: Logger instance

    Returns:
        Dictionary of summary statistics
    """
    logger.info("Generating summary statistics...")

    stats = {
        "processing_timestamp": datetime.now().isoformat(),
        "dataset_summary": {
            "total_counties": len(df),
            "counties_with_providers": int((df["total_providers"] > 0).sum()),
            "counties_with_hpsa": int((df["hpsa_count"] > 0).sum()),
            "total_providers": int(df["total_providers"].sum()),
            "total_population": int(df["total_population"].sum()),
        },
        "gap_score_statistics": {
            "mean": float(df["gap_score"].mean()),
            "median": float(df["gap_score"].median()),
            "std": float(df["gap_score"].std()),
            "min": float(df["gap_score"].min()),
            "max": float(df["gap_score"].max()),
            "percentile_25": float(df["gap_score"].quantile(0.25)),
            "percentile_75": float(df["gap_score"].quantile(0.75)),
        },
        "gap_level_distribution": df["gap_level"].value_counts().to_dict(),
        "component_score_means": {
            "shortage": float(df["shortage_score"].mean()),
            "isolation": float(df["isolation_score"].mean()),
            "vulnerability": float(df["vulnerability_score"].mean()),
            "rural": float(df["rural_score"].mean()),
        },
        "high_gap_counties": df.nlargest(10, "gap_score")[
            ["county_fips", "county_name", "gap_score", "total_providers", "total_population"]
        ].to_dict(orient="records"),
    }

    return stats


def save_summary_statistics(
    stats: Dict[str, Any],
    output_path: Path,
    logger: logging.Logger,
) -> None:
    """
    Save summary statistics to JSON file.

    Args:
        stats: Statistics dictionary
        output_path: Output JSON file path
        logger: Logger instance
    """
    try:
        with open(output_path, "w") as f:
            json.dump(stats, f, indent=JSON_INDENT, default=str)

        logger.info(f"Summary statistics saved to {output_path}")

    except Exception as e:
        logger.error(f"Error saving summary statistics: {e}")


# ============================================================================
# MAIN TRANSFORMATION PIPELINE
# ============================================================================

def transform_all_data(
    config: Optional[GapScoringConfig] = None,
    logger: Optional[logging.Logger] = None,
) -> bool:
    """
    Orchestrate complete data transformation pipeline.

    Pipeline steps:
    1. Load raw data from downloads
    2. Process and clean each dataset
    3. Merge datasets by county
    4. Calculate gap scores
    5. Generate summary statistics
    6. Save processed outputs

    Args:
        config: Gap scoring configuration (uses defaults if not provided)
        logger: Logger instance (creates new if not provided)

    Returns:
        True if successful, False otherwise
    """
    if config is None:
        config = GapScoringConfig()

    if logger is None:
        logger = setup_logging()

    logger.info("=" * 70)
    logger.info("Healthcare AI Gap Finder - Data Transformation Pipeline")
    logger.info("=" * 70)
    logger.info(f"Gap scoring configuration: {asdict(config)}")

    try:
        # ====== LOAD RAW DATA ======
        logger.info("\n" + "=" * 70)
        logger.info("STEP 1: Loading Raw Data")
        logger.info("=" * 70)

        providers_raw = load_raw_data(CMS_PROVIDERS_RAW, logger)
        hpsa_raw = load_raw_data(HRSA_HPSA_RAW, logger)
        population_raw = load_raw_data(CENSUS_POPULATION_RAW, logger)

        if providers_raw is None or hpsa_raw is None or population_raw is None:
            logger.error("Failed to load required datasets")
            return False

        # ====== PROCESS DATA ======
        logger.info("\n" + "=" * 70)
        logger.info("STEP 2: Processing Datasets")
        logger.info("=" * 70)

        providers_clean = process_providers_data(providers_raw, logger)
        hpsa_clean = process_hpsa_data(hpsa_raw, logger)
        population_clean = process_population_data(population_raw, logger)

        # Save processed individual datasets
        logger.info("\nSaving processed individual datasets...")
        providers_clean.to_parquet(PROVIDERS_PROCESSED, compression=PARQUET_COMPRESSION)
        hpsa_clean.to_parquet(HPSA_PROCESSED, compression=PARQUET_COMPRESSION)
        population_clean.to_parquet(POPULATION_PROCESSED, compression=PARQUET_COMPRESSION)

        logger.info(f"Saved to parquet files in {PROCESSED_DATA_DIR}")

        # ====== MERGE DATA ======
        logger.info("\n" + "=" * 70)
        logger.info("STEP 3: Merging Datasets")
        logger.info("=" * 70)

        merged_df = merge_datasets(providers_clean, hpsa_clean, population_clean, logger)
        merged_df.to_parquet(GAPS_MERGED, compression=PARQUET_COMPRESSION)

        logger.info(f"Merged data saved to {GAPS_MERGED}")

        # ====== CALCULATE GAP SCORES ======
        logger.info("\n" + "=" * 70)
        logger.info("STEP 4: Calculating Gap Scores")
        logger.info("=" * 70)

        scored_df = add_gap_scores(merged_df, config, logger)
        scored_df.to_parquet(GAPS_SCORED, compression=PARQUET_COMPRESSION)

        logger.info(f"Scored data saved to {GAPS_SCORED}")

        # ====== GENERATE STATISTICS ======
        logger.info("\n" + "=" * 70)
        logger.info("STEP 5: Generating Summary Statistics")
        logger.info("=" * 70)

        stats = generate_summary_statistics(scored_df, logger)
        save_summary_statistics(stats, SUMMARY_STATS_JSON, logger)

        # Additional gap analysis summary
        gap_summary = {
            "timestamp": datetime.now().isoformat(),
            "critical_gap_counties": scored_df[scored_df["gap_level"] == "critical"][
                ["county_fips", "county_name", "gap_score", "gap_level"]
            ].sort_values("gap_score", ascending=False).head(20).to_dict(orient="records"),
            "recommendations": {
                "immediate_intervention": "Counties with critical gap scores require immediate AI intervention consideration",
                "priority_focus": "Focus on rural counties with shortage_score > 75 and isolation_score > 75",
                "ai_applications": [
                    "Telemedicine AI for remote diagnosis support",
                    "AI-powered scheduling for visiting specialist programs",
                    "Predictive health analytics for preventive care",
                    "Medical coding and documentation automation",
                    "Clinical decision support systems",
                ]
            }
        }

        save_summary_statistics(gap_summary, GAP_SUMMARY_JSON, logger)

        # ====== COMPLETION ======
        logger.info("\n" + "=" * 70)
        logger.info("TRANSFORMATION COMPLETE")
        logger.info("=" * 70)
        logger.info(f"\nOutput files generated:")
        logger.info(f"  - {PROVIDERS_PROCESSED}")
        logger.info(f"  - {HPSA_PROCESSED}")
        logger.info(f"  - {POPULATION_PROCESSED}")
        logger.info(f"  - {GAPS_MERGED}")
        logger.info(f"  - {GAPS_SCORED}")
        logger.info(f"  - {SUMMARY_STATS_JSON}")
        logger.info(f"  - {GAP_SUMMARY_JSON}")

        return True

    except Exception as e:
        logger.error(f"Transformation pipeline failed: {e}", exc_info=True)
        return False


if __name__ == "__main__":
    logger = setup_logging()
    success = transform_all_data(logger=logger)
    sys.exit(0 if success else 1)
