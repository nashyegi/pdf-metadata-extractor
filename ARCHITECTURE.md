# Architecture Documentation

## System Overview

The PDF Metadata Extractor is a production-grade system designed to extract table metadata from large PDF documents with zero data loss and deterministic results.

## Core Design Principles

1. **No AI/LLM Dependency**: Pure rule-based extraction using regex and pattern matching
2. **Memory Efficient**: Stream processing, one page at a time
3. **Fault Tolerant**: Checkpoint system, resume capability, comprehensive error handling
4. **Deterministic**: Same input always produces same output
5. **Scalable**: Handles documents with 1000+ pages

## Architecture Layers

```
┌─────────────────────────────────────────────────────────┐
│                     CLI Interface                        │
│                      (main.py)                          │
└─────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────┐
│                  Orchestration Layer                     │
│                   (processor.py)                        │
│  - Coordinates all components                           │
│  - Manages checkpoints                                  │
│  - Progress tracking                                    │
└─────────────────────────────────────────────────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        ▼                   ▼                   ▼
┌──────────────┐  ┌──────────────────┐  ┌──────────────┐
│ PDF Reader   │  │  State Machine   │  │ CSV Writer   │
│              │  │                  │  │              │
│ - Streaming  │  │ - Table boundary │  │ - Incremental│
│ - Page-by-   │  │   detection      │  │   writing    │
│   page       │  │ - Multi-page     │  │ - Excel      │
│              │  │   handling       │  │   output     │
└──────────────┘  └──────────────────┘  └──────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        ▼                   ▼                   ▼
┌──────────────┐  ┌──────────────────┐  ┌──────────────┐
│ Pattern      │  │ Metadata Parser  │  │ Logger       │
│ Matcher      │  │                  │  │              │
│              │  │ - Column         │  │ - Statistics │
│ - Regex      │  │   extraction     │  │ - Error      │
│ - Multi-     │  │ - Type parsing   │  │   tracking   │
│   format     │  │ - Description    │  │              │
└──────────────┘  └──────────────────┘  └──────────────┘
```

## Component Details

### 1. PDF Reader (`src/core/pdf_reader.py`)

**Responsibility**: Stream PDF pages one at a time

**Key Features**:
- Uses PyMuPDF (fitz) for reliable text extraction
- Generator-based iteration for memory efficiency
- Error handling for corrupted pages
- Context manager support

**Memory Footprint**: ~10-50KB per page (only current page in memory)

### 2. State Machine (`src/core/state_machine.py`)

**Responsibility**: Detect table boundaries across pages

**States**:
```
SCANNING → Looking for table start
TABLE_HEADER_FOUND → Table detected, reading headers
READING_COLUMNS → Parsing column definitions
READING_ROWS → Accumulating table data
TABLE_CONTINUED → Multi-page continuation
TABLE_COMPLETE → Ready to extract
```

**Key Logic**:
- Buffers table content until end marker detected
- Handles continuation markers: "(Continued on next page)"
- Detects table end via: new table start, section headers, blank lines
- Page boundaries are transparent to table detection

**Critical Feature**: Never splits a table mid-content

### 3. Pattern Matcher (`src/core/pattern_matcher.py`)

**Responsibility**: Regex-based pattern recognition

**Patterns Detected**:
- Table start: `Table N: Title`, `Table N - Title`
- Continuation: `(Continued)`, `Continued on next page`
- Section headers: `0.2.1 Section Name`
- Column headers: Multiple format detection

**Configurable**: All patterns in `config/patterns.yaml`

### 4. Metadata Parser (`src/core/metadata_parser.py`)

**Responsibility**: Extract column information from table text

**Supports Two Formats**:

**Detailed Format**:
```
FieldName | FieldType | FieldLength | Description | OtherNotes
MemberID  | character | 10          | Member ID   | Primary key
```

**Simple Format**:
```
Column Name | Description
Data Source | Source system name
```

**Auto-detection**: Identifies format based on column headers

**Parsing Strategy**:
- Split rows by whitespace (2+ spaces or tabs)
- Handle multi-line descriptions
- Accumulate continuation lines
- Clean and normalize text

### 5. CSV Writer (`src/output/csv_writer.py`)

**Responsibility**: Generate output files

**Output Schema**:
```python
{
    'table_number': str,      # e.g., "1", "5", "2.1"
    'table_name': str,        # Full table title
    'column_name': str,       # Column/field name
    'data_type': str,         # Data type (if available)
    'field_length': str,      # Length (if available)
    'description': str,       # Column description
    'other_notes': str,       # Additional notes
    'page_start': int,        # Starting page
    'page_end': int,          # Ending page
    'extraction_timestamp': str  # When extracted
}
```

**Features**:
- Incremental row accumulation
- CSV and Excel output
- Auto-formatted Excel columns
- UTF-8 encoding

### 6. Logger (`src/utils/logger.py`)

**Responsibility**: Comprehensive logging and statistics

**Tracks**:
- Pages processed
- Tables found vs extracted
- Column counts
- Warnings and errors
- Processing time

**Output**: Both file and console logging

### 7. Checkpoint Manager (`src/utils/checkpoint.py`)

**Responsibility**: Save/restore processing state

**Checkpoint Data**:
- Last processed page
- State machine state
- Tables extracted so far

**Frequency**: Every 50 pages (configurable)

**Resume Logic**: Continue from last checkpoint on `--resume`

## Data Flow

```
1. PDF File
   ↓
2. Page-by-Page Extraction (PDFReader)
   ↓
3. Line-by-Line Processing (StateMachine)
   ↓
4. Pattern Matching (PatternMatcher)
   ↓
5. Table Buffer Accumulation (StateMachine)
   ↓
6. Table Completion Detection (StateMachine)
   ↓
7. Metadata Parsing (MetadataParser)
   ↓
8. CSV Row Generation (CSVWriter)
   ↓
9. Output Files (CSV + Excel)
```

## Critical Algorithms

### Table Boundary Detection

```python
for each page:
    for each line:
        if line matches "Table N:":
            if not continuation:
                finalize_previous_table()
                start_new_table()
        
        elif in_table and line matches continuation:
            mark_continuation()
            continue_accumulating()
        
        elif in_table and line matches new_table:
            finalize_current_table()
            start_new_table()
        
        elif in_table and blank_lines > threshold:
            finalize_current_table()
        
        else:
            accumulate_line()
```

### Multi-Page Table Handling

```python
Table 5: Risk Adjustment File
FieldName  FieldType  Description
MemberID   character  Member ID
...
(Continued on next page)

[PAGE BREAK - TRANSPARENT TO SYSTEM]

Table 5: Risk Adjustment File (Continued)
Island     character  Island code
...
```

**System Behavior**:
1. Detects "Table 5" on page 1
2. Accumulates rows
3. Sees "(Continued on next page)" → keeps buffer open
4. Next page: sees "Table 5 (Continued)" → continues same buffer
5. Accumulates more rows
6. Detects end marker → finalizes complete table

**Result**: Single table entry with all columns, page_start=1, page_end=2

## Configuration System

### `config/patterns.yaml`

**Customizable Elements**:
- Table start patterns (regex)
- Continuation markers
- Section header patterns
- Column header keywords
- Processing parameters (checkpoint interval, blank line threshold)
- Output settings (CSV columns, Excel generation)

**Example Customization**:
```yaml
table_patterns:
  table_start:
    - pattern: 'Table\s+(\d+)\s*:\s*(.+)'
    - pattern: 'Appendix\s+([A-Z])\s*:\s*(.+)'  # Add new pattern
```

## Error Handling Strategy

### Levels of Fault Tolerance

1. **Page-level**: Skip corrupted pages, log error, continue
2. **Table-level**: Log unparseable tables, save raw text, continue
3. **Row-level**: Skip malformed rows, log warning, continue
4. **System-level**: Checkpoint every N pages, resume on crash

### Error Recovery

```python
try:
    extract_table(buffer)
except ParsingError as e:
    logger.error(f"Table {num}: {e}")
    save_raw_text(buffer)  # For manual review
    continue  # Don't crash entire process
```

## Performance Characteristics

### Time Complexity
- **Per Page**: O(n) where n = lines per page
- **Per Table**: O(m) where m = rows in table
- **Overall**: O(P × L) where P = pages, L = avg lines/page

### Space Complexity
- **Active Memory**: O(1) - only current page + current table buffer
- **Output Memory**: O(T × C) where T = tables, C = columns

### Scalability
- **100 pages**: ~1 minute
- **1000 pages**: ~10-15 minutes
- **10000 pages**: ~2-3 hours (with checkpoints)

## Extension Points

### Adding New Table Formats

1. Add pattern to `config/patterns.yaml`
2. Update `PatternMatcher._detect_columns()` if needed
3. Add parsing logic to `MetadataParser` if needed

### Adding New Output Formats

1. Create new writer in `src/output/`
2. Implement `add_table()` and `write()` methods
3. Call from `processor.py`

### Adding Parallel Processing

1. After sequential scan, we know table boundaries
2. Can process independent tables in parallel
3. Merge results at end
4. **Note**: Currently sequential for safety

## Testing Strategy

### Unit Tests (Future)
- Pattern matching edge cases
- State machine transitions
- Parser handling of malformed data

### Integration Tests (Future)
- End-to-end with sample PDFs
- Multi-page table scenarios
- Resume from checkpoint

### Manual Testing
1. Small PDF (10 pages, 2-3 tables)
2. Medium PDF (100 pages, 10+ tables)
3. Large PDF (1000+ pages, 50+ tables)
4. Edge cases: tables at page boundaries, complex descriptions

## Security Considerations

- **Input Validation**: PDF file existence, format verification
- **Path Sanitization**: Output paths validated
- **Resource Limits**: Memory-bounded processing
- **No Code Execution**: Pure data extraction, no eval/exec

## Future Enhancements

1. **OCR Support**: Handle scanned PDFs via Tesseract
2. **Parallel Processing**: Process independent tables concurrently
3. **DDL Generation**: Auto-generate CREATE TABLE statements
4. **JSON Output**: Alternative to CSV/Excel
5. **Web Interface**: Upload PDF, download results
6. **Batch Processing**: Process multiple PDFs in one run
7. **Machine Learning**: Auto-learn table patterns from examples
