import fitz
from pathlib import Path
from typing import Generator, Tuple


class PDFReader:
    def __init__(self, pdf_path: str):
        self.pdf_path = Path(pdf_path)
        if not self.pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        
        self.doc = None
        self.total_pages = 0
        self._open_document()
    
    def _open_document(self):
        try:
            self.doc = fitz.open(str(self.pdf_path))
            self.total_pages = len(self.doc)
        except Exception as e:
            raise Exception(f"Failed to open PDF: {e}")
    
    def extract_page_text(self, page_num: int) -> str:
        if page_num < 0 or page_num >= self.total_pages:
            raise ValueError(f"Invalid page number: {page_num}")
        
        try:
            page = self.doc[page_num]
            text = page.get_text("text")
            return text
        except Exception as e:
            raise Exception(f"Failed to extract text from page {page_num}: {e}")
    
    def iter_pages(self, start_page: int = 0) -> Generator[Tuple[int, str], None, None]:
        for page_num in range(start_page, self.total_pages):
            try:
                text = self.extract_page_text(page_num)
                yield page_num, text
            except Exception as e:
                print(f"Warning: Error reading page {page_num}: {e}")
                yield page_num, ""
    
    def close(self):
        if self.doc:
            self.doc.close()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
    
    def get_page_count(self) -> int:
        return self.total_pages
