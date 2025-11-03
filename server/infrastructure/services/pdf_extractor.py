"""PDFテキスト抽出サービス実装"""
import os
from typing import Callable

import pdfplumber
from PyPDF2 import PdfReader

from domain.services.node_executor_service import ITextExtractor


class PdfTextExtractor(ITextExtractor):
    """pdfplumberを優先的に使用し、失敗時はPyPDF2でフォールバック"""

    def __init__(
        self,
        *,
        pdfplumber_open: Callable | None = None,
        pdf_reader_cls=None,
    ):
        # 依存を注入可能にしてテストしやすくする
        self._pdfplumber_open = pdfplumber_open or pdfplumber.open
        self._pdf_reader_cls = pdf_reader_cls or PdfReader

    def extract_from_pdf(self, file_path: str) -> str:
        if not os.path.exists(file_path):
            raise ValueError(f"File not found: {file_path}")

        try:
            return self._extract_with_pdfplumber(file_path)
        except Exception as e1:
            try:
                return self._extract_with_pypdf2(file_path)
            except Exception as e2:
                raise RuntimeError(
                    f"Failed to extract text from PDF: "
                    f"pdfplumber error: {str(e1)}, "
                    f"PyPDF2 error: {str(e2)}"
                )

    def _extract_with_pdfplumber(self, file_path: str) -> str:
        with self._pdfplumber_open(file_path) as pdf:
            text = ""
            for page in pdf.pages:
                text += page.extract_text() or ""
        return text.strip()

    def _extract_with_pypdf2(self, file_path: str) -> str:
        reader = self._pdf_reader_cls(file_path)
        text = ""
        for page in reader.pages:
            text += page.extract_text() or ""
        return text.strip()
