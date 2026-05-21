"""
FINAL PRODUCTION SCRIPT
Sequential page-by-page extraction for entire PDF.
Works like an optical scanner - processes pages sequentially, tracks current table,
switches when new table header detected.
"""

import sys
sys.path.insert(0, '/Users/nareshyegireddi/extract_metadata')

from src.core.visual_box_extractor import VisualBoxExtractor
from src.utils.logger import MetadataLogger
import fitz
import pandas as pd
import re
from datetime import datetime

logger = MetadataLogger("logs", "full_extraction")
extractor = VisualBoxExtractor(logger.logger)

doc = fitz.open('input/HAP_Master_ICD_Index.pdf')

results = []

# State tracking
current_table_num = None
current_table_name = None

print(f"Processing {len(doc)} pages...\n")

# Process all pages sequentially
for page_num in range(len(doc)):
    page = doc[page_num]
    page_text = page.get_text()
    
    # Check if new table(s) start on this page
    table_headers = list(re.finditer(r'Table\s+(\d+):\s+([^\n]+)', page_text, re.IGNORECASE))
    
    # Get all visual tables on this page
    tabs = page.find_tables(vertical_strategy="lines", horizontal_strategy="lines")
    
    if not tabs.tables:
        continue
    
    # Progress indicator
    if page_num % 100 == 0:
        print(f"Processing page {page_num}...")
    
    # Process each visual table on this page
    for visual_idx, tab in enumerate(tabs.tables):
        df = tab.to_pandas()
        df = extractor._clean_table_dataframe(df)
        
        if df.empty:
            continue
        
        # Check if this visual table corresponds to a new table header
        if table_headers and visual_idx < len(table_headers):
            # New table starting
            match = table_headers[visual_idx]
            new_table_num = int(match.group(1))
            new_table_name = match.group(2).strip()
            
            # Switch to new table
            if new_table_num != current_table_num:
                if current_table_num is not None:
                    # Log completion of previous table
                    prev_count = len([r for r in results if r['table_number'] == current_table_num])
                    print(f"  Table {current_table_num}: {current_table_name} - {prev_count} fields")
                
                current_table_num = new_table_num
                current_table_name = new_table_name
                print(f"\nPage {page_num}: Starting Table {current_table_num}: {current_table_name}")
        
        # If no current table, skip
        if current_table_num is None:
            continue
        
        # Check if this is a metadata table
        is_metadata = False
        if 'FieldName' in str(df.columns):
            is_metadata = True
        elif len(df) > 0 and 'FieldName' in str(df.iloc[0].values):
            is_metadata = True
        
        if not is_metadata:
            continue
        
        # Extract all fields from this visual table
        for idx, row in df.iterrows():
            field_name = str(row.iloc[0]).strip() if len(row) > 0 else ''
            
            if not field_name or field_name in ['nan', 'FieldName'] or len(field_name) < 2:
                continue
            
            results.append({
                'table_number': current_table_num,
                'table_name': current_table_name,
                'page_number': page_num,
                'column_name': field_name,
                'data_type': str(row.iloc[1]).strip() if len(row) > 1 else '',
                'field_length': str(row.iloc[2]).strip() if len(row) > 2 else '',
                'description': str(row.iloc[3]).strip() if len(row) > 3 else '',
                'other_notes': str(row.iloc[4]).strip() if len(row) > 4 else ''
            })

# Log final table
if current_table_num is not None:
    final_count = len([r for r in results if r['table_number'] == current_table_num])
    print(f"  Table {current_table_num}: {current_table_name} - {final_count} fields")

doc.close()

# Create DataFrame
df_results = pd.DataFrame(results)

# Generate output filenames
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
csv_path = f"output/HAP_Master_ICD_Index_COMPLETE_{timestamp}.csv"
excel_path = f"output/HAP_Master_ICD_Index_COMPLETE_{timestamp}.xlsx"

# Save
df_results.to_csv(csv_path, index=False)
df_results.to_excel(excel_path, index=False, engine='openpyxl')

print(f"\n{'='*80}")
print("EXTRACTION COMPLETE")
print(f"{'='*80}")
print(f"Tables extracted: {df_results['table_number'].nunique()}")
print(f"Total fields: {len(df_results)}")
print(f"\nOutput files:")
print(f"  CSV:   {csv_path}")
print(f"  Excel: {excel_path}")

# Summary statistics
print(f"\n{'='*80}")
print("Summary Statistics:")
print(f"{'='*80}")
print(f"Unique tables: {df_results['table_number'].nunique()}")
print(f"Total columns: {len(df_results):,}")
print(f"Pages processed: {len(doc)}")
print(f"Columns with data types: {df_results['data_type'].notna().sum():,} ({df_results['data_type'].notna().sum()/len(df_results)*100:.1f}%)")
print(f"Columns with descriptions: {df_results['description'].notna().sum():,} ({df_results['description'].notna().sum()/len(df_results)*100:.1f}%)")

# Show first 20 tables
print(f"\n{'='*80}")
print("First 20 Tables:")
print(f"{'='*80}")
for tnum in sorted(df_results['table_number'].unique())[:20]:
    tdata = df_results[df_results['table_number'] == tnum]
    tname = tdata.iloc[0]['table_name']
    print(f"  Table {tnum:3d}: {tname:35s} - {len(tdata):4d} fields")

# Validate key tables
print(f"\n{'='*80}")
print("Validation: Key Tables")
print(f"{'='*80}")

if 12 in df_results['table_number'].values:
    t12 = df_results[df_results['table_number'] == 12]
    icd_targets = ['PRNCPAL_DGNS_VRSN_CD', 'ICD_DGNS_CD1', 'ICD_DGNS_VRSN_CD1', 
                   'ICD_DGNS_CD2', 'ICD_DGNS_CD3', 'ICD_DGNS_CD4']
    found = sum(1 for t in icd_targets if t in t12['column_name'].values)
    print(f"Table 12 (bcarrier_claims): {len(t12)} fields, ICD fields: {found}/{len(icd_targets)}")

if 13 in df_results['table_number'].values:
    t13 = df_results[df_results['table_number'] == 13]
    demo_targets = ['BENE_ID', 'CLM_ID', 'DEMO_ID_SQNC_NUM', 'DEMO_ID_NUM', 'DEMO_INFO_TXT']
    found = sum(1 for t in demo_targets if t in t13['column_name'].values)
    print(f"Table 13 (bcarrier_demo_codes): {len(t13)} fields, Demo fields: {found}/{len(demo_targets)}")

print(f"\n{'='*80}")
print("Extraction complete! Files ready for validation.")
print(f"{'='*80}")
