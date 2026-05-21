# PDF Metadata Extractor - Project Summary

## What This Project Does

Extracts table metadata (table names, column names, data types, descriptions) from PDF documents and outputs to CSV/Excel format. Designed for large documents (1000+ pages) with intelligent handling of multi-page tables.

## Key Features

✓ **Zero Data Loss**: Deterministic extraction, no AI/LLM randomness
✓ **Multi-Page Tables**: Handles tables spanning multiple pages
✓ **Memory Efficient**: Processes 1000+ page PDFs without loading everything
✓ **Resume Capability**: Checkpoint system for interrupted processing
✓ **Production Ready**: Comprehensive logging, error handling, validation

## Project Structure

```
extract_metadata/
├── input/                      # Place PDF files here
├── output/                     # Generated CSV/Excel files
├── logs/                       # Execution logs
├── checkpoints/                # Resume state
├── config/
│   └── patterns.yaml           # Extraction patterns (customizable)
├── src/
│   ├── core/
│   │   ├── pdf_reader.py       # Page-by-page PDF streaming
│   │   ├── state_machine.py    # Table boundary detection
│   │   ├── pattern_matcher.py  # Regex pattern matching
│   │   └── metadata_parser.py  # Column extraction
│   ├── output/
│   │   └── csv_writer.py       # CSV/Excel generation
│   └── utils/
│       ├── logger.py           # Logging & statistics
│       └── checkpoint.py       # Checkpoint management
├── main.py                     # CLI entry point
├── verify_setup.py             # Installation verification
├── requirements.txt            # Python dependencies
├── README.md                   # Full documentation
├── QUICKSTART.md               # Quick start guide
├── INSTALLATION.md             # Installation instructions
└── ARCHITECTURE.md             # Technical architecture
```

## Quick Start

### 1. Install Dependencies
```bash
cd /Users/nareshyegireddi/extract_metadata
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Verify Setup
```bash
python verify_setup.py
```

### 3. Run Extraction
```bash
# Copy your PDF to input/
cp /path/to/document.pdf input/

# Run extraction
python main.py --input input/document.pdf

# Check output/
ls -lh output/
```

## Output Format

CSV/Excel with normalized schema:

| Column | Description |
|--------|-------------|
| table_number | Table identifier (e.g., "1", "5") |
| table_name | Full table title |
| column_name | Column/field name |
| data_type | Data type (if available) |
| field_length | Field length (if available) |
| description | Column description |
| other_notes | Additional notes |
| page_start | Starting page number |
| page_end | Ending page number |
| extraction_timestamp | Extraction time |

**Usage**: Open in Excel/Google Sheets, filter by `table_name` to see all columns for a specific table.

## How It Works

### Table Detection
- Scans PDF page-by-page
- Detects table start: `Table N: Title`
- Accumulates table content
- Handles continuation: `(Continued on next page)`
- Detects table end: new table, section header, blank lines

### Multi-Page Handling
- Tables spanning pages are automatically detected
- Continuation markers prevent premature finalization
- Complete table extracted only when truly finished
- **Critical**: Never splits a table mid-content

### Memory Efficiency
- Processes one page at a time (~10-50KB)
- Only buffers current table
- Suitable for 1000+ page PDFs

## Configuration

Edit `config/patterns.yaml` to customize:
- Table detection patterns (regex)
- Column header keywords
- Checkpoint interval
- Output settings

## Advanced Usage

**Resume interrupted processing:**
```bash
python main.py --input input/large_file.pdf --resume
```

**Custom output directory:**
```bash
python main.py --input input/file.pdf --output custom_output/
```

**View all options:**
```bash
python main.py --help
```

## Performance

- **Small (< 100 pages)**: < 1 minute
- **Medium (100-500 pages)**: 2-5 minutes
- **Large (500-1000 pages)**: 5-15 minutes
- **Very Large (1000+ pages)**: 15-30 minutes

## Troubleshooting

| Issue | Solution |
|-------|----------|
| No tables detected | Check logs, adjust patterns in config |
| Missing columns | Verify column headers match config |
| Installation fails | See INSTALLATION.md |
| Out of memory | System is memory-efficient, check disk space |

## Documentation

- **README.md**: Comprehensive documentation
- **QUICKSTART.md**: 5-minute quick start
- **INSTALLATION.md**: Detailed installation guide
- **ARCHITECTURE.md**: Technical architecture details

## Technical Highlights

### State Machine
```
SCANNING → TABLE_HEADER_FOUND → READING_COLUMNS → 
READING_ROWS → TABLE_CONTINUED → TABLE_COMPLETE
```

### Key Components
1. **PDFReader**: PyMuPDF-based streaming reader
2. **StateMachine**: Table boundary detection
3. **PatternMatcher**: Regex-based pattern recognition
4. **MetadataParser**: Column extraction logic
5. **CSVWriter**: Output generation
6. **CheckpointManager**: Resume capability

### Design Principles
- No AI/LLM (deterministic results)
- Memory-efficient streaming
- Fault-tolerant with checkpoints
- Comprehensive logging
- Configurable patterns

## Example Workflow

```bash
# 1. Setup (one-time)
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python verify_setup.py

# 2. Extract metadata
cp database_schema.pdf input/
python main.py --input input/database_schema.pdf

# 3. Review results
open output/database_schema_metadata_*.xlsx

# 4. Check logs if needed
cat logs/database_schema_*.log
```

## Dependencies

- PyMuPDF (fitz) - PDF text extraction
- pdfplumber - Backup PDF parsing
- pandas - Data manipulation
- openpyxl - Excel generation
- pyyaml - Configuration
- tqdm - Progress bars

## Supported Table Formats

### Format 1: Detailed Fields
```
Table 5: Risk Adjustment File
FieldName  FieldType  FieldLength  Description  OtherNotes
MemberID   character  10           Member ID    Primary key
```

### Format 2: Simple Tables
```
Table 1: Data Sources
Data Source  Load Type  Frequency  Notes
HPMMIS       Mixed      Weekly     Production system
```

Auto-detects format based on column headers.

## Future Enhancements

- OCR support for scanned PDFs
- DDL generation (CREATE TABLE statements)
- JSON output format
- Web interface
- Batch processing multiple PDFs
- Parallel processing for independent tables

## Support

1. Check logs in `logs/` directory
2. Review `README.md` for detailed documentation
3. Run `python verify_setup.py` to check installation
4. Adjust patterns in `config/patterns.yaml` if needed

## License

Proprietary - Internal Use Only

---

**Ready to use!** Place PDF in `input/`, run `python main.py --input input/your_file.pdf`, get results in `output/`.
