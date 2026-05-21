"""
Simple extraction of first 10 complete tables for validation.
Focus on getting accurate metadata: table name, field name, data type, length, description.
"""

import sys
sys.path.insert(0, '/Users/nareshyegireddi/extract_metadata')

from src.core.visual_box_extractor import VisualBoxExtractor
from src.utils.logger import MetadataLogger
import fitz
import pandas as pd
import re

logger = MetadataLogger("logs", "10_tables")
extractor = VisualBoxExtractor(logger.logger)

doc = fitz.open('input/HAP_Master_ICD_Index.pdf')

results = []
table_count = 0
max_tables = 10

# Start from page 36 (Table 11: Control) through page 50
for page_num in range(36, 60):
    if table_count >= max_tables:
        break
    
    page = doc[page_num]
    page_text = page.get_text()
    
    # Find table name from page
    table_name_match = re.search(r'Table\s+\d+:\s+([a-z_]+)', page_text, re.IGNORECASE)
    current_table_name = table_name_match.group(1) if table_name_match else f"table_page_{page_num}"
    
    # Extract tables
    tabs = page.find_tables(vertical_strategy="lines", horizontal_strategy="lines")
    
    if not tabs.tables:
        continue
    
    for tab_idx, tab in enumerate(tabs.tables):
        if table_count >= max_tables:
            break
        
        df = tab.to_pandas()
        df = extractor._clean_table_dataframe(df)
        
        if df.empty or len(df) < 2:
            continue
        
        # Check if this is a metadata table (has FieldName in first row or column names)
        is_metadata_table = False
        
        # Check column names
        if 'FieldName' in str(df.columns):
            is_metadata_table = True
        
        # Check first row
        if not is_metadata_table and len(df) > 0:
            first_row_str = ' '.join([str(v) for v in df.iloc[0].values])
            if 'FieldName' in first_row_str:
                is_metadata_table = True
        
        if not is_metadata_table:
            continue
        
        # This is a new table
        if tab_idx == 0 or 'Table' in page_text:
            table_count += 1
            print(f"\nTable {table_count}: {current_table_name} (Page {page_num})")
        
        # Extract fields from this table
        field_count = 0
        for idx, row in df.iterrows():
            # Get field name (first column)
            field_name = str(row.iloc[0]).strip() if len(row) > 0 else ''
            
            # Skip header rows and invalid entries
            if not field_name or field_name in ['nan', 'FieldName'] or len(field_name) < 2:
                continue
            
            # Get other metadata
            data_type = str(row.iloc[1]).strip() if len(row) > 1 else ''
            field_length = str(row.iloc[2]).strip() if len(row) > 2 else ''
            description = str(row.iloc[3]).strip() if len(row) > 3 else ''
            other_notes = str(row.iloc[4]).strip() if len(row) > 4 else ''
            
            results.append({
                'table_number': table_count,
                'table_name': current_table_name,
                'page_number': page_num,
                'column_name': field_name,
                'data_type': data_type,
                'field_length': field_length,
                'description': description,
                'other_notes': other_notes
            })
            field_count += 1
        
        if field_count > 0:
            print(f"  Extracted {field_count} fields")

doc.close()

# Create DataFrame
df_results = pd.DataFrame(results)

print(f"\n{'='*80}")
print(f"EXTRACTION COMPLETE")
print(f"{'='*80}")
print(f"Tables extracted: {table_count}")
print(f"Total fields: {len(df_results)}")

# Save
df_results.to_csv('output/first_10_tables_validated.csv', index=False)
df_results.to_excel('output/first_10_tables_validated.xlsx', index=False, engine='openpyxl')

print(f"\nOutput files:")
print(f"  CSV:   output/first_10_tables_validated.csv")
print(f"  Excel: output/first_10_tables_validated.xlsx")

# Show table summary
print(f"\n{'='*80}")
print("Tables Summary:")
print(f"{'='*80}")
for tnum in sorted(df_results['table_number'].unique()):
    tdata = df_results[df_results['table_number'] == tnum]
    tname = tdata.iloc[0]['table_name']
    print(f"  Table {tnum}: {tname} - {len(tdata)} fields")

# Validation
if 'bcarrier_claims' in df_results['table_name'].values:
    print(f"\n{'='*80}")
    print("✅ VALIDATION: bcarrier_claims")
    print(f"{'='*80}")
    
    bcarrier = df_results[df_results['table_name'] == 'bcarrier_claims']
    print(f"Total fields: {len(bcarrier)}")
    
    targets = [
        'PRNCPAL_DGNS_VRSN_CD',
        'ICD_DGNS_CD1', 'ICD_DGNS_VRSN_CD1',
        'ICD_DGNS_CD2', 'ICD_DGNS_VRSN_CD2',
        'ICD_DGNS_CD3', 'ICD_DGNS_CD4', 'ICD_DGNS_CD5',
        'ICD_DGNS_CD6', 'ICD_DGNS_CD7', 'ICD_DGNS_CD8'
    ]
    
    found = 0
    for t in targets:
        if t in bcarrier['column_name'].values:
            print(f"  ✅ {t}")
            found += 1
        else:
            print(f"  ❌ {t}")
    
    print(f"\nAccuracy: {found}/{len(targets)} ({found/len(targets)*100:.0f}%)")

if 'bcarrier_demo_codes' in df_results['table_name'].values:
    print(f"\n{'='*80}")
    print("✅ VALIDATION: bcarrier_demo_codes")
    print(f"{'='*80}")
    
    demo = df_results[df_results['table_name'] == 'bcarrier_demo_codes']
    print(f"Total fields: {len(demo)}")
    
    targets = ['BENE_ID', 'CLM_ID', 'CLM_TYPE', 'DEMO_ID_SQNC_NUM', 
               'DEMO_ID_NUM', 'DEMO_INFO_TXT', 'HHDC_FILE', 'HHDC_REQ', 'HHDC_REQ_YEAR']
    
    found = 0
    for t in targets:
        if t in demo['column_name'].values:
            print(f"  ✅ {t}")
            found += 1
        else:
            print(f"  ❌ {t}")
    
    print(f"\nAccuracy: {found}/{len(targets)} ({found/len(targets)*100:.0f}%)")

print(f"\n{'='*80}")
