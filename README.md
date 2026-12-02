# E-Rechnung Extraktor

Extract structured data from German invoices with an LLM, and **measure how reliable it really is**.

The app reads a PDF invoice, asks an LLM to return the key fields (invoice number, dates, seller, buyer, amounts, IBAN …) as JSON, and compares the result automatically with the correct values.

> **Status:** work in progress. Steps 1–4 are built; full evaluation results and the web app are coming next.

---

## Why this project

Since 2025, businesses in Germany must be able to receive electronic invoices (XRechnung, ZUGFeRD). Many invoices still arrive as plain PDFs, so companies use AI to read them, but extraction errors are a real risk. This project focuses on the part that is often skipped: **evaluation**. How often is the LLM right, where does it fail, and why?

## The data: official ZUGFeRD sample invoices

[ZUGFeRD](https://www.ferd-net.de/) e-invoices are hybrid files: a **PDF** for humans with an embedded **XML** for machines. The official ZUGFeRD info package contains sample invoices where both are available.

This gives a free, reliable evaluation setup:

- **PDF** → the input the app reads, like a human would
- **XML** → the answer key with the correct values

I use the 25 samples of the **EN16931** profile (normal invoices, credit notes, corrections, insurance, rent, discounts, tax-free deliveries …).

The sample files are **not included** in this repository. Download the ZUGFeRD info package from [ferd-net.de](https://www.ferd-net.de/) and use the folder `Beispiele/3. EN16931`.

## How it works

```
PDF ──► pypdf (text) ──► LLM via Groq (JSON) ──► compare with XML ──► accuracy per field
```

| Step | Script | What it does |
|---|---|---|
| 1 | `build_ground_truth.py` | Reads all XML files and saves the correct values in `data/ground_truth.csv` |
| 2 | `read_pdf.py` | Shows the text that is extracted from a PDF |
| 3 | `extract.py` | Sends the PDF text to an LLM (`openai/gpt-oss-20b` on Groq) and returns 14 fields as JSON |
| 4 | `run_extraction.py`, `evaluate.py` | Runs step 3 on all invoices and compares every field with the answer key |

### Evaluation categories

Each field of each invoice gets one of four results:

| Result | Meaning |
|---|---|
| `correct` | Right value, or correctly reported as "not on the invoice" |
| `wrong` | A different value than in the answer key |
| `missed` | The value exists, but the LLM returned nothing |
| `extra` | The answer key is empty, but the LLM found a value. These are checked by hand, because sometimes the LLM is right (see below) |

Numbers are compared after normalising the German format (`529,87` = `529.87`); text is compared without case and extra spaces.

## First findings

Looking at the data before and during the first tests already showed some interesting cases:

- **The answer key is not always complete.** In invoice E05 the XML has no due date, but the PDF says "netto bis 05.04.2026". The LLM correctly returned `2026-04-05`, which a naive comparison would count as an error. That is why `extra` is its own category.
- **Grand total ≠ amount due.** Several invoices include prepayments, so the amount to pay differs from the grand total (e.g. E04: 18,310.63 € total, but only 502.63 € due; E07: negative amount due). A good test of whether the model picks the right number.
- **Whose IBAN?** In E24 the payment method is SEPA direct debit, so the IBAN on the invoice belongs to the **buyer**, not the seller. Returning it as the payment account would be a real error.
- **Two tax numbers.** Sellers can have a German *Steuernummer* and a VAT ID (*USt-IdNr.*) in the same XML tag; only an attribute (`schemeID="FC"` / `"VA"`) tells them apart.
- **Distractor dates.** The PDF text contains several dates (order date, visualisation date, discount deadline). The model has to choose the invoice date.

## Project structure

```
e-rechnung-extraktor/
├── build_ground_truth.py   # step 1: answer key from XML
├── read_pdf.py             # step 2: PDF text
├── extract.py              # step 3: LLM extraction
├── run_extraction.py       # step 4a: run on all invoices
├── evaluate.py             # step 4b: compare and report
├── data/
│   ├── ground_truth.csv    # correct values (generated)
│   ├── predictions.jsonl   # LLM answers (generated)
│   └── errors.csv          # all non-correct cases (generated)
├── requirements.txt
└── .gitignore
```

## Setup

```bash
git clone https://github.com/nazifakazimi24/e-rechnung-extraktor.git
cd e-rechnung-extraktor
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Create a free API key at [console.groq.com](https://console.groq.com) and add it to a `.env` file (never committed):

```
GROQ_API_KEY=your-key-here
```

## Usage

```bash
SAMPLES="path/to/ZUGFeRD/Beispiele/3. EN16931"

python build_ground_truth.py "$SAMPLES" data/ground_truth.csv   # 1. answer key
python run_extraction.py "$SAMPLES"                              # 2. LLM extraction
python evaluate.py                                               # 3. results per field
```

## Data protection

Only public sample invoices with fictitious companies are used. No real invoices or personal data are processed. Because PDF text is sent to an external API, real invoices would need a local model instead (see roadmap).

## Roadmap

- [x] Answer key from ZUGFeRD XML
- [x] LLM extraction to JSON
- [x] Automatic evaluation per field
- [ ] Full results on all 25 invoices + error analysis
- [ ] Better prompt (e.g. seller IBAN only, amount due vs. grand total) and before/after comparison
- [ ] Quality rules: net + tax = gross, missing mandatory fields, valid dates
- [ ] Harder test set: self-made invoices in different layouts and scanned PDFs (OCR)
- [ ] Compare models (accuracy, speed, cost), including a local model for privacy
- [ ] Streamlit web app with live demo

## Author

**Nazifa Kazimi** – M.Sc. Computer Science
[GitHub](https://github.com/nazifakazimi24)