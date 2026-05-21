import re
from typing import Optional, Tuple, List, Dict
from dataclasses import dataclass


@dataclass
class TableMatch:
    table_number: str
    table_name: str
    line_number: int
    is_continuation: bool = False


class PatternMatcher:
    def __init__(self, config: Dict):
        self.config = config
        self.table_patterns = self._compile_patterns(
            config.get('table_patterns', {}).get('table_start', [])
        )
        self.continuation_patterns = self._compile_patterns(
            config.get('table_patterns', {}).get('continuation', [])
        )
        self.section_patterns = self._compile_patterns(
            config.get('table_patterns', {}).get('section_headers', [])
        )
    
    def _compile_patterns(self, patterns: List) -> List[re.Pattern]:
        compiled = []
        for pattern in patterns:
            if isinstance(pattern, dict):
                compiled.append(re.compile(pattern['pattern'], re.IGNORECASE))
            else:
                compiled.append(re.compile(pattern, re.IGNORECASE))
        return compiled
    
    def match_table_start(self, line: str, line_num: int) -> Optional[TableMatch]:
        line = line.strip()
        
        for pattern in self.table_patterns:
            match = pattern.search(line)
            if match:
                table_num = match.group(1)
                table_name = match.group(2).strip()
                
                is_continuation = '(Continued)' in line or '(continued)' in line.lower()
                
                return TableMatch(
                    table_number=table_num,
                    table_name=table_name,
                    line_number=line_num,
                    is_continuation=is_continuation
                )
        
        return None
    
    def is_continuation_marker(self, line: str) -> bool:
        line = line.strip()
        for pattern in self.continuation_patterns:
            if pattern.search(line):
                return True
        return False
    
    def is_section_header(self, line: str) -> bool:
        line = line.strip()
        for pattern in self.section_patterns:
            if pattern.search(line):
                return True
        return False
    
    def detect_column_headers(self, lines: List[str]) -> Optional[Tuple[List[str], int]]:
        column_header_keywords = self.config.get('table_patterns', {}).get('column_headers', {})
        
        for idx, line in enumerate(lines[:10]):
            line_lower = line.lower()
            
            for header_type, keywords in column_header_keywords.items():
                matches = sum(1 for kw in keywords if kw.lower() in line_lower)
                if matches >= 2:
                    columns = self._parse_column_names(line, keywords)
                    return columns, idx
        
        return None
    
    def _parse_column_names(self, line: str, known_keywords: List[str]) -> List[str]:
        columns = []
        
        parts = re.split(r'\s{2,}|\t', line)
        parts = [p.strip() for p in parts if p.strip()]
        
        if parts:
            return parts
        
        for keyword in known_keywords:
            if keyword in line:
                columns.append(keyword)
        
        return columns if columns else ['Column1', 'Column2', 'Column3']
