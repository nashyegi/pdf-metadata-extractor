"""
Extract tables using PyMuPDF's built-in table detection.
This properly handles visual table structure instead of line-by-line text extraction.
"""

import fitz
import pandas as pd
import re
from pathlib import Path


def clean_field_name(text):
    """Clean up field names by removing newlines and extra spaces"""
    if not text or pd.isna(text):
        return ""
    
    # Remove newlines and extra spaces
    cleaned = str(text).replace('\n', '').replace('\r', '').strip()
    
    # Remove extra spaces
    cleaned = re.sub(r'\s+', '', cleaned)
    
    return cleaned


def clean_data_type(text):
    """Clean up data type field"""
    if not text or pd.isna(text):
        return ""
    
    cleaned = str(text).replace('\n', ' ').strip()
    
    # Normalize common data types
    cleaned_lower = cleaned.lower()
    if 'char' in cleaned_lower:
        return 'character'
    elif 'int' in cleaned_lower or 'floating' in cleaned_lower:
        if 'float' in cleaned_lower or 'floating' in cleaned_lower:
            return 'floating point'
        return 'integer'
    
    return cleaned


def clean_field_length(text):
    """Clean up field length"""
    if not text or pd.isna(text):
        return ""
    
    cleaned = str(text).replace('\n', '').strip()
    
    # Extract just the number
    match = re.search(r'\d+', cleaned)
    if match:
        return match.group()
    
    return cleaned


def clean_description(text):
    """Clean up description field"""
    if not text or pd.isna(text):
        return ""
    
    # Keep newlines as spaces for descriptions
    cleaned = str(text).replace('\n', ' ').strip()
    
    # Remove extra spaces
    cleaned = re.sub(r'\s+', ' ', cleaned)
    
    return cleaned


def extract_tables_from_pdf(pdf_path):
    """Extract all tables from PDF using PyMuPDF's table detection"""
    
    doc = fitz.open(pdf_path)
    all_tables = []
    
    print(f"Processing {len(doc)} pages...")
    
    for page_num in range(len(doc)):
        page = doc[page_num]
        
        # Find tables on this page
        tabs = page.find_tables(
            vertical_strategy="lines_strict",
            horizontal_strategy="lines_strict"
        )
        
        if tabs.tables:
            print(f"Page {page_num}: Found {len(tabs.tables)} table(s)")
            
            for tab_idx, tab in enumerate(tabs.tables):
                # Convert to pandas DataFrame
                df = tab.to_pandas()
                
                # Skip if empty
                if df.empty or len(df) == 0:
                    continue
                
                # Clean up column names
                df.columns = [clean_field_name(col) for col in df.columns]
                
                # Identify table name from page text
                page_text = page.get_text()
                table_name = f"table_page_{page_num}_{tab_idx}"
                
                # Try to find table name in text
                table_match = re.search(r'Table\s+\d+:\s+([a-z_]+)', page_text, re.IGNORECASE)
                if table_match:
                    table_name = table_match.group(1)
                
                # Process each row
                for idx, row in df.iterrows():
                    # Skip header rows
                    if idx == 0:
                        # Check if this is a header row
                        first_cell = str(row.iloc[0]) if len(row) > 0 else ""
                        if 'fieldname' in first_cell.lower():
                            continue
                    
                    # Extract field information
                    field_name = clean_field_name(row.iloc[0]) if len(row) > 0 else ""
                    data_type = clean_data_type(row.iloc[1]) if len(row) > 1 else ""
                    field_length = clean_field_length(row.iloc[2]) if len(row) > 2 else ""
                    description = clean_description(row.iloc[3]) if len(row) > 3 else ""
                    other_notes = clean_description(row.iloc[4]) if len(row) > 4 else ""
                    
                    # Skip if no field name
                    if not field_name or len(field_name) < 2:
                        continue
                    
                    # Skip if field name looks like a header
                    if field_name.lower() in ['fieldname', 'fieldtype', 'fieldlength']:
                        continue
                    
                    all_tables.append({
                        'table_name': table_name,
                        'table_number': page_num,
                        'column_name': field_name,
                        'data_type': data_type,
                        'field_length': field_length,
                        'description': description,
                        'other_notes': other_notes
                    })
    
    doc.close()
    
    return pd.DataFrame(all_tables)


if __name__ == "__main__":
    # Extract tables
    print("Extracting tables using PyMuPDF table detection...")
    df = extract_tables_from_pdf('input/HAP_Master_ICD_Index.pdf')
    
    print(f"\n=== Extraction Complete ===")
    print(f"Total rows extracted: {len(df)}")
    print(f"Unique tables: {df['table_name'].nunique()}")
    
    # Save to CSV
    output_file = 'output/HAP_Master_ICD_Index_pymupdf_extraction.csv'
    df.to_csv(output_file, index=False)
    print(f"\nSaved to: {output_file}")
    
    # Validate against screenshot fields
    print("\n=== Validation: Checking for screenshot fields ===")
    
    # Check bcarrier_claims table
    bcarrier = df[df['table_name'].str.contains('bcarrier_claims', case=False, na=False)]
    print(f"\nbcarrier_claims: {len(bcarrier)} columns")
    
    target_fields = [
        'PRNCPAL_DGNS_VRSN_CD',
        'ICD_DGNS_CD1',
        'ICD_DGNS_VRSN_CD1',
        'ICD_DGNS_CD2',
        'ICD_DGNS_VRSN_CD2',
        'ICD_DGNS_CD3',
        'ICD_DGNS_VRSN_CD3',
        'ICD_DGNS_CD4',
        'ICD_DGNS_CD5',
        'ICD_DGNS_CD6',
        'ICD_DGNS_CD7',
        'ICD_DGNS_CD8'
    ]
    
    for field in target_fields:
        if field in bcarrier['column_name'].values:
            print(f"  ✅ {field}")
        else:
            print(f"  ❌ {field}")
    
    # Show sample of extracted fields
    print(f"\nSample of extracted bcarrier_claims fields:")
    print(bcarrier[['column_name', 'data_type', 'field_length']].head(30).to_string(index=False))
