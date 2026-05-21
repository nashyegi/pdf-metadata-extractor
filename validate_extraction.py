#!/usr/bin/env python3
"""
Validation script to check extraction quality against PDF source.
"""
import sys
import logging
from src.utils.validator import ExtractionValidator
from src.utils.logger import MetadataLogger


def main():
    # Setup
    pdf_path = "input/HAP_Master_ICD_Index.pdf"
    csv_path = "output/HAP_Master_ICD_Index_metadata_20260521_154003.csv"
    report_path = "output/validation_report.txt"
    
    # Create logger
    metadata_logger = MetadataLogger("logs", "validation")
    logger = metadata_logger.logger
    
    # Create validator
    validator = ExtractionValidator(pdf_path, csv_path, logger)
    
    # Generate validation report
    results = validator.generate_validation_report(output_path=report_path)
    
    # Exit with appropriate code
    if results['failed'] > 0:
        print(f"\n⚠️  Validation found issues in {results['failed']} tables")
        sys.exit(1)
    else:
        print(f"\n✅ All {results['passed']} tables validated successfully!")
        sys.exit(0)


if __name__ == "__main__":
    main()
