"""
FINAL CORRECTED VERSION
Extracts Tables 11-20 using visual optical scanning approach.
Properly handles multiple tables on the same page.
"""

import sys
sys.path.insert(0, '/Users/nareshyegireddi/extract_metadata')

from src.core.visual_box_extractor import VisualBoxExtractor
from src.utils.logger import MetadataLogger
import fitz
import pandas as pd
import re

logger = MetadataLogger("logs", "tables_11_20_correct")
extractor = VisualBoxExtractor(logger.logger)

doc = fitz.open('input/HAP_Master_ICD_Index.pdf')

# Build complete table map
table_info = {}  # table_num -> (table_name, start_page, end_page)

for page_num in range(100):
    page = doc[page_num]
    text = page.get_text()
    
    # Find all table headers on this page
    matches = list(re.finditer(r'Table\s+(\d+):\s+([^\n]+)', text, re.IGNORECASE))
    for match in matches:
        table_num = int(match.group(1))
        table_name = match.group(2).strip()
        
        if table_num not in table_info:
            table_info[table_num] = {
                'name': table_name,
                'start_page': page_num,
                'end_page': None
            }

# Calculate end pages
sorted_tables = sorted(table_info.keys())
for i, table_num in enumerate(sorted_tables):
    if i + 1 < len(sorted_tables):
        next_table = sorted_tables[i + 1]
        # End page is one before next table starts, UNLESS they're on the same page
        next_start = table_info[next_table]['start_page']
        current_start = table_info[table_num]['start_page']
        
        if next_start == current_start:
            # Both tables on same page - this table only exists on this page
            table_info[table_num]['end_page'] = current_start + 1
        else:
            table_info[table_num]['end_page'] = next_start
    else:
        table_info[table_num]['end_page'] = 100

# Extract Tables 11-20
results = []

for table_num in range(11, 21):
    if table_num not in table_info:
        print(f"Table {table_num}: NOT FOUND")
        continue
    
    info = table_info[table_num]
    table_name = info['name']
    start_page = info['start_page']
    end_page = info['end_page']
    
    print(f"\nTable {table_num}: {table_name}")
    print(f"  Pages: {start_page} to {end_page - 1}")
    
    field_count = 0
    
    # Process all pages for this table
    for page_num in range(start_page, end_page):
        page = doc[page_num]
        page_text = page.get_text()
        
        # Find which table numbers appear on this page
        tables_on_page = [int(t) for t in re.findall(r'Table\s+(\d+):', page_text, re.IGNORECASE)]
        
        # Get visual tables
        tabs = page.find_tables(vertical_strategy="lines", horizontal_strategy="lines")
        
        # Determine which visual table(s) to extract
        if table_num in tables_on_page:
            # This table has a header on this page
            visual_idx = tables_on_page.index(table_num)
            
            if visual_idx < len(tabs.tables):
                # Extract this specific visual table
                tab = tabs.tables[visual_idx]
                df = tab.to_pandas()
                df = extractor._clean_table_dataframe(df)
                
                # Extract fields
                for idx, row in df.iterrows():
                    field_name = str(row.iloc[0]).strip() if len(row) > 0 else ''
                    
                    if not field_name or field_name in ['nan', 'FieldName'] or len(field_name) < 2:
                        continue
                    
                    results.append({
                        'table_number': table_num,
                        'table_name': table_name,
                        'page_number': page_num,
                        'column_name': field_name,
                        'data_type': str(row.iloc[1]).strip() if len(row) > 1 else '',
                        'field_length': str(row.iloc[2]).strip() if len(row) > 2 else '',
                        'description': str(row.iloc[3]).strip() if len(row) > 3 else '',
                        'other_notes': str(row.iloc[4]).strip() if len(row) > 4 else ''
                    })
                    field_count += 1
        else:
            # Continuation page - extract all metadata tables
            for tab in tabs.tables:
                df = tab.to_pandas()
                df = extractor._clean_table_dataframe(df)
                
                if df.empty:
                    continue
                
                # Check if metadata table
                if not ('FieldName' in str(df.columns) or ('FieldName' in str(df.iloc[0].values) if len(df) > 0 else False)):
                    continue
                
                for idx, row in df.iterrows():
                    field_name = str(row.iloc[0]).strip() if len(row) > 0 else ''
                    
                    if not field_name or field_name in ['nan', 'FieldName'] or len(field_name) < 2:
                        continue
                    
                    results.append({
                        'table_number': table_num,
                        'table_name': table_name,
                        'page_number': page_num,
                        'column_name': field_name,
                        'data_type': str(row.iloc[1]).strip() if len(row) > 1 else '',
                        'field_length': str(row.iloc[2]).strip() if len(row) > 2 else '',
                        'description': str(row.iloc[3]).strip() if len(row) > 3 else '',
                        'other_notes': str(row.iloc[4]).strip() if len(row) > 4 else ''
                    })
                    field_count += 1
    
    print(f"  Fields extracted: {field_count}")

doc.close()

# Create DataFrame
df_results = pd.DataFrame(results)

# Save
df_results.to_csv('output/tables_11_20_FINAL.csv', index=False)
df_results.to_excel('output/tables_11_20_FINAL.xlsx', index=False, engine='openpyxl')

print(f"\n{'='*80}")
print("EXTRACTION COMPLETE")
print(f"{'='*80}")
print(f"Tables extracted: {len(df_results['table_number'].unique())}")
print(f"Total fields: {len(df_results)}")
print(f"\nOutput files:")
print(f"  CSV:   output/tables_11_20_FINAL.csv")
print(f"  Excel: output/tables_11_20_FINAL.xlsx")

# Detailed summary
print(f"\n{'='*80}")
print("Tables Summary:")
print(f"{'='*80}")
for tnum in sorted(df_results['table_number'].unique()):
    tdata = df_results[df_results['table_number'] == tnum]
    tname = tdata.iloc[0]['table_name']
    pages = sorted(tdata['page_number'].unique())
    page_range = f"{pages[0]}-{pages[-1]}" if len(pages) > 1 else str(pages[0])
    print(f"  Table {tnum:2d}: {tname:30s} - {len(tdata):3d} fields (Pages {page_range})")

# Validate Table 11
if 11 in df_results['table_number'].values:
    print(f"\n{'='*80}")
    print("✅ Table 11: Control (CT) file")
    print(f"{'='*80}")
    t11 = df_results[df_results['table_number'] == 11]
    print(f"Fields: {len(t11)}")
    print("Field names:")
    for fname in t11['column_name'].values:
        print(f"  - {fname}")
else:
    print(f"\n❌ Table 11 NOT FOUND")

# Validate Table 12
if 12 in df_results['table_number'].values:
    print(f"\n{'='*80}")
    print("✅ Table 12: bcarrier_claims")
    print(f"{'='*80}")
    t12 = df_results[df_results['table_number'] == 12]
    print(f"Total fields: {len(t12)}")
    
    targets = ['PRNCPAL_DGNS_VRSN_CD', 'ICD_DGNS_CD1', 'ICD_DGNS_VRSN_CD1', 
               'ICD_DGNS_CD2', 'ICD_DGNS_VRSN_CD2', 'ICD_DGNS_CD3', 
               'ICD_DGNS_CD4', 'ICD_DGNS_CD5', 'ICD_DGNS_CD6', 
               'ICD_DGNS_CD7', 'ICD_DGNS_CD8']
    
    found = sum(1 for t in targets if t in t12['column_name'].values)
    print(f"ICD fields: {found}/{len(targets)} ({found/len(targets)*100:.0f}%)")

# Validate Table 13
if 13 in df_results['table_number'].values:
    print(f"\n{'='*80}")
    print("✅ Table 13: bcarrier_demo_codes")
    print(f"{'='*80}")
    t13 = df_results[df_results['table_number'] == 13]
    print(f"Total fields: {len(t13)}")
    
    targets = ['BENE_ID', 'CLM_ID', 'CLM_TYPE', 'DEMO_ID_SQNC_NUM', 
               'DEMO_ID_NUM', 'DEMO_INFO_TXT', 'HHDC_FILE', 'HHDC_REQ', 'HHDC_REQ_YEAR']
    
    found = sum(1 for t in targets if t in t13['column_name'].values)
    print(f"Demo fields: {found}/{len(targets)} ({found/len(targets)*100:.0f}%)")

print(f"\n{'='*80}")
