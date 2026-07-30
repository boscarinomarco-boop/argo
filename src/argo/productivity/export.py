from __future__ import annotations

import textwrap
from pathlib import Path


def write_markdown(destination: Path, content: str) -> None:
    destination.write_text(content, encoding="utf-8")


def write_pdf(destination: Path, content: str) -> None:
    """Write a small standards-compliant text PDF without external dependencies."""

    lines: list[str] = []
    for source_line in content.splitlines():
        plain = source_line.replace("#", "").strip() if source_line.startswith("#") else source_line
        wrapped = textwrap.wrap(plain, width=88, replace_whitespace=False) or [""]
        lines.extend(wrapped)

    pages = [lines[index : index + 48] for index in range(0, len(lines), 48)] or [[""]]
    objects: list[bytes] = []
    page_object_ids: list[int] = []
    content_object_ids: list[int] = []

    font_id = 3
    next_id = 4
    for _ in pages:
        page_object_ids.append(next_id)
        content_object_ids.append(next_id + 1)
        next_id += 2

    kids = " ".join(f"{object_id} 0 R" for object_id in page_object_ids)
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objects.append(f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>".encode())
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    for page, page_id, content_id in zip(pages, page_object_ids, content_object_ids, strict=True):
        page_object = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            f"/Resources << /Font << /F1 {font_id} 0 R >> >> "
            f"/Contents {content_id} 0 R >>"
        ).encode()
        stream_lines = ["BT", "/F1 10 Tf", "50 790 Td", "14 TL"]
        for line in page:
            stream_lines.append(f"({_pdf_text(line)}) Tj")
            stream_lines.append("T*")
        stream_lines.append("ET")
        stream = "\n".join(stream_lines).encode("latin-1", errors="replace")
        content_object = b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream"
        while len(objects) < page_id - 1:
            objects.append(b"")
        objects.append(page_object)
        objects.append(content_object)

    output = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for object_id, body in enumerate(objects, start=1):
        offsets.append(len(output))
        output.extend(f"{object_id} 0 obj\n".encode())
        output.extend(body)
        output.extend(b"\nendobj\n")

    xref_offset = len(output)
    output.extend(f"xref\n0 {len(objects) + 1}\n".encode())
    output.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        output.extend(f"{offset:010d} 00000 n \n".encode())
    output.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_offset}\n%%EOF\n"
        ).encode()
    )
    destination.write_bytes(output)


def _pdf_text(value: str) -> str:
    encoded = value.encode("latin-1", errors="replace").decode("latin-1")
    return encoded.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
