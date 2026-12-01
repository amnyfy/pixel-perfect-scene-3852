import io
import unittest
import zipfile

from docx import Document

from document_upload_policy import (
    validate_document,
    DocumentValidationError,
    MAX_FILE_SIZE,
)


def make_archive(entries):
    buffer = io.BytesIO()

    with zipfile.ZipFile(
        buffer, "w", zipfile.ZIP_DEFLATED
    ) as archive:
        for name, data in entries.items():
            archive.writestr(name, data)

    return buffer.getvalue()


class DocumentUploadTests(unittest.TestCase):

    def reject(self, raw, filename):
        with self.assertRaises(DocumentValidationError):
            validate_document(raw, filename)

    def test_valid_txt(self):
        validate_document(
            b"Python backend developer with SQL skills.",
            "job.txt",
        )

    def test_utf8_bom(self):
        validate_document(
            b"\xef\xbb\xbfPython developer",
            "job.txt",
        )

    def test_invalid_utf8(self):
        self.reject(b"\xff\xfe\xff", "job.txt")

    def test_binary_txt(self):
        self.reject(b"Python\x00developer", "job.txt")

    def test_empty_document(self):
        self.reject(b"", "job.txt")

    def test_oversized_document(self):
        self.reject(
            b"x" * (MAX_FILE_SIZE + 1),
            "job.txt",
        )

    def test_unsupported_extension(self):
        self.reject(b"synthetic", "job.exe")

    def test_pdf_signature(self):
        validate_document(
            b"%PDF-1.7\nsynthetic",
            "job.pdf",
        )

    def test_fake_pdf(self):
        self.reject(b"not a PDF", "job.pdf")

    def test_valid_docx(self):
        buffer = io.BytesIO()

        document = Document()
        document.add_paragraph(
            "Python developer with database experience."
        )
        document.save(buffer)

        validate_document(
            buffer.getvalue(),
            "job.docx",
        )

    def test_invalid_docx(self):
        self.reject(b"invalid archive", "job.docx")

    def test_missing_docx_structure(self):
        self.reject(
            make_archive({"test.txt": "test"}),
            "job.docx",
        )

    def test_archive_traversal(self):
        self.reject(
            make_archive({"../test.txt": "test"}),
            "job.docx",
        )

    def test_excessive_compression(self):
        self.reject(
            make_archive({
                "word/document.xml": "x" * 1000000
            }),
            "job.docx",
        )

    def test_excessive_archive_entries(self):
        self.reject(
            make_archive({
                f"file{i}.txt": "x"
                for i in range(1001)
            }),
            "job.docx",
        )

    def test_embedded_macro(self):
        self.reject(
            make_archive({
                "word/vbaProject.bin": "synthetic"
            }),
            "job.docx",
        )


if __name__ == "__main__":
    unittest.main()
