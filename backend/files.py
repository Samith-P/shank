import csv, html, re
from . import VAR
from docx import Document
from pptx import Presentation
from openpyxl import Workbook, load_workbook
import pymupdf as pdf


def roundtrip(path, title, lines):
    ext = path.suffix
    if ext == ".pdf":
        with pdf.open() as f:
            for index, line in enumerate(lines):
                page = f.new_page(width=500, height=230)
                page.insert_text((28, 40), title, fontsize=18)
                assert page.insert_textbox((28, 70, 470, 210), line, fontsize=13) >= 0
                if path.name.startswith(("01-", "11-")) and index == len(lines) - 1:
                    image = page.get_pixmap(dpi=240)
                    f.delete_page(index)
                    page = f.new_page(width=500, height=230)
                    page.insert_image(page.rect, pixmap=image)
            f.save(path)
        with pdf.open(path) as f:
            parts = []
            for i, p in enumerate(f, 1):
                content = p.get_text()
                loc = f"Page {i}"
                if not content.strip():
                    tp = p.get_textpage_ocr(full=True, dpi=240, tessdata=str(VAR))
                    content = p.get_text(textpage=tp)
                    loc += " (OCR)"
                parts.append(
                    (loc, " ".join(" ".join(content.splitlines()[1:]).split()))
                )
            return parts
    if ext == ".docx":
        f = Document()
        f.add_heading(title, 0)
        for line in lines:
            f.add_paragraph(line)
        f.save(path)
        return [
            (f"Paragraph {i}", p.text)
            for i, p in enumerate(Document(path).paragraphs[1:], 1)
        ]
    if ext == ".pptx":
        f = Presentation()
        for line in lines:
            slide = f.slides.add_slide(f.slide_layouts[1])
            slide.shapes.title.text = title
            slide.placeholders[1].text = line
        f.save(path)
        return [
            (f"Slide {i}", s.placeholders[1].text)
            for i, s in enumerate(Presentation(path).slides, 1)
        ]
    if ext == ".xlsx":
        f = Workbook()
        f.active.column_dimensions["B"].width = 140
        for i, line in enumerate(lines, 1):
            f.active.append([i, line])
        f.save(path)
        return [(c.coordinate, c.value) for c in load_workbook(path).active["B"]]
    if ext == ".csv":
        with path.open("w", newline="") as f:
            csv.writer(f).writerows(enumerate(lines, 1))
        with path.open() as f:
            return [("Row " + i, line) for i, line in csv.reader(f)]
    if ext == ".html":
        path.write_text(
            f"<h1>{title}</h1>"
            + "".join("<p>" + html.escape(x) + "</p>" for x in lines)
        )
        lines = list(map(html.unescape, re.findall("<p>(.*?)</p>", path.read_text())))
    else:
        path.write_text("\n".join(lines))
        lines = path.read_text().splitlines()
    return [(f"Section {i}", x) for i, x in enumerate(lines, 1)]
