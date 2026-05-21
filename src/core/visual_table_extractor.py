"""
Visual Table Extractor - Uses coordinate-based extraction to preserve table structure.
This approach analyzes text positions and bounding boxes to reconstruct tables visually,
similar to how a human would read the table.
"""

import fitz
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
import re


@dataclass
class TextCell:
    """Represents a text cell with its position"""
    text: str
    x0: float
    y0: float
    x1: float
    y1: float
    
    @property
    def x_center(self) -> float:
        return (self.x0 + self.x1) / 2
    
    @property
    def y_center(self) -> float:
        return (self.y0 + self.y1) / 2


class VisualTableExtractor:
    """Extract tables using visual/coordinate-based approach"""
    
    def __init__(self, logger):
        self.logger = logger
        self.y_tolerance = 5.0  # Tolerance for grouping cells in same row
        self.min_column_gap = 20.0  # Minimum gap to consider separate columns
        
    def extract_table_from_page(self, page: fitz.Page, table_name: str) -> Optional[List[Dict]]:
        """
        Extract a table from a page using visual coordinates.
        
        Args:
            page: PyMuPDF page object
            table_name: Name of the table to extract
            
        Returns:
            List of dictionaries representing table rows
        """
        # Get all text with coordinates
        cells = self._extract_text_cells(page)
        
        if not cells:
            return None
        
        # Group cells into rows based on Y-coordinate
        rows = self._group_into_rows(cells)
        
        # Identify column boundaries
        column_boundaries = self._identify_columns(cells)
        
        # Reconstruct table structure
        table_data = self._reconstruct_table(rows, column_boundaries)
        
        return table_data
    
    def _extract_text_cells(self, page: fitz.Page) -> List[TextCell]:
        """Extract all text cells with their coordinates"""
        cells = []
        
        # Get text with detailed positioning
        blocks = page.get_text("dict")["blocks"]
        
        for block in blocks:
            if "lines" in block:
                for line in block["lines"]:
                    for span in line["spans"]:
                        text = span["text"].strip()
                        if text:
                            bbox = span["bbox"]
                            cells.append(TextCell(
                                text=text,
                                x0=bbox[0],
                                y0=bbox[1],
                                x1=bbox[2],
                                y1=bbox[3]
                            ))
        
        return cells
    
    def _group_into_rows(self, cells: List[TextCell]) -> List[List[TextCell]]:
        """Group cells into rows based on Y-coordinate"""
        if not cells:
            return []
        
        # Sort by Y position
        sorted_cells = sorted(cells, key=lambda c: c.y0)
        
        rows = []
        current_row = [sorted_cells[0]]
        current_y = sorted_cells[0].y0
        
        for cell in sorted_cells[1:]:
            # Check if this cell is on the same row
            if abs(cell.y0 - current_y) <= self.y_tolerance:
                current_row.append(cell)
            else:
                # Start new row
                # Sort current row by X position
                current_row.sort(key=lambda c: c.x0)
                rows.append(current_row)
                current_row = [cell]
                current_y = cell.y0
        
        # Add last row
        if current_row:
            current_row.sort(key=lambda c: c.x0)
            rows.append(current_row)
        
        return rows
    
    def _identify_columns(self, cells: List[TextCell]) -> List[float]:
        """Identify column boundaries by analyzing X-coordinates"""
        if not cells:
            return []
        
        # Collect all X-start positions
        x_positions = sorted(set(cell.x0 for cell in cells))
        
        # Find clusters of X positions (column starts)
        columns = []
        if x_positions:
            current_cluster = [x_positions[0]]
            
            for x in x_positions[1:]:
                if x - current_cluster[-1] < self.min_column_gap:
                    current_cluster.append(x)
                else:
                    # New column
                    columns.append(sum(current_cluster) / len(current_cluster))
                    current_cluster = [x]
            
            # Add last cluster
            if current_cluster:
                columns.append(sum(current_cluster) / len(current_cluster))
        
        return sorted(columns)
    
    def _reconstruct_table(self, rows: List[List[TextCell]], column_boundaries: List[float]) -> List[Dict]:
        """Reconstruct table structure from rows and columns"""
        if not rows or not column_boundaries:
            return []
        
        table_data = []
        
        # Assume first row is header
        if len(rows) > 0:
            header_row = rows[0]
            headers = self._assign_cells_to_columns(header_row, column_boundaries)
            
            # Process data rows
            for row_cells in rows[1:]:
                row_data = self._assign_cells_to_columns(row_cells, column_boundaries)
                
                # Create dictionary mapping headers to values
                row_dict = {}
                for i, header in enumerate(headers):
                    value = row_data[i] if i < len(row_data) else ""
                    row_dict[header] = value
                
                table_data.append(row_dict)
        
        return table_data
    
    def _assign_cells_to_columns(self, cells: List[TextCell], column_boundaries: List[float]) -> List[str]:
        """Assign cells to columns based on their X-position"""
        # Create column slots
        column_values = [""] * len(column_boundaries)
        
        for cell in cells:
            # Find which column this cell belongs to
            col_idx = self._find_column_index(cell.x_center, column_boundaries)
            
            if col_idx < len(column_values):
                # Append to existing text in this column (handles multi-line cells)
                if column_values[col_idx]:
                    column_values[col_idx] += " " + cell.text
                else:
                    column_values[col_idx] = cell.text
        
        return column_values
    
    def _find_column_index(self, x_pos: float, column_boundaries: List[float]) -> int:
        """Find which column a given X position belongs to"""
        for i, boundary in enumerate(column_boundaries):
            if x_pos < boundary + self.min_column_gap:
                return i
        return len(column_boundaries) - 1
