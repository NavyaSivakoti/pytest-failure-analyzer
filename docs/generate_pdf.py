from __future__ import annotations

from pathlib import Path
import textwrap

SRC = Path('docs/Failed_Test_Analyzer_Documentation.md')
OUT = Path('docs/Failed_Test_Analyzer_Documentation.pdf')

text = SRC.read_text(encoding='utf-8')
raw_lines = []
for line in text.splitlines():
    if not line.strip():
        raw_lines.append('')
        continue
    for wrapped in textwrap.wrap(line, width=95, replace_whitespace=False, drop_whitespace=False):
        raw_lines.append(wrapped.rstrip())

page_width = 612
page_height = 792
margin_left = 54
margin_top = 54
font_size = 10
line_gap = 14
lines_per_page = int((page_height - margin_top * 2) / line_gap)

pages = [raw_lines[i:i + lines_per_page] for i in range(0, len(raw_lines), lines_per_page)]


def esc(s: str) -> str:
    return s.replace('\\', r'\\').replace('(', r'\(').replace(')', r'\)')

objects: list[bytes] = []

# 1: Catalog, 2: Pages; page/content/font objects appended after.
objects.append(b'<< /Type /Catalog /Pages 2 0 R >>')
objects.append(b'')

page_obj_ids = []
font_obj_id = 3 + len(pages) * 2

for idx, lines in enumerate(pages):
    page_obj_id = 3 + idx * 2
    content_obj_id = page_obj_id + 1
    page_obj_ids.append(page_obj_id)

    y_start = page_height - margin_top
    content_lines = [b'BT', f'/F1 {font_size} Tf'.encode(), b'1 0 0 1 0 0 Tm']
    for line_index, line in enumerate(lines):
        y = y_start - line_index * line_gap
        txt = esc(line)
        content_lines.append(f'1 0 0 1 {margin_left} {y} Tm ({txt}) Tj'.encode('latin-1', errors='replace'))
    content_lines.append(b'ET')
    stream = b'\n'.join(content_lines)

    page_obj = (
        f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {page_width} {page_height}] '
        f'/Resources << /Font << /F1 {font_obj_id} 0 R >> >> /Contents {content_obj_id} 0 R >>'
    ).encode()
    content_obj = b'<< /Length ' + str(len(stream)).encode() + b' >>\nstream\n' + stream + b'\nendstream'

    objects.append(page_obj)
    objects.append(content_obj)

kids = ' '.join(f'{pid} 0 R' for pid in page_obj_ids)
objects[1] = f'<< /Type /Pages /Count {len(page_obj_ids)} /Kids [{kids}] >>'.encode()
objects.append(b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>')

pdf = bytearray(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n')
offsets = [0]
for i, obj in enumerate(objects, start=1):
    offsets.append(len(pdf))
    pdf.extend(f'{i} 0 obj\n'.encode())
    pdf.extend(obj)
    pdf.extend(b'\nendobj\n')

xref_offset = len(pdf)
pdf.extend(f'xref\n0 {len(objects)+1}\n'.encode())
pdf.extend(b'0000000000 65535 f \n')
for off in offsets[1:]:
    pdf.extend(f'{off:010d} 00000 n \n'.encode())

pdf.extend(
    (
        f'trailer\n<< /Size {len(objects)+1} /Root 1 0 R >>\n'
        f'startxref\n{xref_offset}\n%%EOF\n'
    ).encode()
)

OUT.write_bytes(pdf)
print(f'Wrote {OUT}')
