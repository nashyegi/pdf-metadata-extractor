# PDF Metadata Extractor

A production-grade, robust system for extracting table metadata from PDF documents. Designed to handle large documents (1000+ pages) with intelligent table boundary detection, multi-page table handling, and zero data loss.

## Features

- **Intelligent Table Detection**: Automatically identifies tables across multiple formats
- **Multi-Page Table Support**: Handles tables that span multiple pages with continuation markers
- **Memory Efficient**: Streams pages one at a time, suitable for very large PDFs
- **Checkpoint System**: Resume capability for interrupted processing
- **Comprehensive Logging**: Detailed logs with statistics and error tracking
- **Flexible Output**: CSV and Excel formats with normalized schema
- **Zero AI Dependency**: Pure rule-based extraction for deterministic results
- **Production Ready**: Error handling, validation, and progress tracking

## Installation

1. **Clone or navigate to the project directory:**
```bash
cd /Users/nareshyegireddi/extract_metadata
```

2. **Create a virtual environment (recommended):**
```bash
python3 -m venv venv
source venv/bin/activate  # On macOS/Linux
# or
venv\Scripts\activate  # On Windows
```

3. **Install dependencies:**
```bash
pip install -r requirements.txt
```

## Project Structure

```
extract_metadata/
├── input/                  # Place PDF files here
├── output/                 # Generated CSV/Excel files
├── logs/                   # Execution logs
├── checkpoints/            # Resume state for large files
├── config/
│   └── patterns.yaml       # Configurable extraction patterns
├── src/
│   ├── core/
│   │   ├── pdf_reader.py           # PDF streaming reader
│   │   ├── state_machine.py        # Table boundary detection
│   │   ├── pattern_matcher.py      # Regex pattern matching
│   │   └── metadata_parser.py      # Column extraction logic
│   ├── output/
│   │   └── csv_writer.py           # CSV/Excel output
│   └── utils/
│       ├── logger.py               # Logging system
│       └── checkpoint.py           # Checkpoint management
├── main.py                 # CLI entry point
├── requirements.txt
└── README.md
```

## Usage

### Basic Usage

1. **Place your PDF in the input folder:**
```bash
mkdir -p input
cp your_document.pdf input/
```

2. **Run the extractor:**
```bash
python main.py --input input/your_document.pdf
```

3. **Find output in the output folder:**
```
output/your_document_metadata_20260521_150000.csv
output/your_document_metadata_20260521_150000.xlsx
```

### Advanced Usage

**Resume from checkpoint (for interrupted processing):**
```bash
python main.py --input input/large_document.pdf --resume
```

**Custom output directory:**
```bash
python main.py --input input/document.pdf --output custom_output/
```

**Custom configuration:**
```bash
python main.py --input input/document.pdf --config custom_patterns.yaml
```

**View help:**
```bash
python main.py --help
```

## Output Format

The extractor generates CSV/Excel files with the following schema:

| Column | Description |
|--------|-------------|
| `table_number` | Table identifier (e.g., "1", "5", "2.1") |
| `table_name` | Full table name/title |
| `column_name` | Column/field name |
| `data_type` | Data type (if available) |
| `field_length` | Field length (if available) |
| `description` | Column description |
| `other_notes` | Additional notes |
| `page_start` | Starting page number |
| `page_end` | Ending page number (for multi-page tables) |
| `extraction_timestamp` | When the extraction was performed |

### Example Output

```csv
table_number,table_name,column_name,data_type,field_length,description,other_notes,page_start,page_end,extraction_timestamp
1,"Data Source Load Types",Data Source,,,Data source name,,9,9,2026-05-21 15:00:00
1,"Data Source Load Types",Load Type,,,Type of load operation,,9,9,2026-05-21 15:00:00
5,"Risk Adjustment File",MemberID,character,10,The member's Medicaid ID,,12,18,2026-05-21 15:00:00
5,"Risk Adjustment File",Island,character,2,Island code,,12,18,2026-05-21 15:00:00
```

## How It Works

### 1. Table Detection
The system uses a state machine to detect table boundaries:
- **Start Markers**: `Table N: Title` patterns
- **Continuation Markers**: `(Continued on next page)`, `Table N: Title (Continued)`
- **End Markers**: Next table start, section headers, multiple blank lines

### 2. Multi-Page Handling
Tables spanning multiple pages are automatically detected and accumulated:
- Continuation markers prevent premature table finalization
- Page boundaries are transparent to the extraction logic
- Complete table is only processed when truly finished

### 3. Column Extraction
Supports multiple table formats:
- **Detailed Format**: FieldName, FieldType, FieldLength, Description, OtherNotes
- **Simple Format**: Column1, Column2, Column3
- **Auto-detection**: Automatically identifies column headers

### 4. Memory Efficiency
- Processes one page at a time (streaming)
- Only buffers current table in memory
- Suitable for PDFs with thousands of pages

### 5. Fault Tolerance
- Checkpoint system saves progress every 50 pages
- Resume capability with `--resume` flag
- Comprehensive error logging
- Graceful degradation on parsing errors

## Configuration

Edit `config/patterns.yaml` to customize:

- **Table patterns**: Regex patterns for table detection
- **Column headers**: Expected column header keywords
- **Processing settings**: Checkpoint interval, blank line tolerance
- **Output settings**: CSV columns, Excel generation

## Logging

Logs are saved to `logs/{pdf_name}_{timestamp}.log` with:
- Page-by-page processing status
- Tables found and extracted
- Warnings and errors
- Final statistics summary

## Troubleshooting

### No tables detected
- Check if your PDF has text (not scanned images)
- Review `config/patterns.yaml` and adjust table patterns
- Check logs for pattern matching details

### Missing columns
- Verify column header format in PDF
- Adjust column header patterns in config
- Check logs for parsing warnings

### Incomplete extraction
- Use `--resume` to continue from checkpoint
- Check logs for specific errors
- Verify PDF is not corrupted

### Memory issues
- System is designed for large files, but if issues occur:
  - Reduce checkpoint interval in config
  - Process in smaller batches
  - Check available disk space for logs/checkpoints

## Performance

- **Small PDFs (< 100 pages)**: < 1 minute
- **Medium PDFs (100-500 pages)**: 2-5 minutes
- **Large PDFs (500-1000 pages)**: 5-15 minutes
- **Very Large PDFs (1000+ pages)**: 15-30 minutes

Performance depends on:
- PDF complexity
- Number of tables
- Table size and format
- System resources

## Limitations

- **Text-based PDFs only**: Scanned images require OCR preprocessing
- **Structured tables**: Works best with consistently formatted tables
- **English text**: Patterns optimized for English, may need adjustment for other languages

## Future Enhancements

- OCR support for scanned PDFs
- Parallel processing for independent tables
- DDL generation from metadata
- JSON output format
- Web interface
- Batch processing multiple PDFs

## Support

For issues or questions:
1. Check logs in `logs/` directory
2. Review configuration in `config/patterns.yaml`
3. Verify PDF format and structure
4. Check this README for troubleshooting tips

## License

Proprietary - Internal Use Only
