import sys

import fitz  # PyMuPDF


def inspect_pdf(filepath):
    print(f"Opening PDF: {filepath}...\n---")
    try:
        doc = fitz.open(filepath)
        print(f"Total Pages: {doc.page_count}")
        print(f"Metadata: {doc.metadata}")

        first_page = doc.load_page(0)
        text = first_page.get_text()
        print("\n--- FIRST PAGE PREVIEW ---\n")
        print(text[:1000])
        print("\n--------------------------")
        doc.close()
    except Exception as exc:
        print(f"Error reading PDF: {exc}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        inspect_pdf(sys.argv[1])
    else:
        print("Provide path to PDF")
