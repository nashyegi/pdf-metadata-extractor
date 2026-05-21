"""
Validation system to compare extracted metadata against PDF source.
"""
import fitz
import pandas as pd
from typing import List, Dict, Tuple
import re


class ExtractionValidator:
    def __init__(self, pdf_path: str, csv_path: str, logger):
        self.pdf_path = pdf_path
        self.csv_path = csv_path
        self.logger = logger
        self.doc = fitz.open(pdf_path)
        self.df = pd.read_csv(csv_path)
    
    def validate_random_tables(self, num_tables: int = 10) -> Dict:
        """
        Validate a random sample of tables by comparing extracted data
        against the actual PDF content.
        """
        # Get random sample of tables that were actually extracted
        unique_tables = self.df['table_number'].dropna().unique()
        sample_size = min(num_tables, len(unique_tables))
        if sample_size == 0:
            return {'total_tables_checked': 0, 'passed': 0, 'failed': 0, 'issues': []}
        sample_tables = pd.Series(unique_tables).sample(sample_size)
        
        validation_results = {
            'total_tables_checked': len(sample_tables),
            'passed': 0,
            'failed': 0,
            'issues': []
        }
        
        for table_num in sample_tables:
            result = self.validate_table(str(table_num))
            if result['valid']:
                validation_results['passed'] += 1
            else:
                validation_results['failed'] += 1
                validation_results['issues'].append(result)
        
        return validation_results
    
    def validate_table(self, table_number: str) -> Dict:
        """
        Validate a specific table by comparing extracted columns
        against the PDF source.
        """
        # Get extracted data for this table
        table_data = self.df[self.df['table_number'] == table_number]
        
        if len(table_data) == 0:
            return {
                'table_number': table_number,
                'valid': False,
                'error': 'Table not found in extracted data'
            }
        
        table_name = table_data.iloc[0]['table_name']
        page_start = int(table_data.iloc[0]['page_start'])
        
        # Get PDF content for this table
        pdf_content = self._get_table_from_pdf(table_number, table_name, page_start)
        
        if not pdf_content:
            return {
                'table_number': table_number,
                'table_name': table_name,
                'valid': False,
                'error': 'Could not find table in PDF'
            }
        
        # Compare extracted vs PDF
        issues = self._compare_data(table_data, pdf_content)
        
        return {
            'table_number': table_number,
            'table_name': table_name,
            'page': page_start,
            'extracted_columns': len(table_data),
            'pdf_columns': len(pdf_content['columns']),
            'valid': len(issues) == 0,
            'issues': issues
        }
    
    def _get_table_from_pdf(self, table_number: str, table_name: str, page_start: int) -> Dict:
        """
        Extract table content from PDF for validation.
        """
        # Search for the table in PDF
        for page_num in range(max(0, page_start - 2), min(len(self.doc), page_start + 10)):
            page = self.doc[page_num]
            text = page.get_text('text')
            lines = text.split('\n')
            
            # Look for table marker
            for i, line in enumerate(lines):
                if f'Table {table_number}:' in line or table_name in line:
                    # Extract fields from this table
                    columns = self._extract_fields_from_pdf(lines[i:], max_lines=200)
                    if columns:
                        return {
                            'page': page_num,
                            'columns': columns
                        }
        
        return None
    
    def _extract_fields_from_pdf(self, lines: List[str], max_lines: int = 200) -> List[Dict]:
        """
        Extract field definitions from PDF lines for validation.
        """
        columns = []
        i = 0
        
        while i < min(len(lines), max_lines):
            line = lines[i].strip()
            
            # Skip empty lines and table markers
            if not line or line.startswith('Table ') or line.startswith('Continued on'):
                i += 1
                continue
            
            # Check if this looks like a field name
            if self._looks_like_field_name(line):
                # Try to extract the field definition
                field = self._extract_field_definition(lines, i)
                if field:
                    columns.append(field)
                    i = field['next_index']
                else:
                    i += 1
            else:
                i += 1
        
        return columns
    
    def _looks_like_field_name(self, line: str) -> bool:
        """
        Check if a line looks like a field name.
        """
        # Skip obvious non-field-names
        if len(line) > 100 or not line:
            return False
        
        # Skip common descriptive text
        skip_words = ['the ', 'this ', 'a ', 'an ', 'table ', 'continued', 'field ', 'description']
        if any(line.lower().startswith(w) for w in skip_words):
            return False
        
        # Field names are typically uppercase or mixed case with underscores
        if re.match(r'^[A-Z][A-Za-z0-9_]*$', line):
            return True
        
        return False
    
    def _extract_field_definition(self, lines: List[str], start_idx: int) -> Dict:
        """
        Extract a field definition starting from start_idx.
        """
        field_name = lines[start_idx].strip()
        i = start_idx + 1
        
        # Look for data type in next few lines
        data_type = None
        field_length = None
        
        for j in range(i, min(i + 5, len(lines))):
            line = lines[j].strip()
            if not line:
                continue
            
            # Check if it's a data type
            if self._is_data_type(line):
                data_type = line
                i = j + 1
                break
        
        if not data_type:
            return None
        
        # Look for field length
        if i < len(lines):
            potential_length = lines[i].strip()
            if potential_length.replace('.', '').isdigit():
                field_length = potential_length
                i += 1
        
        return {
            'field_name': field_name,
            'data_type': data_type,
            'field_length': field_length,
            'next_index': i
        }
    
    def _is_data_type(self, text: str) -> bool:
        """
        Check if text is a data type.
        """
        text_lower = text.lower()
        types = ['character', 'integer', 'float', 'double', 'decimal', 'date', 
                'datetime', 'timestamp', 'varchar', 'text', 'bigint']
        return any(t in text_lower for t in types)
    
    def _compare_data(self, extracted_df: pd.DataFrame, pdf_content: Dict) -> List[str]:
        """
        Compare extracted data with PDF content and return list of issues.
        """
        issues = []
        
        extracted_cols = extracted_df['column_name'].tolist()
        pdf_cols = [c['field_name'] for c in pdf_content['columns']]
        
        # Check for missing columns
        missing_in_extracted = set(pdf_cols) - set(extracted_cols)
        if missing_in_extracted:
            issues.append(f"Missing columns in extraction: {', '.join(list(missing_in_extracted)[:5])}")
        
        # Check for extra columns (false positives)
        extra_in_extracted = set(extracted_cols) - set(pdf_cols)
        if extra_in_extracted:
            issues.append(f"Extra columns in extraction: {', '.join(list(extra_in_extracted)[:5])}")
        
        # Check for suspicious single-letter column names
        single_letter = [c for c in extracted_cols if len(c) == 1 and c.isalpha()]
        if single_letter:
            issues.append(f"Suspicious single-letter columns: {', '.join(single_letter)}")
        
        # Check for data type mismatches
        for _, row in extracted_df.iterrows():
            col_name = row['column_name']
            extracted_type = row['data_type']
            
            # Find matching column in PDF
            pdf_col = next((c for c in pdf_content['columns'] if c['field_name'] == col_name), None)
            if pdf_col and pdf_col['data_type']:
                if extracted_type and pdf_col['data_type'].lower() not in str(extracted_type).lower():
                    issues.append(f"Type mismatch for {col_name}: extracted={extracted_type}, pdf={pdf_col['data_type']}")
        
        return issues
    
    def generate_validation_report(self, output_path: str = None):
        """
        Generate a comprehensive validation report.
        """
        self.logger.info("Starting validation...")
        
        # Validate random sample
        results = self.validate_random_tables(num_tables=20)
        
        report = []
        report.append("=" * 80)
        report.append("EXTRACTION VALIDATION REPORT")
        report.append("=" * 80)
        report.append(f"\nTables Checked: {results['total_tables_checked']}")
        report.append(f"Passed: {results['passed']}")
        report.append(f"Failed: {results['failed']}")
        report.append(f"Success Rate: {results['passed'] / results['total_tables_checked'] * 100:.1f}%")
        
        if results['issues']:
            report.append("\n" + "=" * 80)
            report.append("ISSUES FOUND:")
            report.append("=" * 80)
            
            for issue in results['issues']:
                table_name = issue.get('table_name', 'Unknown')
                report.append(f"\nTable {issue['table_number']}: {table_name}")
                report.append(f"  Page: {issue.get('page', 'N/A')}")
                report.append(f"  Extracted columns: {issue.get('extracted_columns', 0)}")
                report.append(f"  PDF columns: {issue.get('pdf_columns', 0)}")
                
                if 'error' in issue:
                    report.append(f"  Error: {issue['error']}")
                elif issue.get('issues'):
                    report.append("  Issues:")
                    for i in issue['issues']:
                        report.append(f"    - {i}")
        
        report_text = "\n".join(report)
        
        # Print to console
        print(report_text)
        
        # Save to file if requested
        if output_path:
            with open(output_path, 'w') as f:
                f.write(report_text)
            self.logger.info(f"Validation report saved to {output_path}")
        
        return results
