"""
Sequential page-by-page extraction - NO page mapping.
Goes through pages sequentially, tracks current table, switches when new table detected.
"""

import sys
sys.path.insert(0, '/Users/nareshyegireddi/extract_metadata')

from src.core.visual_box_extractor import VisualBoxExtractor
from src.utils.logger import MetadataLogger
import fitz
import pandas as pd
import re

logger = MetadataLogger("logs", "sequential")
extractor = VisualBoxExtractor(logger.logger)

doc = fitz.open('input/HAP_Master_ICD_Index.pdf')

results = []

# State tracking
current_table_num = None
current_table_name = None

# Process pages sequentially
for page_num in range(36, 60):  # Pages 36-59 for Tables 11-20
    page = doc[page_num]
    page_text = page.get_text()
    
    # Check if new table(s) start on this page
    table_headers = list(re.finditer(r'Table\s+(\d+):\s+([^\n]+)', page_text, re.IGNORECASE))
    
    # Get all visual tables on this page
    tabs = page.find_tables(vertical_strategy="lines", horizontal_strategy="lines")
    
    if not tabs.tables:
        continue
    
    print(f"\nPage {page_num}: {len(table_headers)} header(s), {len(tabs.tables)} visual table(s)")
    
    # Process each visual table on this page
    for visual_idx, tab in enumerate(tabs.tables):
        df = tab.to_pandas()
        df = extractor._clean_table_dataframe(df)
        
        if df.empty:
            continue
        
        # Check if this visual table corresponds to a new table header
        # If we have table headers on this page, match them to visual tables
        if table_headers and visual_idx < len(table_headers):
            # New table starting
            match = table_headers[visual_idx]
            new_table_num = int(match.group(1))
            new_table_name = match.group(2).strip()
            
            # Switch to new table
            if new_table_num != current_table_num:
                current_table_num = new_table_num
                current_table_name = new_table_name
                print(f"  Switched to Table {current_table_num}: {current_table_name}")
        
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
        field_count = 0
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
            field_count += 1
        
        if field_count > 0:
            print(f"    Visual table {visual_idx}: {field_count} fields for Table {current_table_num}")

doc.close()

# Create DataFrame
df_results = pd.DataFrame(results)

# Save
df_results.to_csv('output/sequential_extraction.csv', index=False)
df_results.to_excel('output/sequential_extraction.xlsx', index=False, engine='openpyxl')

print(f"\n{'='*80}")
print("EXTRACTION COMPLETE")
print(f"{'='*80}")
print(f"Total fields: {len(df_results)}")
print(f"\nOutput:")
print(f"  CSV:   output/sequential_extraction.csv")
print(f"  Excel: output/sequential_extraction.xlsx")

# Summary
print(f"\n{'='*80}")
print("Tables Summary:")
print(f"{'='*80}")
for tnum in sorted(df_results['table_number'].unique()):
    tdata = df_results[df_results['table_number'] == tnum]
    tname = tdata.iloc[0]['table_name']
    pages = sorted(tdata['page_number'].unique())
    page_range = f"{pages[0]}-{pages[-1]}" if len(pages) > 1 else str(pages[0])
    print(f"  Table {tnum:2d}: {tname:30s} - {len(tdata):3d} fields (Pages {page_range})")

# Validate key tables
if 11 in df_results['table_number'].values:
    print(f"\n{'='*80}")
    print("✅ Table 11: Control")
    print(f"{'='*80}")
    t11 = df_results[df_results['table_number'] == 11]
    print(f"Fields: {len(t11)}")
    for fname in t11['column_name'].values:
        print(f"  - {fname}")

if 12 in df_results['table_number'].values:
    print(f"\n{'='*80}")
    print("✅ Table 12: bcarrier_claims")
    print(f"{'='*80}")
    t12 = df_results[df_results['table_number'] == 12]
    print(f"Total fields: {len(t12)}")
    
    targets = ['PRNCPAL_DGNS_VRSN_CD', 'ICD_DGNS_CD1', 'ICD_DGNS_VRSN_CD1']
    found = sum(1 for t in targets if t in t12['column_name'].values)
    print(f"Sample ICD fields: {found}/{len(targets)}")

if 13 in df_results['table_number'].values:
    print(f"\n{'='*80}")
    print("✅ Table 13: bcarrier_demo_codes")
    print(f"{'='*80}")
    t13 = df_results[df_results['table_number'] == 13]
    print(f"Total fields: {len(t13)}")
    
    targets = ['BENE_ID', 'CLM_ID', 'DEMO_ID_SQNC_NUM']
    found = sum(1 for t in targets if t in t13['column_name'].values)
    print(f"Sample demo fields: {found}/{len(targets)}")

print(f"\n{'='*80}")
