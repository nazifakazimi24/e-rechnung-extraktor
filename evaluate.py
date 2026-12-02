"""Step 4b: compare the LLM answers with the correct values (ground truth).

For every field, each invoice gets one of four results:
    correct  - the LLM found the right value (or correctly said "not there")
    wrong    - the LLM found a different value
    missed   - the value exists, but the LLM said null
    extra    - the ground truth is empty, but the LLM found a value
               (check these by hand: sometimes the LLM is right, see due_date in E05)

Usage:
    python evaluate.py
"""
import csv
import json
from collections import Counter, defaultdict

FIELDS = [
    "invoice_number", "invoice_type", "issue_date", "due_date",
    "seller_name", "seller_vat_id", "seller_tax_number", "buyer_name",
    "currency", "net_total", "tax_total", "grand_total", "amount_due", "iban",
]
NUMBER_FIELDS = {"net_total", "tax_total", "grand_total", "amount_due"}


def normalize(field, value):
    """Bring both values into the same shape before comparing."""
    if value is None:
        return ""
    value = " ".join(str(value).split())
    if value.lower() in ("", "null", "none"):
        return ""
    if field in NUMBER_FIELDS:
        try:
            return round(float(value.replace(",", ".")), 2)
        except ValueError:
            return value
    if field == "iban":
        return value.replace(" ", "").upper()
    return value.casefold()


def compare(field, truth, prediction):
    t, p = normalize(field, truth), normalize(field, prediction)
    if t == p:
        return "correct"
    if t == "":
        return "extra"
    if p == "":
        return "missed"
    return "wrong"


def main():
    with open("data/ground_truth.csv", encoding="utf-8") as f:
        truth = {row["file"]: row for row in csv.DictReader(f)}
    with open("data/predictions.jsonl", encoding="utf-8") as f:
        predictions = {p["file"]: p for p in map(json.loads, filter(str.strip, f))}

    results = defaultdict(Counter)
    problems = []
    for name, pred in predictions.items():
        if name not in truth:
            continue
        for field in FIELDS:
            outcome = compare(field, truth[name][field], pred.get(field))
            results[field][outcome] += 1
            if outcome != "correct":
                problems.append([name, field, outcome, truth[name][field], pred.get(field)])

    n = len(predictions)
    print(f"Evaluated {n} invoices\n")
    print(f"{'field':20} {'correct':>8} {'wrong':>6} {'missed':>7} {'extra':>6}  accuracy")
    total_correct = 0
    for field in FIELDS:
        c = results[field]
        total_correct += c["correct"]
        print(f"{field:20} {c['correct']:>8} {c['wrong']:>6} {c['missed']:>7} {c['extra']:>6}  {c['correct'] / n:6.0%}")
    print(f"\nOverall: {total_correct / (n * len(FIELDS)):.1%} of all fields correct")

    with open("data/errors.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["file", "field", "outcome", "ground_truth", "prediction"])
        writer.writerows(problems)
    print("Every non-correct case is listed in data/errors.csv")


if __name__ == "__main__":
    main()