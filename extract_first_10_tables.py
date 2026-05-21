"""
Extract and validate first 10 tables only for thorough testing.
"""

import sys
sys.path.insert(0, '/Users/nareshyegireddi/extract_metadata')

from src.core.visual_box_extractor import VisualBoxExtractor
from src.utils.logger import MetadataLogger
import fitz
import pandas as pd
from datetime import datetime
import re


def find_table_name(page_text: str) -> str:
    """Extract table name from page text"""
    match = re.search(r'Table\s+\d+:\s+([a-z_]+)', page_text, re.IGNORECASE)
    if match:
        return match.group(1).strip()
    
    match = re.search(r'\d+\.\d+\.\d+\.\d+\s+([a-z_]+)', page_text, re.IGNORECASE)
    if match:
        return match.group(1).strip()
    
    return ""


def extract_first_n_tables(pdf_path: str, num_tables: int = 10):
    """Extract first N tables for validation"""
    
    logger = MetadataLogger("logs", "first_10_tables")
    extractor = VisualBoxExtractor(logger.logger)
    
    doc = fitz.open(pdf_path)
    
    all_rows = []
    tables_found = 0
    current_table_name = ""
    table_number = 0
    
    print(f"Extracting first {num_tables} tables...\n")
    
    for page_num in range(len(doc)):
        if tables_found >= num_tables:
            break
            
        page = doc[page_num]
        page_text = page.get_text()
        
        # Check if this page has a table
        if "FieldName" not in page_text and "Table" not in page_text:
            continue
        
        # Extract all tables from this page
        tabs = page.find_tables(
            vertical_strategy="lines",
            horizontal_strategy="lines"
        )
        
        for tab_idx, tab in enumerate(tabs.tables):
            if tables_found >= num_tables:
                break
                
            df = tab.to_pandas()
            df = extractor._clean_table_dataframe(df)
            
            if df is None or df.empty:
                continue
            
            # Detect table name
            table_name = find_table_name(page_text)
            
            # For multi-table pages, check for multiple table names
            if tab_idx > 0:
                all_table_matches = re.findall(r'Table\s+\d+:\s+([a-z_]+)', page_text, re.IGNORECASE)
                if len(all_table_matches) > tab_idx:
                    table_name = all_table_matches[tab_idx]
            
            # Update current table name if new
            if table_name and table_name != current_table_name:
                current_table_name = table_name
                table_number += 1
                tables_found += 1
                print(f"Table {tables_found}: '{current_table_name}' (Page {page_num})")
            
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
                for idx, row in df.iterrows():
                    field_name = str(row.get('FieldName', row.iloc[0] if len(row) > 0 else "")).strip()
                    field_type = str(row.get('FieldType', row.iloc[1] if len(row) > 1 else "")).strip()
                    field_length = str(row.get('FieldLength', row.iloc[2] if len(row) > 2 else "")).strip()
                    description = str(row.get('Field Description', row.iloc[3] if len(row) > 3 else "")).strip()
                    other_notes = str(row.get('OtherNotes', row.iloc[4] if len(row) > 4 else "")).strip()
                    
                    if not field_name or len(field_name) < 2 or field_name.lower() in ['fieldname', 'nan']:
                        continue
                    
                    all_rows.append({
                        'table_name': current_table_name,
                        'table_number': table_number,
                        'page_number': page_num,
                        'column_name': field_name,
                        'data_type': field_type,
                        'field_length': field_length,
                        'description': description,
                        'other_notes': other_notes
                    })
                
                print(f"  Extracted {len(df)} fields")
    
    doc.close()
    
    # Create DataFrame
    results_df = pd.DataFrame(all_rows)
    
    # Save outputs
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_path = f"output/first_10_tables_{timestamp}.csv"
    excel_path = f"output/first_10_tables_{timestamp}.xlsx"
    
    results_df.to_csv(csv_path, index=False)
    results_df.to_excel(excel_path, index=False, engine='openpyxl')
    
    print(f"\n{'='*80}")
    print("EXTRACTION COMPLETE")
    print(f"{'='*80}")
    print(f"Tables extracted: {results_df['table_name'].nunique()}")
    print(f"Total columns: {len(results_df)}")
    print(f"CSV: {csv_path}")
    print(f"Excel: {excel_path}")
    print(f"{'='*80}\n")
    
    return results_df


if __name__ == "__main__":
    # Extract first 10 tables
    df = extract_first_n_tables('input/HAP_Master_ICD_Index.pdf', num_tables=10)
    
    # Show summary
    print("Tables extracted:")
    for i, (table_name, count) in enumerate(df['table_name'].value_counts().items(), 1):
        print(f"  {i}. {table_name}: {count} fields")
    
    # Validate bcarrier tables if present
    if 'bcarrier_claims' in df['table_name'].values:
        print(f"\n{'='*80}")
        print("Validating bcarrier_claims")
        print(f"{'='*80}")
        
        bcarrier = df[df['table_name'] == 'bcarrier_claims']
        
        targets = [
            'PRNCPAL_DGNS_VRSN_CD',
            'ICD_DGNS_CD1', 'ICD_DGNS_VRSN_CD1',
            'ICD_DGNS_CD2', 'ICD_DGNS_VRSN_CD2',
            'ICD_DGNS_CD3', 'ICD_DGNS_CD4', 'ICD_DGNS_CD5',
            'ICD_DGNS_CD6', 'ICD_DGNS_CD7', 'ICD_DGNS_CD8'
        ]
        
        found = sum(1 for t in targets if t in bcarrier['column_name'].values)
        print(f"Screenshot fields: {found}/{len(targets)} ({found/len(targets)*100:.0f}%)")
    
    if 'bcarrier_demo_codes' in df['table_name'].values:
        print(f"\n{'='*80}")
        print("Validating bcarrier_demo_codes")
        print(f"{'='*80}")
        
        demo = df[df['table_name'] == 'bcarrier_demo_codes']
        
        targets = ['BENE_ID', 'CLM_ID', 'CLM_TYPE', 'DEMO_ID_SQNC_NUM', 
                   'DEMO_ID_NUM', 'DEMO_INFO_TXT', 'HHDC_FILE', 'HHDC_REQ', 'HHDC_REQ_YEAR']
        
        found = sum(1 for t in targets if t in demo['column_name'].values)
        print(f"Screenshot fields: {found}/{len(targets)} ({found/len(targets)*100:.0f}%)")
