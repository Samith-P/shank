import csv, html, re
from . import VAR
from docx import Document
from pptx import Presentation
from openpyxl import Workbook, load_workbook
import pymupdf as pdf


def roundtrip(path, title, lines, cases):
    ext = path.suffix
    if ext == ".pdf":
        with pdf.open() as f:
            for index, line in enumerate(lines):
                page = f.new_page(width=520, height=490)
                page.draw_rect((0, 0, 520, 105), fill=(0.05, 0.23, 0.21), color=None)
                page.insert_text(
                    (32, 34),
                    f"SHANK CORP     /     {index+1:02}     /     {len(lines):02}",
                    fontsize=10,
                    color=(0.78, 0.96, 0.72),
                )
                page.insert_text((32, 77), title, fontsize=23, color=(1, 1, 1))
                page.insert_text((32, 143), "RULE", fontsize=10)
                if page.insert_textbox((32, 162, 488, 279), line, fontsize=14) < 0:
                    raise ValueError(path)
                page.draw_rect((24, 280, 496, 468), fill=(0.93, 0.96, 0.94), color=None)
                page.insert_text((40, 310), "APPLICATION", fontsize=10)
                if (
                    page.insert_textbox((40, 330, 480, 462), cases[index], fontsize=12)
                    < 0
                ):
                    raise ValueError(path)
                if path.name.startswith(("01-", "11-")) and index == len(lines) - 1:
                    image = page.get_pixmap(dpi=240)
                    f.delete_page(index)
                    page = f.new_page(width=520, height=490)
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
                rule, case = (
                    " ".join(content.split())
                    .split(" RULE ", 1)[1]
                    .split(" APPLICATION ", 1)
                )
                parts.extend([(loc, rule), (loc + " / application", case)])
            return parts[::2] + parts[1::2]
    if ext == ".docx":
        f = Document()
        f.add_heading(title, 0)
        for i, line in enumerate(lines):
            f.add_heading(f"{i+1:02}   /   " + line.split(".")[0][:55], level=2)
            f.add_paragraph(line)
            if i < len(cases):
                f.add_paragraph(cases[i], style="Quote")
        f.save(path)
        paras = Document(path).paragraphs
        return [
            (f"Paragraph {i}", p.text)
            for style in ["Normal", "Quote"]
            for i, p in enumerate(paras, 1)
            if p.style.name == style
        ]
    if ext == ".pptx":
        f = Presentation()
        for i, line in enumerate(lines):
            slide = f.slides.add_slide(f.slide_layouts[1])
            slide.shapes.title.text = title
            slide.placeholders[1].text = line
            p = slide.placeholders[1].text_frame.add_paragraph()
            p.text = cases[i]
            from pptx.util import Pt

            p.font.size = Pt(19)
        f.save(path)
        return [
            (
                f"Slide {i} / point {k+1}",
                s.placeholders[1].text_frame.paragraphs[k].text,
            )
            for k in (0, 1)
            for i, s in enumerate(Presentation(path).slides, 1)
        ]
    if ext == ".xlsx":
        f = Workbook()
        from openpyxl.styles import Alignment, PatternFill, Font

        f.active.append(["ID", "Policy", "Worked case"])
        f.active.freeze_panes = "B2"
        for col in "BC":
            f.active.column_dimensions[col].width = 65
        for i, line in enumerate(lines, 1):
            f.active.append([i, line, cases[i - 1] if i <= len(cases) else None])
        for row in f.active:
            f.active.row_dimensions[row[0].row].height = 84
            for cell in row:
                cell.alignment = Alignment(wrap_text=True, vertical="center")
                if cell.row == 1:
                    cell.fill = PatternFill("solid", fgColor="154D45")
                    cell.font = Font(color="FFFFFF", bold=True)
        f.save(path)
        sheet = load_workbook(path).active
        return [
            (c.coordinate, c.value) for col in "BC" for c in sheet[col][1:] if c.value
        ]
    if ext == ".csv":
        with path.open("w", newline="") as f:
            csv.writer(f).writerows(
                (i, line, cases[i - 1]) for i, line in enumerate(lines, 1)
            )
        with path.open() as f:
            table = list(csv.reader(f))
            return [
                (f"Row {row[0]} / column {col+1}", row[col])
                for col in (1, 2)
                for row in table
            ]
    lines = lines + cases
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
