"""Local text extraction for uploaded files (no external services are used)."""
import re


class ExtractionError(Exception):
    pass


def _clean(text):
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_text(path, ext):
    """Return (text, info). Raises ExtractionError with a clear reason on failure."""
    ext = ext.lower()
    info = {"type": ext.upper(), "pages": None}
    if ext == "txt":
        with open(path, "rb") as fh:
            raw = fh.read()
        for enc in ("utf-8-sig", "utf-16", "cp1251"):
            try:
                text = raw.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        else:
            raise ExtractionError("encoding")
    elif ext == "pdf":
        try:
            import pypdf
        except ImportError:
            raise ExtractionError("missing_pypdf")
        try:
            reader = pypdf.PdfReader(path)
            if reader.is_encrypted:
                try:
                    reader.decrypt("")
                except Exception:
                    raise ExtractionError("encrypted")
            pages = [(p.extract_text() or "") for p in reader.pages]
        except ExtractionError:
            raise
        except Exception:
            raise ExtractionError("corrupt")
        info["pages"] = len(pages)
        text = "\n\n".join(pages)
    elif ext == "docx":
        try:
            from docx import Document
        except ImportError:
            raise ExtractionError("missing_docx")
        try:
            doc = Document(path)
        except Exception:
            raise ExtractionError("corrupt")
        parts = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                parts.append(" | ".join(c.text.strip() for c in row.cells))
        text = "\n".join(parts)
    elif ext == "pptx":
        try:
            from pptx import Presentation
        except ImportError:
            raise ExtractionError("missing_pptx")
        try:
            prs = Presentation(path)
        except Exception:
            raise ExtractionError("corrupt")
        slides = []
        for i, slide in enumerate(prs.slides, 1):
            chunks = []
            for shape in slide.shapes:
                if getattr(shape, "has_text_frame", False) and shape.text_frame.text.strip():
                    chunks.append(shape.text_frame.text.strip())
            if chunks:
                slides.append(f"[Slide {i}]\n" + "\n".join(chunks))
        info["pages"] = len(prs.slides)
        text = "\n\n".join(slides)
    else:
        raise ExtractionError("unsupported")

    text = _clean(text)
    if len(text) < 20:
        # e.g. a scanned PDF that only contains images
        raise ExtractionError("empty")
    info["chars"] = len(text)
    info["words"] = len(text.split())
    return text, info
