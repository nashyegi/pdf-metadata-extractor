# Quick Start Guide

## Setup (One-time)

```bash
# Navigate to project
cd /Users/nareshyegireddi/extract_metadata

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## Usage

### 1. Add your PDF
```bash
cp /path/to/your/document.pdf input/
```

### 2. Run extraction
```bash
python main.py --input input/your_document.pdf
```

### 3. Get results
```
✓ CSV:   output/your_document_metadata_YYYYMMDD_HHMMSS.csv
✓ Excel: output/your_document_metadata_YYYYMMDD_HHMMSS.xlsx
✓ Logs:  logs/your_document_YYYYMMDD_HHMMSS.log
```

## Output Example

Open the CSV/Excel file and filter by `table_name` to see all columns for a specific table.

| table_number | table_name | column_name | data_type | description |
|--------------|------------|-------------|-----------|-------------|
| 5 | Risk Adjustment File | MemberID | character | The member's Medicaid ID |
| 5 | Risk Adjustment File | Island | character | Island code |

## Resume Interrupted Processing

```bash
python main.py --input input/large_file.pdf --resume
```

## Troubleshooting

**No output?** Check `logs/` for errors.

**Wrong tables?** Edit `config/patterns.yaml` to adjust detection patterns.

**Need help?** See full README.md
