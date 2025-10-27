"""
PDF text extraction utilities.
"""

import logging
from pdfminer.high_level import extract_text

logger = logging.getLogger(__name__)


def extract_text_from_pdf(pdf_path: str) -> str:
    """
    Extract text from a PDF file using pdfminer.six.

    Args:
        pdf_path (str): Path to the PDF file.

    Returns:
        str: Extracted text from the PDF.
    """
    try:
        text = extract_text(pdf_path)
        logger.info(f"Extracted {len(text)} characters from {pdf_path}")
        return text
    except Exception as e:
        logger.error(f"Failed to extract text from {pdf_path}: {e}")
        return ""