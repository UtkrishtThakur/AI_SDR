from __future__ import annotations

from pathlib import Path


def extract_docx_text(docx_path: str | Path) -> str:
    path = Path(docx_path)

    if not path.exists():
        raise FileNotFoundError(f"DOCX resume not found: {path}")

    if path.suffix.lower() != ".docx":
        raise ValueError(f"Unsupported file type for DOCX parser: {path.suffix}")

    try:
        from docx import Document
        from docx.opc.exceptions import PackageNotFoundError
    except ImportError as e:
        raise ImportError(
            "Missing dependency: python-docx. Install it with: pip install python-docx"
        ) from e

    try:
        document = Document(str(path))
    except PackageNotFoundError as e:
        raise ValueError(f"Corrupted DOCX file: {path}") from e
    except Exception as e:
        raise ValueError(f"Unexpected error opening DOCX: {path} ({e})") from e

    parts: list[str] = []

    # Paragraphs
    for paragraph in document.paragraphs:
        text = paragraph.text.strip()
        if text:
            parts.append(text)

    # Tables - resumes often store contact details or skills here
    for table in document.tables:
        for row in table.rows:
            row_cells = []
            for cell in row.cells:
                cell_text = " ".join(
                    p.text.strip() for p in cell.paragraphs if p.text.strip()
                ).strip()
                if cell_text:
                    row_cells.append(cell_text)
            if row_cells:
                parts.append(" | ".join(row_cells))

    text = "\n".join(parts).strip()

    if len(text) < 50:
        raise ValueError(f"DOCX resume contains no extractable text: {path}")

    return text