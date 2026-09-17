from pathlib import Path

import pytest
from docx import Document as OpenDocx

from app.core.config import Settings
from app.services.document.errors import EmptyDocumentError, UnsupportedFileTypeError
from app.services.document.ingestion_service import DocumentIngestionService


def _settings(**overrides: object) -> Settings:
    return Settings(
        chunk_size=1000,
        chunk_overlap=100,
        _env_file=None,
        **overrides,
    )


def _write_minimal_pdf(path: Path, text: str) -> None:
    escaped_text = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    content = f"BT /F1 12 Tf 72 720 Td ({escaped_text}) Tj ET".encode("latin-1")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        (
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>"
        ),
        b"<< /Length "
        + str(len(content)).encode("ascii")
        + b" >>\nstream\n"
        + content
        + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]

    pdf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for number, value in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf.extend(f"{number} 0 obj\n".encode("ascii"))
        pdf.extend(value)
        pdf.extend(b"\nendobj\n")

    xref_offset = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    pdf.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_offset}\n%%EOF\n"
        ).encode("ascii")
    )
    path.write_bytes(pdf)


def test_txt_loading_preserves_document_metadata(tmp_path: Path) -> None:
    document_path = tmp_path / "quy-che.txt"
    document_path.write_text("# Đăng ký học phần\nSinh viên đăng ký đúng hạn.", encoding="utf-8")
    service = DocumentIngestionService(_settings())

    result = service.ingest(
        document_path,
        source="https://example.edu.vn/quy-che",
        document_id="official-regulation",
    )

    assert result.document.file_type == "txt"
    assert result.document.document_id == "official-regulation"
    assert result.chunks[0].metadata.document_name == "quy-che.txt"
    assert result.chunks[0].metadata.source == "https://example.edu.vn/quy-che"
    assert result.chunks[0].metadata.section == "Đăng ký học phần"
    assert result.chunks[0].metadata.page_number is None


def test_docx_loading_extracts_heading_and_text(tmp_path: Path) -> None:
    document_path = tmp_path / "chuong-trinh.docx"
    document = OpenDocx()
    document.add_heading("Điều kiện tốt nghiệp", level=1)
    document.add_paragraph("Sinh viên phải hoàn thành chương trình đào tạo.")
    document.save(document_path)
    service = DocumentIngestionService(_settings())

    result = service.ingest(document_path)

    assert result.document.file_type == "docx"
    assert result.chunks[0].metadata.section == "Điều kiện tốt nghiệp"
    assert "hoàn thành chương trình đào tạo" in result.chunks[0].text


def test_pdf_loading_extracts_text_and_page_number(tmp_path: Path) -> None:
    document_path = tmp_path / "academic-regulations.pdf"
    _write_minimal_pdf(document_path, "Academic regulations")
    service = DocumentIngestionService(_settings())

    result = service.ingest(document_path)

    assert result.document.file_type == "pdf"
    assert "Academic regulations" in result.chunks[0].text
    assert result.chunks[0].metadata.page_number == 1
    assert result.chunks[0].metadata.section is None


def test_empty_document_is_rejected(tmp_path: Path) -> None:
    document_path = tmp_path / "empty.txt"
    document_path.write_text("   \n\n", encoding="utf-8")
    service = DocumentIngestionService(_settings())

    with pytest.raises(EmptyDocumentError):
        service.ingest(document_path)


def test_unsupported_file_type_is_rejected(tmp_path: Path) -> None:
    document_path = tmp_path / "curriculum.xlsx"
    document_path.write_bytes(b"not-an-excel-file")
    service = DocumentIngestionService(_settings())

    with pytest.raises(UnsupportedFileTypeError, match=".xlsx"):
        service.ingest(document_path)


def test_vietnamese_text_is_preserved(tmp_path: Path) -> None:
    expected_text = "Sinh viên được đăng ký học phần cải thiện điểm."
    document_path = tmp_path / "tieng-viet.txt"
    document_path.write_text(expected_text, encoding="utf-8")
    service = DocumentIngestionService(_settings())

    result = service.ingest(document_path)

    assert result.chunks[0].text == expected_text

