import re
import fitz

def extract_pdf(path: str) -> dict:
    doc = fitz.open(path)
    pages = [page.get_text("text") for page in doc]
    text = "\n".join(pages).strip()
    if not text:
        raise ValueError("No selectable text found; scanned PDF OCR is not enabled yet")
    lines = [re.sub(r"\s+", " ", line).strip() for line in text.splitlines() if line.strip()]
    title = next((line for line in lines[:15] if len(line) > 12 and not line.lower().startswith(("abstract", "arxiv", "doi:"))), "Untitled paper")[:1000]
    abstract = ""
    match = re.search(r"\babstract\b\s*[:\-]?\s*(.{80,3000}?)(?=\n\s*(?:keywords|1\.?\s+introduction)\b)", text, re.I | re.S)
    if match:
        abstract = re.sub(r"\s+", " ", match.group(1)).strip()
    keyword_match = re.search(r"\b(?:keywords|key words)\b\s*[:\-]?\s*(.{10,500}?)(?=\n\s*(?:1\.?\s+introduction|\w+\s+introduction)\b)", text, re.I | re.S)
    keywords = []
    if keyword_match:
        keywords = [item.strip(" .;,") for item in re.split(r"[,;]", re.sub(r"\s+", " ", keyword_match.group(1))) if item.strip(" .;,")][:20]
    title_line = next((line for line in lines[:15] if len(line) > 12 and not line.lower().startswith(("abstract", "arxiv", "doi:"))), "Untitled paper")
    title_index = lines.index(title_line) if title_line in lines else 0
    possible_author_line = lines[title_index + 1] if title_index + 1 < len(lines) else ""
    authors = []
    if len(possible_author_line) < 300 and re.search(r"[A-Z][a-z]+", possible_author_line) and not re.search(r"university|department|institute|abstract|@|http", possible_author_line, re.I):
        authors = [name.strip() for name in re.split(r",|\band\b|\s{2,}", possible_author_line) if name.strip()][:20]
    year_match = re.search(r"\b(19\d{2}|20[0-2]\d)\b", text[:12000])
    chunks = []
    for i, page_text in enumerate(pages, start=1):
        cleaned = re.sub(r"\s+", " ", page_text).strip()
        for j in range(0, len(cleaned), 1400):
            chunk = cleaned[j:j+1400]
            if chunk:
                chunks.append({"page": i, "text": chunk})
    references = []
    ref_match = re.search(r"\n\s*(?:references|bibliography)\s*\n(.*)$", text, re.I | re.S)
    if ref_match:
        references = [re.sub(r"\s+", " ", line).strip() for line in ref_match.group(1).splitlines() if len(line.strip()) > 35][:300]
    return {"title": title, "authors": authors, "keywords": keywords, "references": references,
            "abstract": abstract or None, "publication_year": int(year_match.group(1)) if year_match else None, "text": text, "chunks": chunks}
