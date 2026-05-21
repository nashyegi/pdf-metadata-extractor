import yaml
from pathlib import Path
from datetime import datetime
from tqdm import tqdm

from src.core.pdf_reader import PDFReader
from src.core.pattern_matcher import PatternMatcher
from src.core.state_machine import TableStateMachine
from src.core.metadata_parser import MetadataParser
from src.output.csv_writer import CSVWriter
from src.utils.logger import MetadataLogger
from src.utils.checkpoint import CheckpointManager


class MetadataExtractor:
    def __init__(self, pdf_path: str, output_dir: str, config_path: str):
        self.pdf_path = Path(pdf_path)
        self.output_dir = Path(output_dir)
        self.config_path = Path(config_path)
        
        if not self.pdf_path.exists():
            raise FileNotFoundError(f"PDF not found: {pdf_path}")
        
        self.pdf_name = self.pdf_path.stem
        
        with open(self.config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        self.logger = MetadataLogger('logs', self.pdf_name)
        self.checkpoint_manager = CheckpointManager('checkpoints', self.pdf_name)
        self.pattern_matcher = PatternMatcher(self.config)
        self.metadata_parser = MetadataParser(self.logger)
        
        timestamp = datetime.now().strftime(
            self.config.get('output', {}).get('timestamp_format', '%Y%m%d_%H%M%S')
        )
        self.output_csv = self.output_dir / f"{self.pdf_name}_metadata_{timestamp}.csv"
        self.output_excel = self.output_dir / f"{self.pdf_name}_metadata_{timestamp}.xlsx"
        
        self.csv_writer = CSVWriter(str(self.output_csv), self.config)
    
    def process(self, resume: bool = False):
        self.logger.info(f"Starting extraction from: {self.pdf_path}")
        self.logger.info(f"Output will be saved to: {self.output_csv}")
        
        start_page = 0
        if resume and self.checkpoint_manager.has_checkpoint():
            checkpoint = self.checkpoint_manager.load_checkpoint()
            if checkpoint:
                start_page = checkpoint['page_num'] + 1
                self.logger.info(f"Resuming from page {start_page}")
        
        with PDFReader(str(self.pdf_path)) as pdf_reader:
            total_pages = pdf_reader.get_page_count()
            self.logger.stats['total_pages'] = total_pages
            self.logger.info(f"Total pages: {total_pages}")
            
            state_machine = TableStateMachine(self.pattern_matcher, self.logger)
            
            checkpoint_interval = self.config.get('processing', {}).get('checkpoint_interval', 50)
            
            with tqdm(total=total_pages - start_page, desc="Processing pages", unit="page") as pbar:
                for page_num, page_text in pdf_reader.iter_pages(start_page):
                    lines = page_text.split('\n')
                    
                    for line_num, line in enumerate(lines):
                        state_machine.process_line(line, page_num, line_num)
                    
                    if (page_num + 1) % checkpoint_interval == 0:
                        completed_tables = state_machine.get_completed_tables()
                        self.checkpoint_manager.save_checkpoint(
                            page_num,
                            state_machine.get_state_info(),
                            completed_tables
                        )
                        self.logger.debug(f"Checkpoint saved at page {page_num}")
                    
                    pbar.update(1)
            
            state_machine.finalize_remaining()
            
            completed_tables = state_machine.get_completed_tables()
            self.logger.info(f"Found {len(completed_tables)} tables")
            
            self._extract_and_write_tables(completed_tables)
            
            self.checkpoint_manager.clear_checkpoint()
            
            stats = self.logger.log_summary()
            
            return {
                'output_csv': str(self.output_csv),
                'output_excel': str(self.output_excel) if self.config.get('output', {}).get('generate_excel', True) else None,
                'stats': stats
            }
    
    def _extract_and_write_tables(self, completed_tables):
        self.logger.info("Extracting metadata from tables...")
        
        for table_buffer in tqdm(completed_tables, desc="Extracting tables", unit="table"):
            try:
                column_metadata = self.metadata_parser.parse_table(table_buffer)
                
                if column_metadata:
                    self.csv_writer.add_table(table_buffer, column_metadata)
                    self.logger.table_extracted(table_buffer.table_number, len(column_metadata))
                else:
                    self.logger.warning(
                        f"No columns extracted from table {table_buffer.table_number}: {table_buffer.table_name}"
                    )
            except Exception as e:
                self.logger.error(f"Error extracting table {table_buffer.table_number}: {e}")
        
        if self.csv_writer.get_row_count() > 0:
            self.logger.info(f"Writing CSV to {self.output_csv}")
            self.csv_writer.write_csv()
            
            if self.config.get('output', {}).get('generate_excel', True):
                self.logger.info(f"Writing Excel to {self.output_excel}")
                self.csv_writer.write_excel(str(self.output_excel))
            
            self.logger.info(f"Total rows written: {self.csv_writer.get_row_count()}")
            self.logger.info(f"Total tables: {self.csv_writer.get_table_count()}")
        else:
            self.logger.warning("No data extracted - no output files created")
