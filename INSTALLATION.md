# Installation Guide

## Prerequisites

- Python 3.8 or higher
- pip (Python package manager)
- 100MB+ free disk space

## Step-by-Step Installation

### 1. Navigate to Project Directory

```bash
cd /Users/nareshyegireddi/extract_metadata
```

### 2. Create Virtual Environment (Recommended)

```bash
python3 -m venv venv
```

### 3. Activate Virtual Environment

**macOS/Linux:**
```bash
source venv/bin/activate
```

**Windows:**
```bash
venv\Scripts\activate
```

You should see `(venv)` in your terminal prompt.

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

This will install:
- PyMuPDF (fitz) - PDF text extraction
- pdfplumber - Backup PDF parsing
- pandas - Data manipulation
- openpyxl - Excel file generation
- pyyaml - Configuration management
- tqdm - Progress bars

### 5. Verify Installation

```bash
python verify_setup.py
```

You should see all checks pass:
```
✓ Python 3.x.x (OK)
✓ fitz
✓ pdfplumber
✓ pandas
✓ openpyxl
✓ yaml
✓ tqdm
✓ ALL CHECKS PASSED
```

## First Run

### 1. Add a PDF file

```bash
cp /path/to/your/document.pdf input/
```

### 2. Run the extractor

```bash
python main.py --input input/your_document.pdf
```

### 3. Check the output

```bash
ls -lh output/
```

You should see:
- `your_document_metadata_YYYYMMDD_HHMMSS.csv`
- `your_document_metadata_YYYYMMDD_HHMMSS.xlsx`

### 4. Review the logs

```bash
cat logs/your_document_YYYYMMDD_HHMMSS.log
```

## Troubleshooting Installation

### Issue: "command not found: python3"

**Solution:** Install Python 3.8+ from python.org or use your system's package manager.

### Issue: "pip: command not found"

**Solution:**
```bash
python3 -m ensurepip --upgrade
```

### Issue: "Permission denied" when installing packages

**Solution:** Use virtual environment (recommended) or:
```bash
pip install --user -r requirements.txt
```

### Issue: PyMuPDF installation fails

**Solution:** Install system dependencies first:

**macOS:**
```bash
brew install mupdf
```

**Ubuntu/Debian:**
```bash
sudo apt-get install libmupdf-dev
```

**Then retry:**
```bash
pip install -r requirements.txt
```

### Issue: "No module named 'fitz'"

**Solution:** PyMuPDF installs as 'fitz'. Verify:
```bash
pip list | grep -i pymupdf
```

If missing:
```bash
pip install PyMuPDF==1.23.26
```

## Updating

To update dependencies:

```bash
source venv/bin/activate  # Activate virtual environment
pip install --upgrade -r requirements.txt
```

## Uninstallation

To remove the project:

```bash
# Deactivate virtual environment if active
deactivate

# Remove the entire directory
cd ..
rm -rf /Users/nareshyegireddi/extract_metadata
```

## Next Steps

- Read `QUICKSTART.md` for basic usage
- Read `README.md` for comprehensive documentation
- Edit `config/patterns.yaml` to customize extraction patterns
- Run `python main.py --help` for all CLI options

## Support

If installation issues persist:
1. Check Python version: `python3 --version`
2. Check pip version: `pip --version`
3. Verify virtual environment is activated
4. Try installing packages one by one to identify the problematic package
