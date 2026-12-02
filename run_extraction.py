"""Step 4a: It runs the LLM extraction on all sample PDFs and save the answers.

Answers are saved to data/predictions.jsonl (one line per invoice).
Invoices that are already in that file are skipped, so you can stop and
restart the script without paying for the same invoice twice.

Usage:
    python run_extraction.py "path/to/Beispiele/3. EN16931"
"""
import json
import sys
import time
from pathlib import Path

from extract import extract

OUTPUT = Path("data/predictions.jsonl")


def already_done():
    if not OUTPUT.exists():
        return set()
    with open(OUTPUT, encoding="utf-8") as f:
        return {json.loads(line)["file"] for line in f if line.strip()}


def main():
    samples_dir = Path(sys.argv[1])
    pdfs = sorted(p for p in samples_dir.rglob("*_fx.pdf") if "attachments" not in p.parts)
    done = already_done()
    print(f"Found {len(pdfs)} PDFs, {len(done)} already done.")

    for pdf in pdfs:
        name = pdf.stem.removesuffix("_fx")  # same name as in ground_truth.csv
        if name in done:
            continue
        print("Extracting", name, "...")
        try:
            result = extract(pdf)
        except Exception as error:  # e.g. rate limit: just run the script again later
            print("  Error:", error)
            continue
        result["file"] = name
        with open(OUTPUT, "a", encoding="utf-8") as f:
            f.write(json.dumps(result, ensure_ascii=False) + "\n")
        time.sleep(2)  # be gentle with the free Groq limits

    print("Done. Answers are in", OUTPUT)


if __name__ == "__main__":
    main()