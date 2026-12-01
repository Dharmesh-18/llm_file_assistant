import os
from datetime import datetime
from pathlib import Path
from pypdf import PdfReader
from docx import Document


def read_file(filepath: str) -> dict:
    """
    Reads PDF, TXT, or DOCX files, extracts text, and returns content + metadata.
    """
    try:
        path = Path(filepath)

        if not path.exists():
            return {"status": "error", "message": f"File not found: {filepath}"}
        if not path.is_file():
            return {"status": "error", "message": f"Path is not a file: {filepath}"}

        ext = path.suffix.lower()
        content = ""

        if ext == ".txt":
            # errors="replace" prevents crashing on weird encodings
            content = path.read_text(encoding="utf-8", errors="replace")

        elif ext == ".pdf":
            reader = PdfReader(str(path))
            pages_text = []
            for idx, page in enumerate(reader.pages):
                text = page.extract_text()
                if text:
                    pages_text.append(text)
            content = "\n".join(pages_text)

        elif ext == ".docx":
            doc = Document(str(path))
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            # Edge case: Resumes often store skills/experience inside tables!
            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                    if row_text:
                        paragraphs.append(row_text)
            content = "\n".join(paragraphs)

        else:
            return {
                "status": "error",
                "message": f"Unsupported file format '{ext}'. Supported formats: .txt, .pdf, .docx"
            }

        # Edge case: Scanned image-based PDF with no selectable text
        if not content.strip():
            return {
                "status": "warning",
                "filepath": str(path),
                "content": "",
                "message": "File was read, but no extractable text was found (might be a scanned image).",
                "metadata": _get_file_metadata(path)
            }

        return {
            "status": "success",
            "filepath": str(path),
            "content": content.strip(),
            "metadata": _get_file_metadata(path)
        }

    except Exception as e:
        return {"status": "error", "message": f"Failed to read {filepath}: {str(e)}"}


def list_files(directory: str, extension: str = None) -> list:
    """
    Lists all files in a directory, optionally filtered by extension.
    Returns a list of file metadata dictionaries.
    """
    try:
        dir_path = Path(directory)

        if not dir_path.exists():
            return [{"status": "error", "message": f"Directory not found: {directory}"}]
        if not dir_path.is_dir():
            return [{"status": "error", "message": f"Path is not a directory: {directory}"}]

        # Normalize extension (e.g., "pdf" -> ".pdf", ".PDF" -> ".pdf")
        target_ext = None
        if extension:
            target_ext = extension.lower() if extension.startswith(".") else f".{extension.lower()}"

        results = []
        for item in sorted(dir_path.iterdir()):
            # Skip hidden files like .DS_Store
            if item.is_file() and not item.name.startswith("."):
                if target_ext and item.suffix.lower() != target_ext:
                    continue
                results.append(_get_file_metadata(item))

        return results

    except Exception as e:
        return [{"status": "error", "message": f"Failed to list files in {directory}: {str(e)}"}]


def write_file(filepath: str, content: str) -> dict:
    """
    Writes text content to a file, creating parent directories if needed.
    """
    try:
        path = Path(filepath)
        # Create parent directories automatically (e.g., outputs/summaries/john.txt)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

        return {
            "status": "success",
            "message": f"Successfully wrote {len(content)} characters to {filepath}",
            "filepath": str(path)
        }

    except Exception as e:
        return {"status": "error", "message": f"Failed to write to {filepath}: {str(e)}"}


def search_in_file(filepath: str, keyword: str, context_chars: int = 80) -> dict:
    """
    Case-insensitive search for a keyword inside a file, returning matches with surrounding context.
    """
    if not keyword or not keyword.strip():
        return {"status": "error", "message": "Keyword cannot be empty."}

    file_data = read_file(filepath)
    if file_data.get("status") == "error":
        return file_data

    content = file_data.get("content", "")
    lower_content = content.lower()
    lower_keyword = keyword.lower().strip()

    matches = []
    start_idx = 0

    while True:
        found_idx = lower_content.find(lower_keyword, start_idx)
        if found_idx == -1:
            break

        # Calculate context window boundaries safely
        ctx_start = max(0, found_idx - context_chars)
        ctx_end = min(len(content), found_idx + len(lower_keyword) + context_chars)

        snippet = content[ctx_start:ctx_end].replace("\n", " ")
        prefix = "..." if ctx_start > 0 else ""
        suffix = "..." if ctx_end < len(content) else ""

        matches.append({
            "position": found_idx,
            "context": f"{prefix}{snippet}{suffix}"
        })

        # Advance index to find subsequent occurrences
        start_idx = found_idx + len(lower_keyword)

    return {
        "status": "success",
        "filepath": filepath,
        "keyword": keyword,
        "match_count": len(matches),
        "matches": matches
    }


def _get_file_metadata(path: Path) -> dict:
    """Helper to extract standardized metadata for a file."""
    stat = path.stat()
    return {
        "name": path.name,
        "filepath": str(path),
        "extension": path.suffix.lower(),
        "size_bytes": stat.st_size,
        "modified_date": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
    }