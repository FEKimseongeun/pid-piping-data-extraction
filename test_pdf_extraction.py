"""
Simple test script to verify PDF text extraction functionality
"""
import os
import sys

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pidmini.pdf import extract_pdf_to_txt

def test_extraction():
    """Test the PDF extraction with error handling"""
    print("=== PDF Text Extraction Test ===\n")

    # Test 1: Non-existent file
    print("Test 1: Non-existent file")
    try:
        extract_pdf_to_txt("nonexistent.pdf")
        print("FAILED: Should have raised FileNotFoundError")
    except FileNotFoundError as e:
        print(f"PASSED: Correctly raised FileNotFoundError: {e}\n")

    # Test 2: Empty path
    print("Test 2: Empty path")
    try:
        extract_pdf_to_txt("")
        print("FAILED: Should have raised FileNotFoundError")
    except FileNotFoundError as e:
        print(f"PASSED: Correctly raised FileNotFoundError: {e}\n")

    print("=== Basic Tests Complete ===")
    print("\nTo test with a real PDF:")
    print("1. Place a PDF file in the project directory")
    print("2. Run: python run_gui.py")
    print("3. Select the PDF using the GUI")
    print("4. Click '실행' to run the pipeline")
    print("\nThe PDF will be automatically extracted to temporary TXT files")
    print("and the pipeline will process them.")

if __name__ == "__main__":
    test_extraction()
