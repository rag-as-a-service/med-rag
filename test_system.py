"""
Test Script
Quick test to verify the system is working correctly.
"""
import json
from parser import LabReportParser
from comparator import BenchmarkComparator
from utils import logger


def test_parser():
    """Test the PDF parser with a sample file."""
    print("\n" + "="*80)
    print("TESTING PDF PARSER")
    print("="*80)
    
    # Note: This requires a PDF file. Create one from sample_lab_report.txt
    pdf_path = "sample_lab_report.pdf"
    
    try:
        parser = LabReportParser()
        results = parser.parse_pdf(pdf_path)
        
        print(f"\n✅ Successfully parsed {len(results)} tests:")
        for test_name, data in results.items():
            print(f"  - {test_name}: {data['value']} {data['unit']} (Range: {data['range']})")
        
        return results
    except FileNotFoundError:
        print(f"\n❌ PDF file not found: {pdf_path}")
        print("Please create a PDF from sample_lab_report.txt and save it as sample_lab_report.pdf")
        return None
    except Exception as e:
        print(f"\n❌ Parser error: {str(e)}")
        return None


def test_comparator(test_results):
    """Test the benchmark comparator."""
    if not test_results:
        return
    
    print("\n" + "="*80)
    print("TESTING BENCHMARK COMPARATOR")
    print("="*80)
    
    comparator = BenchmarkComparator(gender="male")
    comparison = comparator.compare_all(test_results)
    
    print(f"\n✅ Compared {len(comparison)} tests:")
    for test_name, result in comparison.items():
        status_emoji = "🔴" if result["status"] in ["LOW", "HIGH"] else "🟢"
        print(f"  {status_emoji} {test_name}: {result['value']} {result['unit']} - {result['status']}")
    
    abnormal = comparator.get_abnormal_tests(comparison)
    print(f"\n⚠️  Found {len(abnormal)} abnormal results")
    
    return comparison


def test_vector_store():
    """Test if vector store exists."""
    print("\n" + "="*80)
    print("TESTING VECTOR STORE")
    print("="*80)
    
    from pathlib import Path
    from utils import get_vector_store_path
    
    vector_store_path = get_vector_store_path()
    
    if vector_store_path.exists():
        print(f"✅ Vector store found at: {vector_store_path}")
        files = list(vector_store_path.glob("*"))
        print(f"   Contains {len(files)} files")
        return True
    else:
        print(f"❌ Vector store not found at: {vector_store_path}")
        print("   Please run: python ingest_medical_knowledge.py")
        return False


def main():
    """Run all tests."""
    print("\n" + "="*80)
    print("LAB REPORT INTELLIGENCE AGENT - SYSTEM TEST")
    print("="*80)
    
    # Test 1: Vector Store
    vector_store_ready = test_vector_store()
    
    # Test 2: Parser
    test_results = test_parser()
    
    # Test 3: Comparator
    if test_results:
        test_comparator(test_results)
    
    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    
    if vector_store_ready and test_results:
        print("✅ All core components are working!")
        print("\nNext steps:")
        print("1. Make sure you have a PDF file to test")
        print("2. Set GEMINI_API_KEY in .env file")
        print("3. Start the API: python app.py")
        print("4. Test the API endpoint: POST /analyze")
    else:
        print("⚠️  Some components need attention:")
        if not vector_store_ready:
            print("  - Run: python ingest_medical_knowledge.py")
        if not test_results:
            print("  - Create a PDF from sample_lab_report.txt")
    
    print("="*80 + "\n")


if __name__ == "__main__":
    main()
