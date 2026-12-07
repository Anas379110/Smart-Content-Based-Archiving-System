import io


def extract(filename: str, data: bytes):
    """Return (text, source). PDFs use their text layer, images use Tesseract OCR."""
    name = filename.lower()
    if name.endswith(".pdf"):
        from pypdf import PdfReader
        r = PdfReader(io.BytesIO(data))
        return "\n".join((p.extract_text() or "") for p in r.pages).strip(), "pdf"
    if name.endswith((".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp")):
        import pytesseract
        from PIL import Image
        return pytesseract.image_to_string(Image.open(io.BytesIO(data))).strip(), "ocr"
    return data.decode("utf-8", errors="replace").strip(), "text"
