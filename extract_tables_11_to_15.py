"""
Extract Tables 11-15 for thorough validation.
This includes bcarrier_claims and bcarrier_demo_codes.
"""

import sys
sys.path.insert(0, '/Users/nareshyegireddi/extract_metadata')

from src.core.visual_box_extractor import VisualBoxExtractor
from src.utils.logger import MetadataLogger
import fitz
import pandas as pd
from datetime import datetime
import re


def extract_tables_by_number(pdf_path: str, start_table: int = 11, end_table: int = 15):
    """Extract specific table numbers"""
    
    logger = MetadataLogger("logs", "tables_11_15")
    extractor = VisualBoxExtractor(logger.logger)
    
    doc = fitz.open(pdf_path)
    
    all_rows = []
    target_tables = set(range(start_table, end_table + 1))
    tables_extracted = {}
    
    print(f"Extracting Tables {start_table}-{end_table}...\n")
    
    for page_num in range(len(doc)):
        page = doc[page_num]
        page_text = page.get_text()
        
        # Find table numbers on this page
        table_matches = re.findall(r'Table\s+(\d+):\s+([a-z_]+)', page_text, re.IGNORECASE)
        
        # Check if any target tables are on this page
        page_has_target = False
        for table_num_str, table_name in table_matches:
            table_num = int(table_num_str)
            if table_num in target_tables:
                page_has_target = True
                if table_num not in tables_extracted:
                    tables_extracted[table_num] = table_name
                    print(f"Table {table_num}: {table_name} (Page {page_num})")
        
        # Also check continuation pages
        if "Continued" in page_text and tables_extracted:
            page_has_target = True
        
        if not page_has_target:
            continue
        
        # Extract all tables from this page
        tabs = page.find_tables(
            vertical_strategy="lines",
            horizontal_strategy="lines"
        )
        
        for tab_idx, tab in enumerate(tabs.tables):
            df = tab.to_pandas()
            df = extractor._clean_table_dataframe(df)
            
            if df is None or df.empty:
                continue
            
            # Determine which table this belongs to
            current_table_name = ""
            current_table_num = None
            
            # Check for table name on this page
            if table_matches:
                if tab_idx < len(table_matches):
                    current_table_num = int(table_matches[tab_idx][0])
                    current_table_name = table_matches[tab_idx][1]
                else:
                    # Use first table on page
                    current_table_num = int(table_matches[0][0])
                    current_table_name = table_matches[0][1]
            else:
                # Continuation page - use last extracted table
                if tables_extracted:
                    current_table_num = max(tables_extracted.keys())
                    current_table_name = tables_extracted[current_table_num]
            
            # Skip if not a target table
            if current_table_num not in target_tables:
                continue
            
            # Check if this is a metadata table
            if 'FieldName' in df.columns or 'FieldName' in str(df.iloc[0].values):
                # Find header row
                header_row_idx = -1
                for idx, row in df.iterrows():
                    if 'FieldName' in str(row.values):
                        header_row_idx = idx
                        break
                
                if header_row_idx >= 0:
                    df.columns = df.iloc[header_row_idx].values
                    df = df.iloc[header_row_idx + 1:].reset_index(drop=True)
                
                # Extract fields
                fields_extracted = 0
                for idx, row in df.iterrows():
                    field_name = str(row.get('FieldName', row.iloc[0] if len(row) > 0 else "")).strip()
                    field_type = str(row.get('FieldType', row.iloc[1] if len(row) > 1 else "")).strip()
                    field_length = str(row.get('FieldLength', row.iloc[2] if len(row) > 2 else "")).strip()
                    description = str(row.get('Field Description', row.iloc[3] if len(row) > 3 else "")).strip()
                    other_notes = str(row.get('OtherNotes', row.iloc[4] if len(row) > 4 else "")).strip()
                    
                    if not field_name or len(field_name) < 2 or field_name.lower() in ['fieldname', 'nan']:
                        continue
                    
                    all_rows.append({
                        'table_number': current_table_num,
                        'table_name': current_table_name,
                        'page_number': page_num,
                        'column_name': field_name,
                        'data_type': field_type,
                        'field_length': field_length,
                        'description': description,
                        'other_notes': other_notes
                    })
                    fields_extracted += 1
                
                if fields_extracted > 0:
                    print(f"  Page {page_num}: Extracted {fields_extracted} fields")
    
    doc.close()
    
    # Create DataFrame
    results_df = pd.DataFrame(all_rows)
    
    # Save outputs
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_path = f"output/tables_{start_table}_to_{end_table}_{timestamp}.csv"
    excel_path = f"output/tables_{start_table}_to_{end_table}_{timestamp}.xlsx"
    
    results_df.to_csv(csv_path, index=False)
    results_df.to_excel(excel_path, index=False, engine='openpyxl')
    
    print(f"\n{'='*80}")
    print("EXTRACTION COMPLETE")
    print(f"{'='*80}")
    print(f"Tables extracted: {sorted(results_df['table_number'].unique())}")
    print(f"Total columns: {len(results_df)}")
    print(f"CSV: {csv_path}")
    print(f"Excel: {excel_path}")
    print(f"{'='*80}\n")
    
    return results_df


if __name__ == "__main__":
    # Extract tables 11-15
    df = extract_tables_by_number('input/HAP_Master_ICD_Index.pdf', 11, 15)
    
    # Show summary
    print("Tables extracted:")
    for table_num in sorted(df['table_number'].unique()):
        table_data = df[df['table_number'] == table_num]
        table_name = table_data.iloc[0]['table_name']
        count = len(table_data)
        print(f"  Table {table_num}: {table_name} - {count} fields")
    
    # Validate bcarrier_claims (Table 12)
    if 12 in df['table_number'].values:
        print(f"\n{'='*80}")
        print("✅ Table 12: bcarrier_claims")
        print(f"{'='*80}")
        
        bcarrier = df[df['table_number'] == 12]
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
    
    # Validate bcarrier_demo_codes (Table 13)
    if 13 in df['table_number'].values:
        print(f"\n{'='*80}")
        print("✅ Table 13: bcarrier_demo_codes")
        print(f"{'='*80}")
        
        demo = df[df['table_number'] == 13]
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
