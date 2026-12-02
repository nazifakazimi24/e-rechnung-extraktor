"""It builds the evaluation dataset ("ground truth") from ZUGFeRD sample invoices.

For every invoice folder, read the XML (the correct answers) and save the
important fields in one CSV table. Later, the app extracts the same fields
from the PDF, and we compare them with this table.

Usage:
    python build_ground_truth.py "path/to/Beispiele/3. EN16931" data/ground_truth.csv
"""
import csv
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

NS = {
    "rsm": "urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100",
    "ram": "urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100",
    "udt": "urn:un:unece:uncefact:data:standard:UnqualifiedDataType:100",
}

FIELDS = [
    "file", "invoice_number", "invoice_type", "issue_date", "due_date",
    "seller_name", "seller_vat_id", "seller_tax_number", "buyer_name",
    "currency", "net_total", "tax_total", "grand_total", "amount_due",
    "line_items", "iban",
]


def text(root, path):
    """Return the text of the first element found at `path`, or '' if missing."""
    el = root.find(path, NS)
    if el is None or not el.text:
        return ""
    return " ".join(el.text.split())  # some names contain line breaks


def to_iso_date(value):
    """ZUGFeRD writes dates as 20260305. Turn that into 2026-03-05."""
    if len(value) == 8 and value.isdigit():
        return f"{value[:4]}-{value[4:6]}-{value[6:]}"
    return value


def tax_id(root, scheme):
    """The seller can have two tax numbers in the same tag.
    schemeID="VA" = VAT ID (USt-IdNr.), schemeID="FC" = German tax number (Steuernummer)."""
    for el in root.findall(".//ram:SellerTradeParty/ram:SpecifiedTaxRegistration/ram:ID", NS):
        if el.get("schemeID") == scheme:
            return " ".join(el.text.split())
    return ""


def read_invoice(xml_path):
    root = ET.parse(xml_path).getroot()
    summary = ".//ram:SpecifiedTradeSettlementHeaderMonetarySummation/ram:"
    return {
        "file": xml_path.stem,
        "invoice_number": text(root, ".//rsm:ExchangedDocument/ram:ID"),
        "invoice_type": text(root, ".//rsm:ExchangedDocument/ram:TypeCode"),
        "issue_date": to_iso_date(text(root, ".//rsm:ExchangedDocument/ram:IssueDateTime/udt:DateTimeString")),
        "due_date": to_iso_date(text(root, ".//ram:SpecifiedTradePaymentTerms/ram:DueDateDateTime/udt:DateTimeString")),
        "seller_name": text(root, ".//ram:SellerTradeParty/ram:Name"),
        "seller_vat_id": tax_id(root, "VA"),
        "seller_tax_number": tax_id(root, "FC"),
        "buyer_name": text(root, ".//ram:BuyerTradeParty/ram:Name"),
        "currency": text(root, ".//ram:InvoiceCurrencyCode"),
        "net_total": text(root, summary + "TaxBasisTotalAmount"),
        "tax_total": text(root, summary + "TaxTotalAmount"),
        "grand_total": text(root, summary + "GrandTotalAmount"),
        "amount_due": text(root, summary + "DuePayableAmount"),
        "line_items": len(root.findall(".//ram:IncludedSupplyChainTradeLineItem", NS)),
        "iban": text(root, ".//ram:PayeePartyCreditorFinancialAccount/ram:IBANID"),
    }


def main():
    samples_dir = Path(sys.argv[1])
    output = Path(sys.argv[2])
    output.parent.mkdir(parents=True, exist_ok=True)

    # One XML per invoice folder; skip XML files inside "attachments" folders
    xml_files = sorted(p for p in samples_dir.rglob("*.xml") if "attachments" not in p.parts)

    rows = [read_invoice(p) for p in xml_files]
    with open(output, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Read {len(rows)} invoices -> {output}")
    empty = {field: sum(1 for r in rows if r[field] in ("", 0)) for field in FIELDS}
    print("Missing values per field:", {k: v for k, v in empty.items() if v})


if __name__ == "__main__":
    main()