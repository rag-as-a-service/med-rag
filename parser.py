"""
PDF Parser Module
Extracts structured lab test data from PDF reports using PDFPlumber.
"""
import pdfplumber
import re
from typing import Dict, List, Optional
from utils import logger


class LabReportParser:
    """Parser for extracting structured lab test data from PDF reports."""
    
    def __init__(self):
        self.test_patterns = [
            # Common patterns for lab test names
            r'(?i)(hemoglobin|hgb|hb)\s*:?\s*(\d+\.?\d*)\s*([a-zA-Z/]+)?\s*(?:ref|range)?:?\s*(\d+\.?\d*\s*-\s*\d+\.?\d*)?',
            r'(?i)(cholesterol|chol)\s*:?\s*(\d+\.?\d*)\s*([a-zA-Z/]+)?\s*(?:ref|range)?:?\s*(\d+\.?\d*\s*-\s*\d+\.?\d*)?',
            r'(?i)(glucose|glu)\s*:?\s*(\d+\.?\d*)\s*([a-zA-Z/]+)?\s*(?:ref|range)?:?\s*(\d+\.?\d*\s*-\s*\d+\.?\d*)?',
            r'(?i)(creatinine|creat)\s*:?\s*(\d+\.?\d*)\s*([a-zA-Z/]+)?\s*(?:ref|range)?:?\s*(\d+\.?\d*\s*-\s*\d+\.?\d*)?',
        ]
    
    def parse_pdf(self, pdf_path: str) -> Dict[str, Dict[str, any]]:
        """
        Parse a lab report PDF and extract structured test data.
        
        Args:
            pdf_path: Path to the PDF file
            
        Returns:
            Dictionary with test names as keys and test details as values
            Format: {
                "Test Name": {
                    "value": float,
                    "unit": str,
                    "range": str
                }
            }
        """
        logger.info(f"Parsing PDF: {pdf_path}")
        
        try:
            extracted_tests = {}
            
            with pdfplumber.open(pdf_path) as pdf:
                # Extract text from all pages
                text = ""
                for page in pdf.pages:
                    text += page.extract_text() + "\n"
                    
                    # Try to extract tables if present
                    tables = page.extract_tables()
                    if tables:
                        for table in tables:
                            extracted_from_table = self._parse_table(table)
                            extracted_tests.update(extracted_from_table)
                
                # Parse text for additional test results
                extracted_from_text = self._parse_text(text)
                extracted_tests.update(extracted_from_text)
            
            logger.info(f"Extracted {len(extracted_tests)} tests from PDF")
            return extracted_tests
            
        except Exception as e:
            logger.error(f"Error parsing PDF: {str(e)}")
            raise
    
    def _parse_table(self, table: List[List[str]]) -> Dict[str, Dict]:
        """Parse a table extracted from PDF."""
        extracted = {}
        
        if not table or len(table) < 2:
            return extracted
        
        # Find header row indices
        header = table[0] if table[0] else []
        header_lower = [str(h).lower() if h else "" for h in header]
        
        # Find column indices
        test_col = self._find_column_index(header_lower, ['test', 'name', 'parameter'])
        value_col = self._find_column_index(header_lower, ['value', 'result'])
        unit_col = self._find_column_index(header_lower, ['unit', 'units'])
        range_col = self._find_column_index(header_lower, ['range', 'reference', 'ref', 'normal'])
        
        # Parse rows
        for row in table[1:]:
            if not row or len(row) < 2:
                continue
            
            try:
                test_name = self._clean_text(row[test_col]) if test_col is not None else None
                value_str = self._clean_text(row[value_col]) if value_col is not None else None
                unit = self._clean_text(row[unit_col]) if unit_col is not None else ""
                ref_range = self._clean_text(row[range_col]) if range_col is not None else ""
                
                if test_name and value_str:
                    # Try to extract numeric value
                    value = self._extract_numeric(value_str)
                    if value is not None:
                        extracted[test_name] = {
                            "value": value,
                            "unit": unit,
                            "range": ref_range
                        }
            except Exception as e:
                logger.warning(f"Error parsing table row: {str(e)}")
                continue
        
        return extracted
    
    def _parse_text(self, text: str) -> Dict[str, Dict]:
        """Parse unstructured text for lab test results."""
        extracted = {}
        
        # Split into lines for better parsing
        lines = text.split('\n')
        
        for line in lines:
            # Try each pattern
            for pattern in self.test_patterns:
                matches = re.finditer(pattern, line)
                for match in matches:
                    groups = match.groups()
                    if len(groups) >= 2:
                        test_name = self._normalize_test_name(groups[0])
                        value = self._extract_numeric(groups[1])
                        unit = groups[2] if len(groups) > 2 and groups[2] else ""
                        ref_range = groups[3] if len(groups) > 3 and groups[3] else ""
                        
                        if value is not None:
                            extracted[test_name] = {
                                "value": value,
                                "unit": unit.strip(),
                                "range": ref_range.strip()
                            }
        
        return extracted
    
    def _find_column_index(self, header: List[str], keywords: List[str]) -> Optional[int]:
        """Find column index by matching keywords."""
        for i, col in enumerate(header):
            for keyword in keywords:
                if keyword in col:
                    return i
        return None
    
    def _clean_text(self, text: any) -> str:
        """Clean and normalize text."""
        if text is None:
            return ""
        return str(text).strip()
    
    def _extract_numeric(self, text: str) -> Optional[float]:
        """Extract numeric value from text."""
        if not text:
            return None
        
        # Remove common non-numeric characters but keep decimal points and minus
        cleaned = re.sub(r'[^\d\.-]', '', str(text))
        
        try:
            return float(cleaned)
        except ValueError:
            return None
    
    def _normalize_test_name(self, name: str) -> str:
        """Normalize test name to standard format."""
        name = name.strip().lower()
        
        # Mapping of common abbreviations to full names
        mappings = {
            'hgb': 'Hemoglobin',
            'hb': 'Hemoglobin',
            'hemoglobin': 'Hemoglobin',
            'chol': 'Cholesterol',
            'cholesterol': 'Cholesterol',
            'glu': 'Glucose',
            'glucose': 'Glucose',
            'creat': 'Creatinine',
            'creatinine': 'Creatinine',
        }
        
        return mappings.get(name, name.title())
