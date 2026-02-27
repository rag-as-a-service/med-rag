"""
Comparator Module
Pure Python logic for comparing lab values against reference ranges.
NO LLM usage here - only deterministic comparison logic.
"""
import re
from typing import Dict, Tuple, Optional
from utils import logger


class BenchmarkComparator:
    """Compares lab test values against reference ranges using pure Python logic."""
    
    # Default reference ranges for common tests (can be extended)
    DEFAULT_RANGES = {
        "Hemoglobin": {
            "male": {"min": 13.0, "max": 17.0, "unit": "g/dL"},
            "female": {"min": 12.0, "max": 15.5, "unit": "g/dL"},
            "default": {"min": 12.0, "max": 17.0, "unit": "g/dL"}
        },
        "Cholesterol": {
            "default": {"min": 0, "max": 200, "unit": "mg/dL"}
        },
        "Glucose": {
            "default": {"min": 70, "max": 100, "unit": "mg/dL"}
        },
        "Creatinine": {
            "male": {"min": 0.7, "max": 1.3, "unit": "mg/dL"},
            "female": {"min": 0.6, "max": 1.1, "unit": "mg/dL"},
            "default": {"min": 0.6, "max": 1.3, "unit": "mg/dL"}
        },
        "White Blood Cell Count": {
            "default": {"min": 4.5, "max": 11.0, "unit": "10^3/uL"}
        },
        "Platelet Count": {
            "default": {"min": 150, "max": 400, "unit": "10^3/uL"}
        },
        "TSH": {
            "default": {"min": 0.4, "max": 4.0, "unit": "mIU/L"}
        },
        "ALT": {
            "default": {"min": 7, "max": 56, "unit": "U/L"}
        },
        "AST": {
            "default": {"min": 10, "max": 40, "unit": "U/L"}
        }
    }
    
    def __init__(self, gender: str = "default"):
        """
        Initialize comparator.
        
        Args:
            gender: 'male', 'female', or 'default'
        """
        self.gender = gender.lower() if gender else "default"
    
    def compare_all(self, test_results: Dict[str, Dict]) -> Dict[str, Dict]:
        """
        Compare all test results against reference ranges.
        
        Args:
            test_results: Dictionary of test results from parser
            Format: {
                "Test Name": {
                    "value": float,
                    "unit": str,
                    "range": str
                }
            }
        
        Returns:
            Dictionary with comparison results
            Format: {
                "Test Name": {
                    "value": float,
                    "unit": str,
                    "status": "LOW" | "NORMAL" | "HIGH",
                    "reference_range": str
                }
            }
        """
        logger.info(f"Comparing {len(test_results)} test results")
        
        comparison_results = {}
        
        for test_name, test_data in test_results.items():
            try:
                result = self.compare_single(
                    test_name,
                    test_data["value"],
                    test_data.get("range", "")
                )
                
                comparison_results[test_name] = {
                    "value": test_data["value"],
                    "unit": test_data.get("unit", ""),
                    "status": result["status"],
                    "reference_range": result["reference_range"]
                }
                
            except Exception as e:
                logger.error(f"Error comparing {test_name}: {str(e)}")
                comparison_results[test_name] = {
                    "value": test_data["value"],
                    "unit": test_data.get("unit", ""),
                    "status": "UNKNOWN",
                    "reference_range": test_data.get("range", "")
                }
        
        return comparison_results
    
    def compare_single(self, test_name: str, value: float, range_str: str = "") -> Dict:
        """
        Compare a single test value against reference range.
        
        Args:
            test_name: Name of the test
            value: Test value
            range_str: Reference range string (e.g., "13.0-17.0")
        
        Returns:
            Dictionary with status and reference range
        """
        # First, try to parse the provided range string
        min_val, max_val = self._parse_range(range_str)
        
        # If parsing failed, use default ranges
        if min_val is None or max_val is None:
            min_val, max_val = self._get_default_range(test_name)
        
        # If still no range available, return UNKNOWN
        if min_val is None or max_val is None:
            return {
                "status": "UNKNOWN",
                "reference_range": range_str if range_str else "Not available"
            }
        
        # Perform comparison
        status = self._determine_status(value, min_val, max_val)
        
        return {
            "status": status,
            "reference_range": f"{min_val}-{max_val}"
        }
    
    def _parse_range(self, range_str: str) -> Tuple[Optional[float], Optional[float]]:
        """
        Parse reference range string to extract min and max values.
        
        Args:
            range_str: Range string like "13.0-17.0" or "13 - 17"
        
        Returns:
            Tuple of (min_value, max_value) or (None, None) if parsing fails
        """
        if not range_str:
            return None, None
        
        # Clean the string
        range_str = range_str.strip()
        
        # Try various patterns
        patterns = [
            r'(\d+\.?\d*)\s*-\s*(\d+\.?\d*)',  # "13.0-17.0" or "13 - 17"
            r'(\d+\.?\d*)\s+to\s+(\d+\.?\d*)',  # "13.0 to 17.0"
            r'(\d+\.?\d*)\s*–\s*(\d+\.?\d*)',  # with en-dash
        ]
        
        for pattern in patterns:
            match = re.search(pattern, range_str)
            if match:
                try:
                    min_val = float(match.group(1))
                    max_val = float(match.group(2))
                    return min_val, max_val
                except ValueError:
                    continue
        
        return None, None
    
    def _get_default_range(self, test_name: str) -> Tuple[Optional[float], Optional[float]]:
        """
        Get default reference range for a test.
        
        Args:
            test_name: Name of the test
        
        Returns:
            Tuple of (min_value, max_value) or (None, None) if not found
        """
        if test_name not in self.DEFAULT_RANGES:
            return None, None
        
        test_ranges = self.DEFAULT_RANGES[test_name]
        
        # Try gender-specific range first, then default
        if self.gender in test_ranges:
            range_data = test_ranges[self.gender]
        else:
            range_data = test_ranges.get("default", {})
        
        return range_data.get("min"), range_data.get("max")
    
    def _determine_status(self, value: float, min_val: float, max_val: float) -> str:
        """
        Determine if a value is LOW, NORMAL, or HIGH.
        
        Args:
            value: Test value
            min_val: Minimum reference value
            max_val: Maximum reference value
        
        Returns:
            "LOW", "NORMAL", or "HIGH"
        """
        if value < min_val:
            return "LOW"
        elif value > max_val:
            return "HIGH"
        else:
            return "NORMAL"
    
    def get_abnormal_tests(self, comparison_results: Dict[str, Dict]) -> Dict[str, Dict]:
        """
        Filter and return only abnormal test results.
        
        Args:
            comparison_results: Results from compare_all()
        
        Returns:
            Dictionary containing only LOW or HIGH results
        """
        abnormal = {}
        
        for test_name, result in comparison_results.items():
            if result["status"] in ["LOW", "HIGH"]:
                abnormal[test_name] = result
        
        logger.info(f"Found {len(abnormal)} abnormal test results")
        return abnormal
