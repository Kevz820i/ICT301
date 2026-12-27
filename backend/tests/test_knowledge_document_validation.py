from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile

import pytest
from pypdf import PdfWriter

from app.knowledge_base.documents import (
    MAX_DOCUMENT_SIZE_BYTES,
    DocumentValidationError,
    validate_document,
)


def _docx_bytes(text: str) -> bytes:
    buffer = BytesIO()
    document_xml = (
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:body></w:document>"
    )
    with ZipFile(buffer, "w") as archive:
        archive.writestr(
            "[Content_Types].xml",
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"></Types>',
        )
        archive.writestr("word/document.xml", document_xml)
    return buffer.getvalue()


def _pdf_bytes() -> bytes:
    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    buffer = BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def _validate(
    filename: str,
    content: bytes,
    *,
    title: str = "  Security guidance  ",
    publisher: str = "  Public publisher  ",
    public_cybersecurity: bool = True,
    existing_hashes: set[str] | None = None,
):
    return validate_document(
        filename=filename,
        content=content,
        title=title,
        publisher=publisher,
        public_cybersecurity=public_cybersecurity,
        existing_hashes=existing_hashes or set(),
    )


def test_supported_documents_are_validated_and_text_is_extracted():
    documents = [
        ("guide.txt", b"Recognize suspicious attachments.", "Recognize suspicious attachments."),
        (
            "guide.html",
            b"<html><body><p>Report suspicious links.</p><script>do not index</script></body></html>",
            "Report suspicious links.",
        ),
        ("guide.docx", _docx_bytes("Use unique passwords."), "Use unique passwords."),
        ("guide.pdf", _pdf_bytes(), ""),
    ]

    for filename, content, expected_text in documents:
        result = _validate(filename, content)
        assert result.title == "Security guidance"
        assert result.publisher == "Public publisher"
        assert result.file_size_bytes == len(content)
        assert result.content_sha256 == sha256(content).hexdigest()
        assert result.extracted_text == expected_text


def test_document_at_exact_size_limit_is_accepted():
    content = b"x" * MAX_DOCUMENT_SIZE_BYTES

    result = _validate("guide.txt", content)

    assert result.file_size_bytes == MAX_DOCUMENT_SIZE_BYTES


@pytest.mark.parametrize(
    ("filename", "content", "title", "publisher", "public_cybersecurity", "code"),
    [
        ("guide.txt", b"guidance", " ", "Publisher", True, "metadata_required"),
        ("guide.txt", b"guidance", "Title", "", True, "metadata_required"),
        ("guide.txt", b"guidance", "Title", "Publisher", False, "public_guidance_required"),
        ("guide.exe", b"not allowed", "Title", "Publisher", True, "unsupported_format"),
        ("empty.txt", b"", "Title", "Publisher", True, "empty_file"),
        ("oversized.txt", b"x" * (MAX_DOCUMENT_SIZE_BYTES + 1), "Title", "Publisher", True, "file_too_large"),
        ("broken.pdf", b"not a pdf", "Title", "Publisher", True, "invalid_pdf"),
        ("broken.docx", b"not a docx", "Title", "Publisher", True, "invalid_docx"),
    ],
)
def test_invalid_documents_are_rejected_before_storage(
    tmp_path,
    filename,
    content,
    title,
    publisher,
    public_cybersecurity,
    code,
):
    with pytest.raises(DocumentValidationError) as error:
        _validate(
            filename,
            content,
            title=title,
            publisher=publisher,
            public_cybersecurity=public_cybersecurity,
        )

    assert error.value.code == code
    assert list(tmp_path.iterdir()) == []


def test_duplicate_content_is_rejected_by_hash_before_parsing():
    content = b"Same public guidance."
    accepted = _validate("guide.txt", content)

    with pytest.raises(DocumentValidationError) as error:
        _validate("another-name.txt", content, existing_hashes={accepted.content_sha256})

    assert error.value.code == "duplicate_document"
