import io
import unicodedata
import zipfile

from pathlib import PurePosixPath


MIB = 1024 * 1024

MAX_FILE_SIZE = 5 * MIB
MAX_ARCHIVE_SIZE = 25 * MIB
MAX_ENTRY_SIZE = 10 * MIB
MAX_ARCHIVE_ENTRIES = 1000
MAX_COMPRESSION_RATIO = 200
MAX_PDF_PAGES = 50


class DocumentValidationError(ValueError):
    pass


def validate_text(text):
    for char in text:
        if (
            unicodedata.category(char) == "Cc"
            and char not in "\n\r\t"
        ):
            raise DocumentValidationError(
                "Document contains invalid control characters."
            )

    return text


def validate_docx(raw):
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:

            entries = archive.infolist()

            if len(entries) > MAX_ARCHIVE_ENTRIES:
                raise DocumentValidationError(
                    "Document archive has too many entries."
                )

            total = 0
            names = set()

            for entry in entries:
                name = entry.filename
                path = PurePosixPath(name)

                if (
                    path.is_absolute()
                    or ".." in path.parts
                    or "\\" in name
                    or name in names
                ):
                    raise DocumentValidationError(
                        "Invalid document archive structure."
                    )

                names.add(name)

                if entry.flag_bits & 1:
                    raise DocumentValidationError(
                        "Encrypted documents are unsupported."
                    )

                if entry.file_size > MAX_ENTRY_SIZE:
                    raise DocumentValidationError(
                        "Document archive entry is too large."
                    )

                total += entry.file_size

                if total > MAX_ARCHIVE_SIZE:
                    raise DocumentValidationError(
                        "Expanded document is too large."
                    )

                ratio = (
                    entry.file_size
                    / max(entry.compress_size, 1)
                )

                if ratio > MAX_COMPRESSION_RATIO:
                    raise DocumentValidationError(
                        "Excessive document compression."
                    )

                if (
                    name.lower().endswith("vbaproject.bin")
                    or name.lower().startswith("word/embeddings/")
                ):
                    raise DocumentValidationError(
                        "Embedded executable or object content "
                        "is unsupported."
                    )

            required = {
                "[Content_Types].xml",
                "_rels/.rels",
                "word/document.xml",
            }

            if not required.issubset(names):
                raise DocumentValidationError(
                    "Invalid DOCX document structure."
                )

    except zipfile.BadZipFile as exc:
        raise DocumentValidationError(
            "Invalid DOCX archive."
        ) from exc


def validate_document(raw, filename):
    if not raw:
        raise DocumentValidationError(
            "Document is empty."
        )

    if len(raw) > MAX_FILE_SIZE:
        raise DocumentValidationError(
            "Document exceeds 5 MB."
        )

    name = (filename or "").lower()

    if name.endswith(".pdf"):
        if not raw.startswith(b"%PDF-"):
            raise DocumentValidationError(
                "Invalid PDF signature."
            )

    elif name.endswith(".docx"):
        validate_docx(raw)

    elif name.endswith(".txt"):
        try:
            validate_text(
                raw.decode("utf-8-sig")
            )
        except UnicodeDecodeError as exc:
            raise DocumentValidationError(
                "TXT documents must use UTF-8."
            ) from exc

    else:
        raise DocumentValidationError(
            "Unsupported document format."
        )
