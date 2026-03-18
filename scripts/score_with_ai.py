import os
import json
import fitz
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=GEMINI_API_KEY)

def extract_pdf_text(filepath):
    try:
        doc = fitz.open(filepath)
        text = ""
        for i in range(doc.page_count):
            text += doc.load_page(i).get_text() + "\n"
        doc.close()
        return text
    except Exception as e:
        return ""

def score_opportunity(title, description, pdf_text):
    print("Sending to Gemini (gemini-2.5-pro) for scoring...")
    
    prompt = f"""You are a senior Business Development (BD) Manager for an IT Government Contracting firm.
Your company specializes in NAICS 541511, 541512, 541519, and 541330.
Capabilities: Custom Software Development, AI/Machine Learning, Data Analytics, Cybersecurity, Cloud Infrastructure, and Systems Engineering.

Analyze the following Government Opportunity based on its Title, Summary, and Full Statement of Work (SOW).
Give a final recommendation of GO or NO-GO based on whether it matches our IT/Dev/Data capabilities.

OPPORTUNITY TITLE: {title}
SUMMARY DESCRIPTION: {description}
SOW / REQUIREMENTS (from PDF): {pdf_text[:15000]}

Provide your response in EXACTLY this JSON format (no markdown blocks, just raw JSON):
{{
  "recommendation": "GO",
  "win_probability": "High",
  "reason": "Short 2 sentence explanation of why",
  "risks": ["Risk 1", "Risk 2"],
  "missing_capabilities": ["Missing 1"]
}}
"""

    try:
        model = genai.GenerativeModel('gemini-2.5-pro')
        response = model.generate_content(prompt)
        raw_text = response.text.strip()
        
        # Clean up JSON formatting
        if raw_text.startswith("```json"):
            raw_text = raw_text[7:-3].strip()
        elif raw_text.startswith("```"):
            raw_text = raw_text[3:-3].strip()
            
        result = json.loads(raw_text)
        return result
    except Exception as e:
        print(f"Error calling Gemini: {e}")
        return None

if __name__ == "__main__":
    pdf_path = "downloads/CORHQ-26-Q-0073 Updated.pdf"
    title = "RFI for FDIC's Budget Formulation Tool"
    desc = "The FDIC is issuing this Request for Information (RFI) to understand market capabilities for a commercial off-the-shelf (COTS) or custom Budget Formulation Tool."
    
    pdf_text = extract_pdf_text(pdf_path)
    result = score_opportunity(title, desc, pdf_text)
    
    print("\n================ AI SCORING RESULT ================\n")
    print(json.dumps(result, indent=2))
