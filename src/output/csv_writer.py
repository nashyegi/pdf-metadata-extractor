import csv
import pandas as pd
from pathlib import Path
from datetime import datetime
from typing import List


class CSVWriter:
    def __init__(self, output_path: str, config: dict):
        self.output_path = Path(output_path)
        self.config = config
        self.csv_columns = config.get('output', {}).get('csv_columns', [
            'table_number', 'table_name', 'column_name', 'data_type',
            'field_length', 'description', 'other_notes', 'page_start',
            'page_end', 'extraction_timestamp'
        ])
        self.rows = []
        self.extraction_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    def add_table(self, table_buffer, column_metadata_list):
        for col_meta in column_metadata_list:
            row = {
                'table_number': table_buffer.table_number,
                'table_name': table_buffer.table_name,
                'column_name': col_meta.column_name,
                'data_type': col_meta.data_type,
                'field_length': col_meta.field_length,
                'description': col_meta.description.strip(),
                'other_notes': col_meta.other_notes,
                'page_start': table_buffer.page_start + 1,
                'page_end': table_buffer.page_end + 1,
                'extraction_timestamp': self.extraction_timestamp
            }
            self.rows.append(row)
    
    def write_csv(self):
        if not self.rows:
            raise ValueError("No data to write")
        
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(self.output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=self.csv_columns)
            writer.writeheader()
            writer.writerows(self.rows)
    
    def write_excel(self, excel_path: str):
        if not self.rows:
            raise ValueError("No data to write")
        
        df = pd.DataFrame(self.rows)
        
        excel_path = Path(excel_path)
        excel_path.parent.mkdir(parents=True, exist_ok=True)
        
        with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Table Metadata', index=False)
            
            worksheet = writer.sheets['Table Metadata']
            for idx, col in enumerate(df.columns):
                max_length = max(
                    df[col].astype(str).apply(len).max(),
                    len(col)
                ) + 2
                worksheet.column_dimensions[chr(65 + idx)].width = min(max_length, 50)
    
    def get_row_count(self) -> int:
        return len(self.rows)
    
    def get_table_count(self) -> int:
        unique_tables = set((row['table_number'], row['table_name']) for row in self.rows)
        return len(unique_tables)
