import os
import sys
import shutil
import subprocess
import logging
from typing import Tuple, Optional

logger = logging.getLogger("resumetailor.pdf")


def convert_docx_to_pdf(docx_path: str) -> Tuple[Optional[str], Optional[str]]:
    """
    Attempts to convert a .docx document to .pdf on Windows.
    Tries:
      1. docx2pdf executed in an isolated subprocess (to safeguard against COM crashes if MS Word RPC fails)
      2. Headless LibreOffice ('soffice --headless --convert-to pdf')
    Fails gracefully with a non-fatal descriptive warning if neither tool is installed or available.

    Returns:
      Tuple[pdf_path, warning_message]
    """
    if not os.path.exists(docx_path):
        return None, f"Source DOCX file not found: {docx_path}"

    pdf_path = os.path.splitext(docx_path)[0] + ".pdf"
    output_dir = os.path.dirname(os.path.abspath(docx_path))

    # Strategy 1: docx2pdf in isolated subprocess with timeout
    try:
        cmd = [sys.executable, "-m", "docx2pdf", docx_path, pdf_path]
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=15
        )
        if result.returncode == 0 and os.path.exists(pdf_path) and os.path.getsize(pdf_path) > 0:
            logger.info(f"Successfully converted DOCX to PDF using docx2pdf: {pdf_path}")
            return pdf_path, None
        else:
            logger.info(f"docx2pdf subprocess exited with code {result.returncode}. Attempting LibreOffice fallback...")
    except subprocess.TimeoutExpired:
        logger.warning("docx2pdf timed out after 15s. Attempting LibreOffice fallback...")
    except Exception as e:
        logger.info(f"docx2pdf unavailable ({e}). Attempting LibreOffice fallback...")

    # Strategy 2: LibreOffice headless conversion
    libreoffice_paths = [
        shutil.which("soffice"),
        shutil.which("libreoffice"),
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe"
    ]
    soffice_cmd = next((p for p in libreoffice_paths if p and os.path.exists(p)), None)

    if soffice_cmd:
        try:
            cmd = [
                soffice_cmd,
                "--headless",
                "--convert-to",
                "pdf",
                "--outdir",
                output_dir,
                docx_path
            ]
            result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20)
            if result.returncode == 0 and os.path.exists(pdf_path) and os.path.getsize(pdf_path) > 0:
                logger.info(f"Successfully converted DOCX to PDF using LibreOffice: {pdf_path}")
                return pdf_path, None
            else:
                logger.warning(f"LibreOffice conversion exited with code {result.returncode}: {result.stderr.decode('utf-8', errors='ignore')}")
        except Exception as e:
            logger.warning(f"LibreOffice conversion failed: {e}")

    # Fallback: Graceful failure message
    warning = (
        "PDF conversion requires Microsoft Word (via docx2pdf) or LibreOffice ('soffice') installed on Windows. "
        "The native Microsoft Word (.docx) resume was generated successfully and is ready for download."
    )
    logger.info(warning)
    return None, warning

