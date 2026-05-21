"""
Fixed extraction using visual Table X: headers as boundaries.
Works like an optical scanner - detects "Table X:" headers visually to delimit tables.
"""

import sys
sys.path.insert(0, '/Users/nareshyegireddi/extract_metadata')

from src.core.visual_box_extractor import VisualBoxExtractor
from src.utils.logger import MetadataLogger
import fitz
import pandas as pd
import re

logger = MetadataLogger("logs", "10_tables_fixed")
extractor = VisualBoxExtractor(logger.logger)

doc = fitz.open('input/HAP_Master_ICD_Index.pdf')

# First pass: Find all "Table X:" headers and their page locations
table_headers = []
for page_num in range(len(doc)):
    page = doc[page_num]
    text = page.get_text()
    
    # Find all "Table X: table_name" patterns
    matches = re.finditer(r'Table\s+(\d+):\s+([a-z_]+(?:\s+\([^)]+\))?)', text, re.IGNORECASE)
    for match in matches:
        table_num = int(match.group(1))
        table_name = match.group(2).strip()
        
        # Avoid duplicates (same table number already found)
        if not any(t[0] == table_num for t in table_headers):
            table_headers.append((table_num, table_name, page_num))
            print(f"Found: Table {table_num}: {table_name} (Page {page_num})")

# Sort by table number
table_headers.sort(key=lambda x: x[0])

print(f"\nTotal tables found: {len(table_headers)}")
print(f"Extracting first 10 tables...\n")

# Extract first 10 tables
results = []
max_tables = 10

for i in range(min(max_tables, len(table_headers))):
    table_num, table_name, start_page = table_headers[i]
    
    # Determine end page (where next table starts, or end of doc)
    if i + 1 < len(table_headers):
        end_page = table_headers[i + 1][2]
    else:
        end_page = len(doc)
    
    print(f"\n{'='*80}")
    print(f"Extracting Table {table_num}: {table_name}")
    print(f"Pages {start_page} to {end_page - 1}")
    print(f"{'='*80}")
    
    field_count = 0
    
    # Extract from all pages belonging to this table
    for page_num in range(start_page, end_page):
        page = doc[page_num]
        
        # Get all tables on this page
        tabs = page.find_tables(vertical_strategy="lines", horizontal_strategy="lines")
        
        if not tabs.tables:
            continue
        
        for tab_idx, tab in enumerate(tabs.tables):
            df = tab.to_pandas()
            df = extractor._clean_table_dataframe(df)
            
            if df.empty or len(df) < 2:
                continue
            
            # Check if this is a metadata table
            is_metadata = False
            if 'FieldName' in str(df.columns):
                is_metadata = True
            elif len(df) > 0 and 'FieldName' in ' '.join([str(v) for v in df.iloc[0].values]):
                is_metadata = True
            
            if not is_metadata:
                continue
            
            # Extract fields
            for idx, row in df.iterrows():
                field_name = str(row.iloc[0]).strip() if len(row) > 0 else ''
                
                # Skip header rows and invalid entries
                if not field_name or field_name in ['nan', 'FieldName'] or len(field_name) < 2:
                    continue
                
                # Get metadata
                data_type = str(row.iloc[1]).strip() if len(row) > 1 else ''
                field_length = str(row.iloc[2]).strip() if len(row) > 2 else ''
                description = str(row.iloc[3]).strip() if len(row) > 3 else ''
                other_notes = str(row.iloc[4]).strip() if len(row) > 4 else ''
                
                results.append({
                    'table_number': table_num,
                    'table_name': table_name,
                    'page_number': page_num,
                    'column_name': field_name,
                    'data_type': data_type,
                    'field_length': field_length,
                    'description': description,
                    'other_notes': other_notes
                })
                field_count += 1
    
    print(f"Total fields extracted: {field_count}")

doc.close()

# Create DataFrame
df_results = pd.DataFrame(results)

print(f"\n{'='*80}")
print(f"EXTRACTION COMPLETE")
print(f"{'='*80}")
print(f"Tables extracted: {df_results['table_number'].nunique()}")
print(f"Total fields: {len(df_results)}")

# Save
df_results.to_csv('output/first_10_tables_fixed.csv', index=False)
df_results.to_excel('output/first_10_tables_fixed.xlsx', index=False, engine='openpyxl')

print(f"\nOutput files:")
print(f"  CSV:   output/first_10_tables_fixed.csv")
print(f"  Excel: output/first_10_tables_fixed.xlsx")

# Show table summary
print(f"\n{'='*80}")
print("Tables Summary:")
print(f"{'='*80}")
for tnum in sorted(df_results['table_number'].unique()):
    tdata = df_results[df_results['table_number'] == tnum]
    tname = tdata.iloc[0]['table_name']
    pages = sorted(tdata['page_number'].unique())
    page_range = f"{pages[0]}-{pages[-1]}" if len(pages) > 1 else str(pages[0])
    print(f"  Table {tnum}: {tname} - {len(tdata)} fields (Pages {page_range})")

# Validation
if 12 in df_results['table_number'].values:
    print(f"\n{'='*80}")
    print("✅ VALIDATION: Table 12 - bcarrier_claims")
    print(f"{'='*80}")
    
    bcarrier = df_results[df_results['table_number'] == 12]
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

if 13 in df_results['table_number'].values:
    print(f"\n{'='*80}")
    print("✅ VALIDATION: Table 13 - bcarrier_demo_codes")
    print(f"{'='*80}")
    
    demo = df_results[df_results['table_number'] == 13]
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
