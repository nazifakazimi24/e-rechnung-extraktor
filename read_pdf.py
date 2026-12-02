import sys
from pypdf import PdfReader

reader = PdfReader(sys.argv[1])
print("Pages:", len(reader.pages))

for page in reader.pages:
    print(page.extract_text())