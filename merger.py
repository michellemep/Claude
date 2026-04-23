import io
import os

from pypdf import PdfWriter, PdfReader


def get_project_pdfs(project_dir):
    """Return list of (filename, bytes) for all PDFs in the project folder, sorted."""
    results = []
    if not os.path.isdir(project_dir):
        return results
    for name in sorted(os.listdir(project_dir)):
        if name.lower().endswith('.pdf'):
            path = os.path.join(project_dir, name)
            with open(path, 'rb') as f:
                results.append((name, f.read()))
    return results


def merge_pdfs(pdf_bytes_list):
    """Merge a list of PDF bytes into a single PDF bytes object."""
    writer = PdfWriter()
    for pdf_bytes in pdf_bytes_list:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        for page in reader.pages:
            writer.add_page(page)
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()
