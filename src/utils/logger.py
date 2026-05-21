import logging
import os
from datetime import datetime
from pathlib import Path


class MetadataLogger:
    def __init__(self, log_dir: str, pdf_name: str):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        log_file = self.log_dir / f"{pdf_name}_{timestamp}.log"
        
        self.logger = logging.getLogger(f'metadata_extractor_{pdf_name}')
        self.logger.setLevel(logging.DEBUG)
        
        if self.logger.handlers:
            self.logger.handlers.clear()
        
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
        
        self.stats = {
            'total_pages': 0,
            'tables_found': 0,
            'tables_extracted': 0,
            'total_columns': 0,
            'errors': 0,
            'warnings': 0
        }
    
    def info(self, message: str):
        self.logger.info(message)
    
    def debug(self, message: str):
        self.logger.debug(message)
    
    def warning(self, message: str):
        self.logger.warning(message)
        self.stats['warnings'] += 1
    
    def error(self, message: str):
        self.logger.error(message)
        self.stats['errors'] += 1
    
    def table_found(self, table_num: str, table_name: str, page: int):
        self.stats['tables_found'] += 1
        self.info(f"Table {table_num} found on page {page}: {table_name}")
    
    def table_extracted(self, table_num: str, column_count: int):
        self.stats['tables_extracted'] += 1
        self.stats['total_columns'] += column_count
        self.info(f"Table {table_num} extracted: {column_count} columns")
    
    def log_summary(self):
        self.info("=" * 80)
        self.info("EXTRACTION SUMMARY")
        self.info("=" * 80)
        self.info(f"Total Pages Processed: {self.stats['total_pages']}")
        self.info(f"Tables Found: {self.stats['tables_found']}")
        self.info(f"Tables Extracted: {self.stats['tables_extracted']}")
        self.info(f"Total Columns: {self.stats['total_columns']}")
        self.info(f"Warnings: {self.stats['warnings']}")
        self.info(f"Errors: {self.stats['errors']}")
        self.info("=" * 80)
        
        return self.stats
