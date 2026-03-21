import fitz # PyMuPDF
import sys

def analyze_pdf(filepath):
    print(f"Opening PDF: {filepath}...\n---")
    try:
        doc = fitz.open(filepath)
        print(f"Total Pages: {doc.page_count}")
        print(f"Metadata: {doc.metadata}")
        
        # Extract first page text as an example
        first_page = doc.load_page(0)
        text = first_page.get_text()
        print("\n--- FIRST PAGE PREVIEW ---\n")
        print(text[:1000])
        print("\n--------------------------")
        doc.close()
    except Exception as e:
        print(f"Error reading PDF: {e}")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        analyze_pdf(sys.argv[1])
    else:
        print("Provide path to PDF")
