"""
Main extraction script using visual box-based approach.
Treats PDF tables like an optical scanner - detects borders and extracts from cell boxes.
"""

import sys
sys.path.insert(0, '/Users/nareshyegireddi/extract_metadata')

from src.core.visual_box_extractor import VisualBoxExtractor
from src.utils.logger import MetadataLogger
import fitz
import pandas as pd
from pathlib import Path
import re
from datetime import datetime


def find_table_name(page_text: str) -> str:
    """Extract table name from page text"""
    # Look for "Table X: table_name" pattern
    match = re.search(r'Table\s+\d+:\s+([a-z_]+)', page_text, re.IGNORECASE)
    if match:
        return match.group(1).strip()
    
    # Look for section headers like "0.3.4.2 table_name"
    match = re.search(r'\d+\.\d+\.\d+\.\d+\s+([a-z_]+)', page_text, re.IGNORECASE)
    if match:
        return match.group(1).strip()
    
    return ""


def is_continuation_page(page_text: str) -> bool:
    """Check if page continues a table from previous page"""
    return "Continued" in page_text or "(Continued)" in page_text


def extract_all_tables(pdf_path: str, output_dir: str = "output"):
    """
    Extract all tables from PDF using visual box detection.
    
    Args:
        pdf_path: Path to input PDF
        output_dir: Directory for output files
    """
    # Setup
    logger = MetadataLogger("logs", Path(pdf_path).stem)
    extractor = VisualBoxExtractor(logger.logger)
    
    doc = fitz.open(pdf_path)
    
    all_rows = []
    current_table_name = ""
    table_number = 0
    
    print(f"Processing {len(doc)} pages...")
    
    for page_num in range(len(doc)):
        page = doc[page_num]
        page_text = page.get_text()
        
        # Check if this page has a table
        if "FieldName" not in page_text and "Table" not in page_text:
            continue
        
        # Extract ALL tables from this page (some pages have multiple tables)
        tabs = page.find_tables(
            vertical_strategy="lines",
            horizontal_strategy="lines"
        )
        
        # Process each table on the page
        for tab_idx, tab in enumerate(tabs.tables):
            df = tab.to_pandas()
            df = extractor._clean_table_dataframe(df)
            
            if df is None or df.empty:
                continue
            
            # Try to detect table name from page text
            # Look for "Table X: tablename" pattern
            table_name = find_table_name(page_text)
            
            # For multi-table pages, check if there are multiple table names
            if tab_idx > 0:
                # Look for additional table names in the text
                import re
                all_table_matches = re.findall(r'Table\s+\d+:\s+([a-z_]+)', page_text, re.IGNORECASE)
                if len(all_table_matches) > tab_idx:
                    table_name = all_table_matches[tab_idx]
                # Also check for section headers
                section_matches = re.findall(r'\d+\.\d+\.\d+\.\d+\s+([a-z_]+)', page_text, re.IGNORECASE)
                if len(section_matches) > tab_idx:
                    table_name = section_matches[tab_idx]
            
            # Update current table name if we found a new one
            if table_name and table_name != current_table_name:
                current_table_name = table_name
                table_number += 1
                print(f"\nPage {page_num}: Found table '{current_table_name}'")
            
            table_name_for_this_table = current_table_name
            
            # Check if this looks like a metadata table (has FieldName column)
            if 'FieldName' in df.columns or 'FieldName' in str(df.iloc[0].values):
                # Identify header row
                header_row_idx = -1
                for idx, row in df.iterrows():
                    if 'FieldName' in str(row.values):
                        header_row_idx = idx
                        break
                
                # If header found, use it
                if header_row_idx >= 0:
                    # Set column names from header row
                    df.columns = df.iloc[header_row_idx].values
                    # Remove header row and rows before it
                    df = df.iloc[header_row_idx + 1:].reset_index(drop=True)
                
                # Process each row
                for idx, row in df.iterrows():
                    # Extract field information
                    field_name = str(row.get('FieldName', row.iloc[0] if len(row) > 0 else "")).strip()
                    field_type = str(row.get('FieldType', row.iloc[1] if len(row) > 1 else "")).strip()
                    field_length = str(row.get('FieldLength', row.iloc[2] if len(row) > 2 else "")).strip()
                    description = str(row.get('Field Description', row.iloc[3] if len(row) > 3 else "")).strip()
                    other_notes = str(row.get('OtherNotes', row.iloc[4] if len(row) > 4 else "")).strip()
                    
                    # Skip if no valid field name
                    if not field_name or len(field_name) < 2:
                        continue
                    
                    # Skip header-like rows
                    if field_name.lower() in ['fieldname', 'nan']:
                        continue
                    
                    # Add to results
                    all_rows.append({
                        'table_name': table_name_for_this_table,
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
    
    # Generate output filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    base_name = Path(pdf_path).stem
    
    csv_path = Path(output_dir) / f"{base_name}_visual_extraction_{timestamp}.csv"
    excel_path = Path(output_dir) / f"{base_name}_visual_extraction_{timestamp}.xlsx"
    
    # Save outputs
    results_df.to_csv(csv_path, index=False)
    results_df.to_excel(excel_path, index=False, engine='openpyxl')
    
    # Print summary
    print(f"\n{'='*80}")
    print("EXTRACTION COMPLETE")
    print(f"{'='*80}")
    print(f"Total tables: {results_df['table_name'].nunique()}")
    print(f"Total columns: {len(results_df)}")
    print(f"CSV: {csv_path}")
    print(f"Excel: {excel_path}")
    print(f"{'='*80}")
    
    return results_df


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Extract table metadata using visual box detection')
    parser.add_argument('--input', default='input/HAP_Master_ICD_Index.pdf', help='Input PDF file')
    parser.add_argument('--output', default='output', help='Output directory')
    
    args = parser.parse_args()
    
    # Run extraction
    df = extract_all_tables(args.input, args.output)
    
    # Validate key tables
    print("\n=== Validation: bcarrier_claims ===")
    bcarrier = df[df['table_name'] == 'bcarrier_claims']
    print(f"Total fields: {len(bcarrier)}")
    
    target_fields = [
        'PRNCPAL_DGNS_VRSN_CD',
        'ICD_DGNS_CD1', 'ICD_DGNS_VRSN_CD1',
        'ICD_DGNS_CD2', 'ICD_DGNS_VRSN_CD2',
        'ICD_DGNS_CD3', 'ICD_DGNS_CD4', 'ICD_DGNS_CD5',
        'ICD_DGNS_CD6', 'ICD_DGNS_CD7', 'ICD_DGNS_CD8'
    ]
    
    found = 0
    for field in target_fields:
        if field in bcarrier['column_name'].values:
            print(f"  ✅ {field}")
            found += 1
        else:
            print(f"  ❌ {field}")
    
    print(f"\nAccuracy: {found}/{len(target_fields)} ({found/len(target_fields)*100:.0f}%)")
