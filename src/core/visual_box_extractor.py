"""
Visual Box-Based Table Extractor
Treats PDF tables like a scanner - detects table borders/lines as boxes and extracts text from each cell.
This mimics how a human would visually read and extract table data.
"""

import fitz
import pandas as pd
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
import re


@dataclass
class CellBox:
    """Represents a table cell with its bounding box and text content"""
    x0: float
    y0: float
    x1: float
    y1: float
    text: str
    row_idx: int = -1
    col_idx: int = -1
    
    @property
    def width(self) -> float:
        return self.x1 - self.x0
    
    @property
    def height(self) -> float:
        return self.y1 - self.y0
    
    @property
    def center_x(self) -> float:
        return (self.x0 + self.x1) / 2
    
    @property
    def center_y(self) -> float:
        return (self.y0 + self.y1) / 2


class VisualBoxExtractor:
    """
    Extract tables by detecting visual boxes/cells using PDF drawing paths (lines/rectangles).
    This approach treats the PDF like an optical scanner.
    """
    
    def __init__(self, logger):
        self.logger = logger
        self.row_tolerance = 3.0  # Pixels tolerance for same row
        self.col_tolerance = 3.0  # Pixels tolerance for same column
        
    def extract_table_from_page(self, page: fitz.Page, table_name: str = "") -> Optional[pd.DataFrame]:
        """
        Extract table from page using visual box detection.
        
        Args:
            page: PyMuPDF page object
            table_name: Optional table name for logging
            
        Returns:
            DataFrame with extracted table data
        """
        # Method 1: Use PyMuPDF's built-in table finder (uses visual lines)
        tabs = page.find_tables(
            vertical_strategy="lines",
            horizontal_strategy="lines",
            snap_tolerance=5.0,
            join_tolerance=5.0
        )
        
        if tabs.tables:
            # Use the first/largest table
            table = tabs.tables[0]
            
            # Extract as DataFrame
            df = table.to_pandas()
            
            # Clean up the data
            df = self._clean_table_dataframe(df)
            
            return df
        
        # Method 2: Fallback to coordinate-based extraction
        return self._extract_by_coordinates(page)
    
    def _clean_table_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean up extracted table DataFrame"""
        if df.empty:
            return df
        
        # Clean column names - remove newlines
        df.columns = [self._clean_text(str(col)) for col in df.columns]
        
        # Clean all cell values
        for col in df.columns:
            df[col] = df[col].apply(lambda x: self._clean_text(str(x)) if pd.notna(x) else "")
        
        # Remove empty rows
        df = df[df.apply(lambda row: any(str(val).strip() for val in row), axis=1)]
        
        # Reset index
        df = df.reset_index(drop=True)
        
        return df
    
    def _clean_text(self, text: str) -> str:
        """Clean text by removing newlines and extra spaces"""
        if not text or text == 'nan':
            return ""
        
        # Remove newlines but preserve spaces
        cleaned = text.replace('\n', '').replace('\r', '')
        
        # Remove extra spaces
        cleaned = re.sub(r'\s+', ' ', cleaned).strip()
        
        return cleaned
    
    def _extract_by_coordinates(self, page: fitz.Page) -> Optional[pd.DataFrame]:
        """
        Fallback method: Extract table by analyzing text coordinates.
        Groups text into cells based on spatial proximity.
        """
        # Get all text with coordinates
        words = page.get_text("words")  # (x0, y0, x1, y1, "word", block_no, line_no, word_no)
        
        if not words:
            return None
        
        # Group words into cells based on proximity
        cells = self._group_words_into_cells(words)
        
        if not cells:
            return None
        
        # Organize cells into rows and columns
        table_data = self._organize_cells_into_table(cells)
        
        if not table_data:
            return None
        
        # Convert to DataFrame
        df = pd.DataFrame(table_data)
        
        return df
    
    def _group_words_into_cells(self, words: List[Tuple]) -> List[CellBox]:
        """Group words that are close together into cells"""
        if not words:
            return []
        
        cells = []
        
        # Sort words by position (top to bottom, left to right)
        sorted_words = sorted(words, key=lambda w: (w[1], w[0]))
        
        # Group words into cells
        current_cell_words = [sorted_words[0]]
        current_bbox = list(sorted_words[0][:4])
        
        for word in sorted_words[1:]:
            word_bbox = word[:4]
            word_text = word[4]
            
            # Check if this word is close to current cell
            if (abs(word_bbox[1] - current_bbox[1]) < self.row_tolerance and
                word_bbox[0] - current_bbox[2] < 50):  # Same row, close horizontally
                # Add to current cell
                current_cell_words.append(word)
                # Expand bounding box
                current_bbox[2] = max(current_bbox[2], word_bbox[2])
                current_bbox[3] = max(current_bbox[3], word_bbox[3])
            else:
                # Create cell from current words
                if current_cell_words:
                    cell_text = " ".join([w[4] for w in current_cell_words])
                    cells.append(CellBox(
                        x0=current_bbox[0],
                        y0=current_bbox[1],
                        x1=current_bbox[2],
                        y1=current_bbox[3],
                        text=cell_text
                    ))
                
                # Start new cell
                current_cell_words = [word]
                current_bbox = list(word_bbox)
        
        # Add last cell
        if current_cell_words:
            cell_text = " ".join([w[4] for w in current_cell_words])
            cells.append(CellBox(
                x0=current_bbox[0],
                y0=current_bbox[1],
                x1=current_bbox[2],
                y1=current_bbox[3],
                text=cell_text
            ))
        
        return cells
    
    def _organize_cells_into_table(self, cells: List[CellBox]) -> List[Dict]:
        """Organize cells into table rows and columns"""
        if not cells:
            return []
        
        # Group cells by row (Y-coordinate)
        rows = {}
        for cell in cells:
            row_key = round(cell.y0 / self.row_tolerance) * self.row_tolerance
            if row_key not in rows:
                rows[row_key] = []
            rows[row_key].append(cell)
        
        # Sort rows by Y-coordinate
        sorted_rows = sorted(rows.items(), key=lambda x: x[0])
        
        # For each row, sort cells by X-coordinate
        table_data = []
        for row_y, row_cells in sorted_rows:
            row_cells.sort(key=lambda c: c.x0)
            row_dict = {f"col_{i}": cell.text for i, cell in enumerate(row_cells)}
            table_data.append(row_dict)
        
        return table_data


class MultiPageTableExtractor:
    """
    Handles tables that span multiple pages by stitching them together.
    """
    
    def __init__(self, logger):
        self.logger = logger
        self.extractor = VisualBoxExtractor(logger)
        
    def extract_table_across_pages(self, doc: fitz.Document, start_page: int, 
                                   table_name: str) -> pd.DataFrame:
        """
        Extract a table that may span multiple pages.
        
        Args:
            doc: PyMuPDF document
            start_page: Page number where table starts
            table_name: Name of the table
            
        Returns:
            Combined DataFrame with all table data
        """
        all_dataframes = []
        
        # Extract from start page
        page = doc[start_page]
        df = self.extractor.extract_table_from_page(page, table_name)
        
        if df is not None and not df.empty:
            all_dataframes.append(df)
        
        # Check subsequent pages for continuation
        current_page = start_page + 1
        while current_page < len(doc):
            page = doc[current_page]
            page_text = page.get_text()
            
            # Check if this page continues the table
            if "Continued on next page" in page_text or f"Table" in page_text:
                df = self.extractor.extract_table_from_page(page, table_name)
                if df is not None and not df.empty:
                    all_dataframes.append(df)
                    current_page += 1
                else:
                    break
            else:
                break
        
        # Combine all dataframes
        if all_dataframes:
            combined_df = pd.concat(all_dataframes, ignore_index=True)
            return combined_df
        
        return pd.DataFrame()
