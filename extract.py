import json
import sys

from dotenv import load_dotenv
from groq import Groq
from pypdf import PdfReader

load_dotenv()
client = Groq()

PROMPT = """Du liest den Text einer deutschen Rechnung.
Gib NUR ein JSON-Objekt mit genau diesen Feldern zurück:

invoice_number, invoice_type, issue_date, due_date,
seller_name, seller_vat_id, seller_tax_number, buyer_name,
currency, net_total, tax_total, grand_total, amount_due, iban

Regeln:
- Daten im Format JJJJ-MM-TT, z. B. 2026-03-05
- Beträge als Zahl mit Punkt, z. B. 529.87
- invoice_type: der dreistellige Code, z. B. 380
- Wenn ein Feld nicht in der Rechnung steht: null
- Nichts erfinden.

Rechnungstext:
"""


def read_pdf(path):
    reader = PdfReader(path)
    return "\n".join(page.extract_text() for page in reader.pages)


def extract(pdf_path):
    text = read_pdf(pdf_path)
    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[{"role": "user", "content": PROMPT + text}],
        response_format={"type": "json_object"},
        temperature=0,
    )
    return json.loads(response.choices[0].message.content)


if __name__ == "__main__":
    result = extract(sys.argv[1])
    print(json.dumps(result, indent=2, ensure_ascii=False))