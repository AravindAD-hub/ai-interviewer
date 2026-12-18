from pypdf import PdfReader


def validate_pdf_signature(content: bytes) -> bool:
    return content.startswith(b"%PDF-")


def extract_pdf_text(content: bytes) -> str:
    import io

    reader = PdfReader(io.BytesIO(content))
    if getattr(reader, "is_encrypted", False):
        raise ValueError("This PDF is password-protected. Upload an unlocked PDF.")
    parts = []
    for page in reader.pages:
        parts.append(page.extract_text() or "")
    text = "\n".join(parts)
    text = "\n".join(" ".join(line.split()) for line in text.splitlines())
    text = "\n".join(line for line in text.split("\n") if line.strip())
    if len(text.strip()) < 80:
        raise ValueError("No readable text was found. This may be a scanned PDF; upload a text-based PDF.")
    return text[:12000]
