from enum import Enum
from typing import List, Optional, Dict, Any
from dataclasses import dataclass, field
from datetime import datetime


class State(Enum):
    SCANNING = "scanning"
    TABLE_HEADER_FOUND = "table_header_found"
    READING_COLUMNS = "reading_columns"
    READING_ROWS = "reading_rows"
    TABLE_CONTINUED = "table_continued"
    TABLE_COMPLETE = "table_complete"


@dataclass
class TableBuffer:
    table_number: str
    table_name: str
    page_start: int
    page_end: int
    columns: List[str] = field(default_factory=list)
    rows: List[str] = field(default_factory=list)
    raw_lines: List[str] = field(default_factory=list)
    is_continuation: bool = False
    
    def add_line(self, line: str):
        self.raw_lines.append(line)
    
    def update_page_end(self, page: int):
        self.page_end = page


class TableStateMachine:
    def __init__(self, pattern_matcher, logger):
        self.pattern_matcher = pattern_matcher
        self.logger = logger
        self.state = State.SCANNING
        self.current_table: Optional[TableBuffer] = None
        self.completed_tables: List[TableBuffer] = []
        self.current_page = 0
        self.blank_line_count = 0
        self.max_blank_lines = 3
        self.lines_since_table_start = 0
    
    def process_line(self, line: str, page_num: int, line_num: int):
        self.current_page = page_num
        line_stripped = line.strip()
        
        if self.state == State.SCANNING:
            self._handle_scanning(line, line_stripped, page_num, line_num)
        
        elif self.state == State.TABLE_HEADER_FOUND:
            self._handle_table_header_found(line, line_stripped, page_num)
        
        elif self.state == State.READING_COLUMNS:
            self._handle_reading_columns(line, line_stripped, page_num)
        
        elif self.state == State.READING_ROWS:
            self._handle_reading_rows(line, line_stripped, page_num, line_num)
    
    def _handle_scanning(self, line: str, line_stripped: str, page_num: int, line_num: int):
        table_match = self.pattern_matcher.match_table_start(line_stripped, line_num)
        
        if table_match:
            if self.current_table and not table_match.is_continuation:
                self._finalize_current_table()
            
            if table_match.is_continuation and self.current_table:
                self.logger.debug(f"Table {table_match.table_number} continuation on page {page_num}")
                self.current_table.update_page_end(page_num)
                self.state = State.READING_ROWS
            else:
                self.logger.table_found(table_match.table_number, table_match.table_name, page_num)
                self.current_table = TableBuffer(
                    table_number=table_match.table_number,
                    table_name=table_match.table_name,
                    page_start=page_num,
                    page_end=page_num,
                    is_continuation=table_match.is_continuation
                )
                self.state = State.TABLE_HEADER_FOUND
                self.lines_since_table_start = 0
                self.blank_line_count = 0
    
    def _handle_table_header_found(self, line: str, line_stripped: str, page_num: int):
        if not line_stripped:
            self.blank_line_count += 1
            if self.blank_line_count > 2:
                self.state = State.READING_ROWS
            return
        
        self.blank_line_count = 0
        self.current_table.add_line(line)
        self.lines_since_table_start += 1
        
        if self.lines_since_table_start >= 1:
            self.state = State.READING_COLUMNS
    
    def _handle_reading_columns(self, line: str, line_stripped: str, page_num: int):
        if not line_stripped:
            self.blank_line_count += 1
            if self.blank_line_count > 1:
                self.state = State.READING_ROWS
            return
        
        self.blank_line_count = 0
        self.current_table.add_line(line)
        self.lines_since_table_start += 1
        
        if self.lines_since_table_start >= 3:
            self.state = State.READING_ROWS
    
    def _handle_reading_rows(self, line: str, line_stripped: str, page_num: int, line_num: int):
        if self.pattern_matcher.is_continuation_marker(line_stripped):
            self.logger.debug(f"Continuation marker found on page {page_num}")
            self.current_table.update_page_end(page_num)
            self.state = State.SCANNING
            return
        
        new_table = self.pattern_matcher.match_table_start(line_stripped, line_num)
        if new_table and not new_table.is_continuation:
            self._finalize_current_table()
            self.state = State.SCANNING
            self.process_line(line, page_num, line_num)
            return
        
        if self.pattern_matcher.is_section_header(line_stripped):
            if self.blank_line_count >= 2:
                self._finalize_current_table()
                self.state = State.SCANNING
                return
        
        if not line_stripped:
            self.blank_line_count += 1
            if self.blank_line_count > self.max_blank_lines:
                self._finalize_current_table()
                self.state = State.SCANNING
                return
        else:
            self.blank_line_count = 0
            self.current_table.add_line(line)
            self.current_table.update_page_end(page_num)
    
    def _finalize_current_table(self):
        if self.current_table and len(self.current_table.raw_lines) > 0:
            self.logger.debug(f"Finalizing table {self.current_table.table_number}")
            self.completed_tables.append(self.current_table)
            self.current_table = None
            self.blank_line_count = 0
            self.lines_since_table_start = 0
    
    def finalize_remaining(self):
        if self.current_table:
            self._finalize_current_table()
    
    def get_completed_tables(self) -> List[TableBuffer]:
        return self.completed_tables
    
    def has_buffered_data(self) -> bool:
        return self.current_table is not None
    
    def get_state_info(self) -> Dict[str, Any]:
        return {
            'state': self.state.value,
            'current_page': self.current_page,
            'has_current_table': self.current_table is not None,
            'completed_tables_count': len(self.completed_tables)
        }
