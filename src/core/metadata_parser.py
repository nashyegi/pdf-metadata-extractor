import re
from typing import List, Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class ColumnMetadata:
    column_name: str
    data_type: str = ""
    field_length: str = ""
    description: str = ""
    other_notes: str = ""


class MetadataParser:
    def __init__(self, logger):
        self.logger = logger
    
    def parse_table(self, table_buffer) -> List[ColumnMetadata]:
        if not table_buffer.raw_lines:
            return []
        
        lines = table_buffer.raw_lines
        
        # Try intelligent parsing first - look for the standard 5-field pattern
        results = self._parse_intelligent(lines, table_buffer.table_number)
        if results:
            return results
        
        # Fallback to original column-based parsing
        columns, header_idx = self._detect_columns(lines)
        
        if not columns:
            self.logger.warning(f"No columns detected for table {table_buffer.table_number}")
            return []
        
        data_lines = lines[header_idx + 1:] if header_idx >= 0 else lines
        
        if self._is_detailed_format(columns):
            return self._parse_detailed_format(data_lines, columns)
        else:
            return self._parse_simple_format(data_lines, columns)
    
    def _detect_columns(self, lines: List[str]) -> tuple[List[str], int]:
        detailed_keywords = ['fieldname', 'fieldtype', 'fieldlength', 'field description', 'othernotes']
        
        for idx, line in enumerate(lines[:15]):
            line_lower = line.lower()
            
            matches = sum(1 for kw in detailed_keywords if kw in line_lower)
            if matches >= 3:
                columns = self._extract_column_names(line)
                return columns, idx
            
            if any(kw in line_lower for kw in ['data source', 'load type', 'frequency']):
                columns = self._extract_column_names(line)
                return columns, idx
        
        return [], -1
    
    def _extract_column_names(self, line: str) -> List[str]:
        parts = re.split(r'\s{2,}|\t', line)
        columns = [p.strip() for p in parts if p.strip()]
        
        if not columns:
            if 'FieldName' in line:
                return ['FieldName', 'FieldType', 'FieldLength', 'Field Description', 'OtherNotes']
            else:
                return ['Column1', 'Column2', 'Column3']
        
        return columns
    
    def _is_detailed_format(self, columns: List[str]) -> bool:
        detailed_keywords = ['fieldname', 'fieldtype', 'fieldlength', 'description']
        columns_lower = [c.lower() for c in columns]
        
        matches = sum(1 for kw in detailed_keywords if any(kw in col for col in columns_lower))
        return matches >= 2
    
    def _parse_detailed_format(self, lines: List[str], columns: List[str]) -> List[ColumnMetadata]:
        results = []
        current_row = None
        
        for line in lines:
            line_stripped = line.strip()
            
            if not line_stripped or line_stripped.startswith('Continued on next page'):
                continue
            
            if self._looks_like_new_row(line):
                if current_row:
                    results.append(current_row)
                
                parts = self._split_row(line, len(columns))
                current_row = self._create_column_metadata(parts, columns)
            else:
                if current_row:
                    current_row.description += " " + line_stripped
        
        if current_row:
            results.append(current_row)
        
        return results
    
    def _parse_simple_format(self, lines: List[str], columns: List[str]) -> List[ColumnMetadata]:
        results = []
        
        for line in lines:
            line_stripped = line.strip()
            
            if not line_stripped or line_stripped.startswith('Continued on next page'):
                continue
            
            parts = self._split_row(line, len(columns))
            
            if parts and parts[0]:
                metadata = ColumnMetadata(
                    column_name=parts[0] if len(parts) > 0 else "",
                    description=parts[1] if len(parts) > 1 else ""
                )
                results.append(metadata)
        
        return results
    
    def _looks_like_new_row(self, line: str) -> bool:
        line_stripped = line.strip()
        
        if not line_stripped:
            return False
        
        if re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*\s+', line_stripped):
            return True
        
        if re.match(r'^\S+\s+\S+', line_stripped):
            return True
        
        return not line_stripped[0].islower()
    
    def _split_row(self, line: str, expected_cols: int) -> List[str]:
        parts = re.split(r'\s{2,}|\t', line)
        parts = [p.strip() for p in parts if p.strip()]
        
        while len(parts) < expected_cols:
            parts.append("")
        
        return parts[:expected_cols]
    
    def _create_column_metadata(self, parts: List[str], columns: List[str]) -> ColumnMetadata:
        metadata = ColumnMetadata(column_name="")
        
        for idx, col_name in enumerate(columns):
            value = parts[idx] if idx < len(parts) else ""
            col_lower = col_name.lower()
            
            if 'fieldname' in col_lower or col_lower == 'column name':
                metadata.column_name = value
            elif 'fieldtype' in col_lower or 'data type' in col_lower or col_lower == 'type':
                metadata.data_type = value
            elif 'fieldlength' in col_lower or 'length' in col_lower:
                metadata.field_length = value
            elif 'description' in col_lower:
                metadata.description = value
            elif 'othernotes' in col_lower or 'notes' in col_lower:
                metadata.other_notes = value
            elif idx == 0 and not metadata.column_name:
                metadata.column_name = value
        
        return metadata
    
    def _parse_intelligent(self, lines: List[str], table_number: str) -> List[ColumnMetadata]:
        """
        Intelligent parser that handles PDF text extraction quirks.
        Looks for the standard pattern: FieldName, FieldType, FieldLength, Description, OtherNotes
        and reconstructs rows even when they're split across multiple lines.
        """
        # Preprocess lines to merge split field names and data types
        lines = self._merge_split_tokens(lines)
        
        # Find the header line with FieldName, FieldType, etc. (optional)
        header_idx = -1
        for idx, line in enumerate(lines[:20]):
            line_lower = line.lower()
            if 'fieldname' in line_lower and ('fieldtype' in line_lower or 'fieldty' in line_lower):
                header_idx = idx
                break
        
        # If no header found, try to detect the pattern anyway
        # Look for sequences of: FieldName, DataType, Number, Description
        if header_idx == -1:
            # Check if we have the pattern without explicit headers
            if self._has_field_pattern(lines[:30]):
                header_idx = -1  # Start from beginning
            else:
                return []
        
        # Start parsing from after the header (or from start if no header)
        results = []
        i = header_idx + 1 if header_idx >= 0 else 0
        
        while i < len(lines):
            line = lines[i].strip()
            
            # Skip empty lines, continuation markers, and section headers
            if not line or line.startswith('Continued on next page') or line.startswith('Table '):
                i += 1
                continue
            
            # Check if this looks like a field name (start of a new row)
            if self._is_field_name(line):
                # This is a potential field name - try to extract the full row
                field_data = self._extract_field_row(lines, i)
                if field_data:
                    results.append(field_data['metadata'])
                    i = field_data['next_index']
                else:
                    i += 1
            else:
                i += 1
        
        if results:
            self.logger.debug(f"Intelligent parser extracted {len(results)} columns from table {table_number}")
        
        return results
    
    def _is_field_name(self, line: str) -> bool:
        """
        Determine if a line looks like a field name.
        Field names typically:
        - Start with a letter or underscore
        - Contain alphanumeric characters and underscores
        - Are relatively short (< 100 chars)
        - Don't start with lowercase articles or common words
        """
        line = line.strip()
        if not line or len(line) > 100:
            return False
        
        # Skip header artifacts that look like field names but aren't
        header_artifacts = ['fieldname', 'fieldtype', 'fieldty', 'fieldlen', 'gth', 
                           'field description', 'othernotes', 'field name', 'data type',
                           'field length', 'other notes', 'description', 'notes',
                           'pe', 'len']
        if line.lower() in header_artifacts:
            return False
        
        # Skip MEDICARE fragments that should have been merged
        medicare_fragments = ['CARE', 'ICARE', 'EDICARE', 'DICARE', 'E']
        if line in medicare_fragments:
            return False
        
        # Skip common description words that appear mid-table
        description_words = ['Claims', 'Only', 'Date', 'Occurrence']
        if line in description_words:
            return False
        
        # Skip common descriptive text starters
        skip_starters = ['the ', 'this ', 'a ', 'an ', 'contains', 'indicates', 'represents',
                        'table ', 'continued on', 'field ', 'data ', 'type ', 'claim ',
                        'nch ', 'encrypted ', 'date ', 'code ', 'number ']
        if any(line.lower().startswith(s) for s in skip_starters):
            return False
        
        # Skip lines that look like descriptions or notes (contain special chars or lowercase words)
        # Field names are typically: BENE_ID, CLM_ID, MemberID, etc.
        # NOT: "CDPS+Rxin", "put(0/1)", "Claim ID"
        if any(char in line for char in ['+', '(', ')', '/', ',', '.', ' ']):
            return False
        
        # Check if it matches field name pattern
        # Typical field names: BENE_ID, MemberID, Plan, etc.
        if re.match(r'^[A-Z][A-Za-z0-9_]*$', line):
            return True
        if re.match(r'^[a-z][a-z0-9_]*$', line):
            return True
        
        return False
    
    def _extract_field_row(self, lines: List[str], start_idx: int) -> Optional[Dict]:
        """
        Extract a complete field row starting from start_idx.
        Expected pattern (may be split across lines):
        - Line 1: FieldName
        - Line 2: FieldType (character, integer, etc.)
        - Line 3: FieldLength (number or empty)
        - Line 4+: Description (may span multiple lines)
        - Last: OtherNotes (optional)
        """
        field_name = lines[start_idx].strip()
        i = start_idx + 1
        
        # Look ahead to collect the next few lines
        lookahead = []
        max_lookahead = 20  # Increased to handle longer descriptions
        
        # Track if we've seen the required components
        found_type = False
        found_length = False
        
        while i < len(lines) and len(lookahead) < max_lookahead:
            line = lines[i].strip()
            if not line:
                i += 1
                continue
            
            # Stop if we hit another field name after finding a data type
            # Don't require field_length since many fields don't have numeric lengths
            # However, don't stop if this line starts with underscore (it's a continuation)
            if found_type and self._is_field_name(line) and not line.startswith('_'):
                # Make sure we've collected at least some description
                if len(lookahead) >= 2:
                    break
            
            # Stop at table markers
            if line.startswith('Table ') or line.startswith('Continued on next page'):
                break
            
            # Skip header artifacts that appear mid-table
            if line.lower() in ['fieldname', 'fieldtype', 'fieldty', 'pe', 'fieldlen', 'gth', 
                               'field description', 'othernotes']:
                i += 1
                continue
            
            # Check if this is a data type
            if not found_type and self._is_data_type(line):
                found_type = True
            
            # Check if this is a length (after type)
            if found_type and not found_length:
                if line.replace('.', '').isdigit() or re.match(r'^\d+$', line):
                    found_length = True
            
            lookahead.append(line)
            i += 1
        
        if not lookahead:
            return None
        
        # Try to identify field type and length
        field_type = ""
        field_length = ""
        description_parts = []
        other_notes = ""
        
        # First line after field name is usually the type
        if lookahead:
            potential_type = lookahead[0]
            if self._is_data_type(potential_type):
                field_type = potential_type
                lookahead = lookahead[1:]
        
        # Next might be length (if it's a number or numeric string)
        if lookahead:
            potential_length = lookahead[0].strip()
            # Check if it's a number or looks like a length specification
            if potential_length.replace('.', '').isdigit() or re.match(r'^\d+$', potential_length):
                field_length = potential_length
                lookahead = lookahead[1:]
        
        # Rest is description (and possibly other notes)
        # Filter out any remaining header artifacts
        description_parts = [p for p in lookahead 
                           if p.lower() not in ['fieldname', 'fieldtype', 'fieldlen', 'gth', 
                                               'field description', 'othernotes', 'pe']]
        
        # Join description parts, cleaning up
        description = " ".join(description_parts) if description_parts else ""
        description = description.strip()
        
        # Validation: if we didn't find a data type, this might not be a valid field
        if not field_type:
            self.logger.debug(f"Skipping potential field '{field_name}' - no data type found")
            return None
        
        # Create metadata
        metadata = ColumnMetadata(
            column_name=field_name,
            data_type=field_type,
            field_length=field_length,
            description=description,
            other_notes=other_notes
        )
        
        return {
            'metadata': metadata,
            'next_index': i
        }
    
    def _is_data_type(self, text: str) -> bool:
        """
        Check if text looks like a data type.
        """
        text_lower = text.lower().strip()
        common_types = [
            'character', 'varchar', 'char', 'text', 'string',
            'integer', 'int', 'bigint', 'smallint', 'tinyint',
            'float', 'double', 'decimal', 'numeric', 'real',
            'date', 'datetime', 'timestamp', 'time',
            'boolean', 'bool', 'bit',
            'binary', 'varbinary', 'blob'
        ]
        
        return any(dtype in text_lower for dtype in common_types)
    
    def _merge_split_tokens(self, lines: List[str]) -> List[str]:
        """
        Merge tokens that are split across lines in the PDF.
        Examples:
        - "CARR_NU" + "M" -> "CARR_NUM"
        - "floatingpo" + "int" -> "floating point"
        - "PRNCPAL" + "_DGNS_CD" -> "PRNCPAL_DGNS_CD"
        - "ACP_MEDI" + "CARE" -> "ACP_MEDICARE"
        - "RFRNC_YR floatingpo" -> split into "RFRNC_YR" and "floatingpo"
        """
        merged = []
        i = 0
        
        while i < len(lines):
            line = lines[i].strip()
            
            if not line:
                merged.append(line)
                i += 1
                continue
            
            # Check if line contains both field name and data type (e.g., "RFRNC_YR floatingpo")
            parts = line.split()
            if len(parts) == 2:
                if self._is_data_type(parts[1]) or parts[1].lower() in ['floatingpo', 'charac']:
                    # Split into two lines
                    merged.append(parts[0])
                    # Check if next line is "int" to merge with floatingpo
                    if parts[1].lower() == 'floatingpo' and i + 1 < len(lines):
                        next_line = lines[i + 1].strip()
                        if next_line.lower() == 'int':
                            merged.append('floating point')
                            i += 2
                            continue
                    merged.append(parts[1])
                    i += 1
                    continue
            
            # Check if line is just "floatingpo" followed by "int" - merge them
            if line.lower() == 'floatingpo' and i + 1 < len(lines):
                next_line = lines[i + 1].strip()
                if next_line.lower() == 'int':
                    merged.append('floating point')
                    i += 2
                    continue
            
            # Special case: if current line starts with underscore, merge with previous merged token
            # This handles cases where previous merging created a token but left an underscore continuation
            # E.g., after merging PRVDR_VL + DTN_TYPE = PRVDR_VLDTN_TYPE, we need to merge _CD
            if line.startswith('_') and len(merged) > 0:
                last_merged = merged[-1]
                # Only merge if the last merged token looks like a field name (not a data type)
                if not self._is_data_type(last_merged):
                    merged[-1] = last_merged + line
                    i += 1
                    continue
            
            # Look ahead to see if next line should be merged
            if i + 1 < len(lines):
                next_line = lines[i + 1].strip()
                
                # Case 1: Field name ending with partial MEDICARE + "CARE", "ICARE", "EDICARE", "DICARE"
                # Examples: 
                # "ACP_MEDI" + "CARE" → ACP_MEDICARE
                # "ALCO_MED" + "ICARE" → ALCO_MEDICARE
                # "AUTISM_M" + "EDICARE" → AUTISM_MEDICARE
                # "DEPSN_ME" + "DICARE" → DEPSN_MEDICARE
                if line and next_line and next_line in ['CARE', 'ICARE', 'EDICARE', 'DICARE']:
                    # Check if line ends with any partial MEDICARE pattern
                    if (line.endswith('_MEDI') or line.endswith('_MED') or 
                        line.endswith('_ME') or (line.endswith('_M') and len(line) > 2)):
                        # Merge to form complete field name
                        merged.append(line + next_line)
                        i += 2
                        continue
                
                # Case 1b: Field name ending with "_MEDICAR" + "E" → "_MEDICARE"
                if line and next_line and line.endswith('_MEDICAR') and next_line == 'E':
                    merged.append(line + 'E')
                    i += 2
                    continue
                
                # Case 2: Field name ending with underscore or incomplete (e.g., "CARR_NU" + "M")
                # Also handles: "DEMO_INF" + "O_TXT" where O completes INF to INFO
                # And: "PRVDR_VL" + "DTN_TYPE" where DTN_TYPE is a continuation
                if line and next_line and line.isupper():
                    # Check if next_line is a multi-character fragment that should be merged
                    # E.g., "PRVDR_VL" + "DTN_TYPE" (both end with incomplete patterns)
                    if (next_line and next_line.isupper() and not self._is_data_type(next_line) and
                        next_line not in ['CARE', 'ICARE', 'EDICARE', 'DICARE']):
                        # If current line ends with incomplete pattern (like _VL) and next is also uppercase
                        # This is likely a continuation
                        if not line.endswith('_') and not next_line.startswith('_'):
                            # Check if both look like fragments (not complete field names)
                            last_part = line.split('_')[-1] if '_' in line else line
                            if len(last_part) <= 3 or (len(next_line) <= 10 and '_' in next_line):
                                # Merge them
                                merged.append(line + next_line)
                                i += 2
                                continue
                    
                    # Check if next_line starts with a single letter that could complete current line
                    # E.g., "DEMO_INF" + "O_TXT" = "DEMO_INFO_TXT"
                    if (next_line and len(next_line) > 1 and next_line[0].isupper() and 
                        '_' in next_line and not self._is_data_type(next_line)):
                        # Check if first letter completes the last word of current line
                        if not line.endswith('_'):
                            # Merge with the first letter completing the word
                            merged.append(line + next_line)
                            i += 2
                            continue
                    
                    # Original logic for short fragments
                    if (len(next_line) <= 3 and next_line.isupper() and next_line.isalpha() and
                        not self._is_data_type(next_line) and
                        next_line not in ['CARE', 'ICARE', 'EDICARE', 'DICARE']):
                        if line.endswith('_'):
                            merged.append(line + next_line)
                            i += 2
                            continue
                
                # Case 3: Multi-line field name reconstruction
                # Handles patterns like:
                # - "CARR_CLM" + "_SOS_NPI" + "_NUM" → CARR_CLM_SOS_NPI_NUM
                # - "DEMO_ID" + "_SQNC_NU" + "M" → DEMO_ID_SQNC_NUM
                # - "CLM_RSDL" + "_PYMT_IN" + "D_CD" → CLM_RSDL_PYMT_IND_CD
                # - "PRVDR_VL" + "DTN_TYPE" + "_CD" → PRVDR_VLDTN_TYPE_CD
                if line and next_line.startswith('_'):
                    # Start merging
                    combined = line + next_line
                    j = i + 2
                    
                    # Continue merging while we see field name fragments
                    while j < len(lines):
                        peek = lines[j].strip()
                        
                        # Stop if we hit a data type
                        if self._is_data_type(peek):
                            break
                        
                        # Stop if we hit an empty line
                        if not peek:
                            j += 1
                            continue
                        
                        # Continue if it starts with underscore
                        if peek.startswith('_'):
                            combined += peek
                            j += 1
                            continue
                        
                        # Continue if it's a short uppercase fragment (likely continuation)
                        # Examples: "M", "D_CD", "O_TXT", "DTN_TYPE"
                        # Check if it looks like a field name fragment vs a complete field
                        if peek.isupper() and len(peek) <= 10 and peek not in ['CARE', 'ICARE', 'EDICARE', 'DICARE']:
                            # For fragments with underscores (like "D_CD")
                            if '_' in peek:
                                # Special case: if peek is like "D_CD" (single letter + underscore + rest)
                                # Check if the single letter completes the previous fragment
                                # E.g., "_PYMT_IN" + "D_CD" where D completes IN to IND
                                if len(peek) > 2 and peek[1] == '_':
                                    first_letter = peek[0]
                                    rest = peek[2:]
                                    # Check if previous part ends with 2-3 letters that could be completed
                                    if combined and not combined.endswith('_'):
                                        last_part = combined.split('_')[-1] if '_' in combined else combined
                                        if len(last_part) <= 3:
                                            # Complete the word: IN + D = IND
                                            combined = combined + first_letter + '_' + rest
                                        else:
                                            combined += '_' + peek
                                    else:
                                        combined += '_' + peek
                                else:
                                    combined += '_' + peek
                                j += 1
                                continue
                            
                            # For single letters or short fragments without underscores
                            if len(peek) <= 3:
                                # Single letters: check if they complete the previous fragment
                                if len(peek) == 1:
                                    if combined and not combined.endswith('_'):
                                        last_part = combined.split('_')[-1] if '_' in combined else combined
                                        if len(last_part) <= 3:
                                            combined += peek
                                        else:
                                            combined += '_' + peek
                                    else:
                                        combined += peek
                                else:
                                    # 2-3 letter fragments
                                    if not self._is_field_name(peek):
                                        combined += '_' + peek if not combined.endswith('_') else combined + peek
                                    else:
                                        break
                                j += 1
                                continue
                            
                            # Longer fragments (4-10 chars) - only merge if they don't look like complete field names
                            if not self._is_field_name(peek):
                                combined += '_' + peek if not combined.endswith('_') and not peek.startswith('_') else combined + peek
                                j += 1
                                continue
                        
                        # Stop if we hit something that looks like a complete field name
                        break
                    
                    merged.append(combined)
                    i = j
                    continue
                
                # Case 4: Data type split (e.g., "floatingpo" + "int")
                if line.lower() == 'floatingpo' and next_line.lower() == 'int':
                    merged.append('floating point')
                    i += 2
                    continue
                
                # Case 5: "character" split across lines
                if line.lower() in ['charac', 'chara'] and next_line.lower() in ['ter', 'cter']:
                    merged.append('character')
                    i += 2
                    continue
                
                # Case 6: Field name continuation with "EVE" + "R" = "EVER"
                if (line and next_line and
                    line.endswith('_EVE') and next_line == 'R'):
                    merged.append(line + 'R')
                    i += 2
                    continue
                
                # Case 7: Field name + "_EVER" suffix (e.g., previous field + "_EVER")
                # This handles cases where _EVER appears on its own line after a complete field
                if next_line == '_EVER':
                    # This is likely a suffix for the previous field, skip it as separate field
                    # It will be handled as part of description
                    pass
            
            # No merge needed
            merged.append(line)
            i += 1
        
        return merged
    
    def _has_field_pattern(self, lines: List[str]) -> bool:
        """
        Check if lines contain the field pattern even without headers.
        Look for: FieldName, DataType, Number, Description sequence.
        """
        # Look for at least one instance of the pattern
        for i in range(len(lines) - 3):
            line1 = lines[i].strip()
            line2 = lines[i+1].strip() if i+1 < len(lines) else ""
            line3 = lines[i+2].strip() if i+2 < len(lines) else ""
            
            # Check if this looks like: FieldName, DataType, Number
            if (self._is_field_name(line1) and 
                self._is_data_type(line2) and 
                (line3.isdigit() or not line3)):
                return True
        
        return False
