"""
Test the visual box-based extraction on the problematic bcarrier_claims table.
"""

import sys
sys.path.insert(0, '/Users/nareshyegireddi/extract_metadata')

from src.core.visual_box_extractor import VisualBoxExtractor, MultiPageTableExtractor
from src.utils.logger import MetadataLogger
import fitz
import pandas as pd

# Setup
logger = MetadataLogger("logs", "visual_test")
extractor = VisualBoxExtractor(logger.logger)

# Open PDF
doc = fitz.open('input/HAP_Master_ICD_Index.pdf')

# Test on page 38 (has PRNCPAL_DGNS_VRSN_CD, ICD_DGNS_CD1, etc.)
print("=== Testing Visual Box Extraction on Page 38 ===\n")

page = doc[38]
df = extractor.extract_table_from_page(page, "bcarrier_claims")

if df is not None and not df.empty:
    print(f"Extracted table: {len(df)} rows x {len(df.columns)} columns\n")
    
    # Show column names
    print("Column names:")
    for col in df.columns:
        print(f"  {col}")
    
    # Show first 20 rows
    print("\nFirst 20 rows:")
    print(df.head(20).to_string(index=False))
    
    # Validate against screenshot fields
    print("\n=== Validation: Checking for screenshot fields ===")
    
    # Assuming first column has field names
    if len(df.columns) > 0:
        field_col = df.iloc[:, 0]
        
        target_fields = [
            'PRNCPAL_DGNS_VRSN_CD',
            'ICD_DGNS_CD1',
            'ICD_DGNS_VRSN_CD1',
            'ICD_DGNS_CD2',
            'ICD_DGNS_VRSN_CD2',
            'ICD_DGNS_CD3',
            'ICD_DGNS_VRSN_CD3',
            'ICD_DGNS_CD4',
            'ICD_DGNS_VRSN_CD4',
            'ICD_DGNS_CD5',
            'ICD_DGNS_CD6',
            'ICD_DGNS_CD7',
            'ICD_DGNS_CD8'
        ]
        
        found_count = 0
        for field in target_fields:
            if any(field in str(val) for val in field_col):
                print(f"  ✅ {field}")
                found_count += 1
            else:
                print(f"  ❌ {field}")
        
        print(f"\nAccuracy: {found_count}/{len(target_fields)} ({found_count/len(target_fields)*100:.0f}%)")
else:
    print("❌ Failed to extract table")

doc.close()
