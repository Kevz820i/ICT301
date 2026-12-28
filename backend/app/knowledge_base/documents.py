from dataclasses import dataclass
from hashlib import sha256
from html.parser import HTMLParser
from io import BytesIO
from pathlib import Path
from typing import Collection, Literal
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile

from pypdf import PdfReader
from pypdf.errors import PdfReadError


MAX_DOCUMENT_SIZE_BYTES = 10_000_000
MAX_DOCX_ARCHIVE_ENTRIES = 2_000
MAX_DOCX_EXPANDED_SIZE_BYTES = 50_000_000
DocumentFormat = Literal["pdf", "docx", "txt", "html"]


class DocumentValidationError(ValueError):
    def __init__(self, code: str, message: str) -> None:
        self.code = code
        super().__init__(message)


@dataclass(frozen=True)
class ValidatedDocument:
    title: str
    publisher: str
    content: bytes
    document_format: DocumentFormat
    extracted_text: str
    file_size_bytes: int
    content_sha256: str


class _DocumentHTMLParser(HTMLParser):
    _SUPPRESSED_TAGS = frozenset({"iframe", "object", "script", "style", "svg", "template"})

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.text: list[str] = []
        self._suppressed_tags: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        normalized_tag = tag.lower()
        if normalized_tag in self._SUPPRESSED_TAGS:
            self._suppressed_tags.append(normalized_tag)

    def handle_endtag(self, tag: str) -> None:
        normalized_tag = tag.lower()
        if self._suppressed_tags and self._suppressed_tags[-1] == normalized_tag:
            self._suppressed_tags.pop()

    def handle_data(self, data: str) -> None:
        if not self._suppressed_tags:
            self.text.append(data)


def _normalize_text(value: str) -> str:
    return "\n".join(" ".join(line.split()) for line in value.splitlines() if line.strip())


def _extract_pdf_text(content: bytes) -> str:
    if not content.startswith(b"%PDF-"):
        raise DocumentValidationError("invalid_pdf", "The file is not a valid PDF document.")
    try:
        reader = PdfReader(BytesIO(content), strict=True)
        if reader.is_encrypted:
            raise DocumentValidationError("encrypted_pdf", "Encrypted PDF documents are not supported.")
        return _normalize_text("\n".join(page.extract_text() or "" for page in reader.pages))
    except (PdfReadError, ValueError, OSError) as error:
        raise DocumentValidationError("invalid_pdf", "The file is not a valid PDF document.") from error


def _extract_docx_text(content: bytes) -> str:
    try:
        with ZipFile(BytesIO(content)) as archive:
            entries = archive.infolist()
            if (
                len(entries) > MAX_DOCX_ARCHIVE_ENTRIES
                or sum(entry.file_size for entry in entries) > MAX_DOCX_EXPANDED_SIZE_BYTES
            ):
                raise DocumentValidationError("invalid_docx", "The DOCX file exceeds safe parsing limits.")
            required_entries = {"[Content_Types].xml", "word/document.xml"}
            if not required_entries.issubset(archive.namelist()):
                raise DocumentValidationError("invalid_docx", "The file is not a valid DOCX document.")
            document_xml = ElementTree.fromstring(archive.read("word/document.xml"))
    except DocumentValidationError:
        raise
    except (BadZipFile, ElementTree.ParseError, OSError, RuntimeError) as error:
        raise DocumentValidationError("invalid_docx", "The file is not a valid DOCX document.") from error

    word_text = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t"
    paragraphs = [
        "".join(node.text or "" for node in paragraph.iter(word_text))
        for paragraph in document_xml.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p")
    ]
    return _normalize_text("\n".join(paragraphs))


def _extract_html_text(content: bytes) -> str:
    try:
        source = content.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise DocumentValidationError("invalid_html", "HTML documents must use UTF-8 encoding.") from error
    parser = _DocumentHTMLParser()
    parser.feed(source)
    parser.close()
    return _normalize_text(" ".join(parser.text))


def _extract_text(document_format: DocumentFormat, content: bytes) -> str:
    if document_format == "pdf":
        return _extract_pdf_text(content)
    if document_format == "docx":
        return _extract_docx_text(content)
    if document_format == "txt":
        try:
            return _normalize_text(content.decode("utf-8-sig"))
        except UnicodeDecodeError as error:
            raise DocumentValidationError("invalid_text", "TXT documents must use UTF-8 encoding.") from error
    return _extract_html_text(content)


def _get_document_format(filename: str) -> DocumentFormat | None:
    formats: dict[str, DocumentFormat] = {
        ".pdf": "pdf",
        ".docx": "docx",
        ".txt": "txt",
        ".htm": "html",
        ".html": "html",
    }
    return formats.get(Path(filename).suffix.lower())


def extract_document_text(filename: str, content: bytes) -> str:
    document_format = _get_document_format(filename)
    if document_format is None:
        raise DocumentValidationError("unsupported_format", "Use a PDF, DOCX, TXT, or HTML document.")
    return _extract_text(document_format, content)


def validate_document(
    *,
    filename: str,
    content: bytes,
    title: str,
    publisher: str,
    public_cybersecurity: bool,
    existing_hashes: Collection[str],
) -> ValidatedDocument:
    if public_cybersecurity is not True:
        raise DocumentValidationError("public_guidance_required", "Confirm that this is public cybersecurity guidance.")

    normalized_title = title.strip() if isinstance(title, str) else ""
    normalized_publisher = publisher.strip() if isinstance(publisher, str) else ""
    if not normalized_title or not normalized_publisher:
        raise DocumentValidationError("metadata_required", "Title and publisher are required.")
    if len(normalized_title) > 255 or len(normalized_publisher) > 255:
        raise DocumentValidationError("metadata_too_long", "Title and publisher must be 255 characters or fewer.")

    if not isinstance(content, bytes) or not content:
        raise DocumentValidationError("empty_file", "The document must not be empty.")
    file_size_bytes = len(content)
    if file_size_bytes > MAX_DOCUMENT_SIZE_BYTES:
        raise DocumentValidationError("file_too_large", "The document must be no larger than 10 MB.")

    document_format = _get_document_format(filename)
    if document_format is None:
        raise DocumentValidationError("unsupported_format", "Use a PDF, DOCX, TXT, or HTML document.")

    content_sha256 = sha256(content).hexdigest()
    if content_sha256 in existing_hashes:
        raise DocumentValidationError("duplicate_document", "This document has already been uploaded.")

    extracted_text = _extract_text(document_format, content)
    return ValidatedDocument(
        title=normalized_title,
        publisher=normalized_publisher,
        content=content,
        document_format=document_format,
        extracted_text=extracted_text,
        file_size_bytes=file_size_bytes,
        content_sha256=content_sha256,
    )
