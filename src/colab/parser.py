"""Parse Google Colab notebook links and extract content."""

from __future__ import annotations

import re
import tempfile
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import nbformat
import requests

from src.models.schemas import ColabReference

COLAB_PATTERNS = [
    r"colab\.research\.google\.com/drive/([a-zA-Z0-9_-]+)",
    r"colab\.research\.google\.com/github/[^/]+/[^/]+/blob/[^/]+/(.+\.ipynb)",
    r"drive\.google\.com/file/d/([a-zA-Z0-9_-]+)",
    r"drive\.google\.com/open\?id=([a-zA-Z0-9_-]+)",
]

DRIVE_DOWNLOAD_URL = "https://drive.google.com/uc?id={file_id}&export=download"


def extract_file_id(url: str) -> str | None:
    """Extract Google Drive file ID or GitHub path from a Colab/Drive URL."""
    for pattern in COLAB_PATTERNS:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    parsed = urlparse(url)
    if parsed.query:
        params = parse_qs(parsed.query)
        if "id" in params:
            return params["id"][0]
    return None


def _fetch_notebook_via_gdown(file_id: str, timeout: int = 30) -> dict | None:
    """Download notebook JSON using gdown."""
    try:
        import gdown

        with tempfile.NamedTemporaryFile(suffix=".ipynb", delete=False) as tmp:
            tmp_path = tmp.name

        url = DRIVE_DOWNLOAD_URL.format(file_id=file_id)
        gdown.download(url, tmp_path, quiet=True, fuzzy=True)

        path = Path(tmp_path)
        if not path.exists() or path.stat().st_size == 0:
            return None

        with open(path, encoding="utf-8") as f:
            nb = nbformat.read(f, as_version=4)

        path.unlink(missing_ok=True)
        return nb
    except Exception:
        return None


def _fetch_notebook_via_colab_export(file_id: str, timeout: int = 30) -> dict | None:
    """Try Colab's notebook export endpoint."""
    urls = [
        f"https://colab.research.google.com/drive/{file_id}?usp=sharing",
        f"https://drive.google.com/uc?export=download&id={file_id}",
    ]
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

    for url in urls:
        try:
            session = requests.Session()
            response = session.get(url, headers=headers, timeout=timeout, allow_redirects=True)
            if response.status_code != 200:
                continue
            content = response.text
            if content.strip().startswith("{") and "cells" in content:
                return nbformat.reads(content, as_version=4)
            if "confirm=" in response.url or "download_warning" in content:
                token_match = re.search(r"confirm=([0-9A-Za-z_-]+)", content)
                if token_match:
                    confirm_url = f"https://drive.google.com/uc?export=download&id={file_id}&confirm={token_match.group(1)}"
                    response = session.get(confirm_url, headers=headers, timeout=timeout)
                    if response.text.strip().startswith("{"):
                        return nbformat.reads(response.text, as_version=4)
        except Exception:
            continue
    return None


def _fetch_notebook_via_requests(url: str, timeout: int = 30) -> dict | None:
    """Try fetching notebook directly (works for some public Colab links)."""
    try:
        headers = {"User-Agent": "Mozilla/5.0 NotesGenerationAgent/1.0"}
        response = requests.get(url, headers=headers, timeout=timeout)
        response.raise_for_status()
        if ".ipynb" in url or "application/json" in response.headers.get("Content-Type", ""):
            return nbformat.reads(response.text, as_version=4)
    except Exception:
        pass
    return None


def parse_notebook_cells(nb) -> tuple[list[str], list[str]]:
    """Extract code and markdown cells from a notebook."""
    code_cells: list[str] = []
    markdown_cells: list[str] = []

    for cell in nb.cells:
        source = cell.source if isinstance(cell.source, str) else "".join(cell.source)
        source = source.strip()
        if not source:
            continue
        if cell.cell_type == "code":
            code_cells.append(source)
        elif cell.cell_type == "markdown":
            markdown_cells.append(source)

    return code_cells, markdown_cells


def fetch_colab_content(url: str, timeout: int = 30) -> ColabReference:
    """Fetch and parse a Colab notebook from URL."""
    ref = ColabReference(url=url, file_id=extract_file_id(url))

    nb = None

    if ref.file_id and len(ref.file_id) > 10:
        nb = _fetch_notebook_via_gdown(ref.file_id, timeout)

    if nb is None and ref.file_id:
        nb = _fetch_notebook_via_colab_export(ref.file_id, timeout)

    if nb is None:
        nb = _fetch_notebook_via_requests(url, timeout)

    if nb is None:
        ref.fetch_error = (
            "Could not fetch notebook. Ensure the Colab link is publicly shared "
            "or provide the notebook as a local .ipynb file."
        )
        return ref

    code_cells, markdown_cells = parse_notebook_cells(nb)
    ref.extracted_code = code_cells
    ref.extracted_markdown = markdown_cells

    for md in markdown_cells[:3]:
        if md.startswith("#"):
            ref.title = md.lstrip("#").strip().split("\n")[0]
            break

    return ref


def fetch_all_colab_links(urls: list[str], timeout: int = 30) -> list[ColabReference]:
    """Fetch multiple Colab notebooks."""
    return [fetch_colab_content(url, timeout) for url in urls]


def parse_local_notebook(path: str | Path) -> ColabReference:
    """Parse a local .ipynb file."""
    path = Path(path)
    ref = ColabReference(url=str(path.resolve()), title=path.stem)

    with open(path, encoding="utf-8") as f:
        nb = nbformat.read(f, as_version=4)

    code_cells, markdown_cells = parse_notebook_cells(nb)
    ref.extracted_code = code_cells
    ref.extracted_markdown = markdown_cells

    for md in markdown_cells[:3]:
        if md.startswith("#"):
            ref.title = md.lstrip("#").strip().split("\n")[0]
            break

    return ref
