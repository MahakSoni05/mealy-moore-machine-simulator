"""Build the IEEE-format report: Report/*.pdf (HTML → headless Chrome) and Report/*.docx (python-docx).

Usage:  python tools/build_report.py
Requires: python-docx, pillow, Google Chrome (for the PDF).  Run tools/make_figures.py,
tools/make_test_evidence.py and tools/capture_screenshots.py first.
"""
import html as htmllib
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "SourceCode"))

from PIL import Image  # noqa: E402

import report_content as C  # noqa: E402

CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
OUT = os.path.join(ROOT, "Report")
FIG = os.path.join(OUT, "figures")
SHOTS = os.path.join(ROOT, "Screenshots")
BASENAME = "Mealy_Moore_Simulator_IEEE_Report"

CROPS = {  # figure file: (screenshot, box)
    "shot_dashboard": ("01_dashboard", (250, 66, 1440, 880)),
    "shot_simulate": ("04_simulate_mealy_step", (250, 66, 1440, 1180)),
    "shot_minimize": ("07_minimize", (250, 66, 1440, 990)),
    "shot_equivalence": ("08_equivalence_counterexample", (250, 200, 1440, 1100)),
    "shot_editor": ("03_editor_moore", (250, 66, 1440, 900)),
    "shot_logic": ("11_logic", (250, 66, 1440, 960)),
    "shot_toolkit": ("12_fa_toolkit", (250, 66, 1440, 1260)),
    "shot_light": ("17_dashboard_light", (250, 66, 1440, 880)),
}


def make_crops():
    for name, (src, box) in CROPS.items():
        im = Image.open(os.path.join(SHOTS, src + ".png")).convert("RGB")
        im.crop(box).save(os.path.join(FIG, name + ".png"), optimize=True)


def roman(n):
    vals = [(10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]
    out = ""
    for v, s in vals:
        while n >= v:
            out += s
            n -= v
    return out


def inline_tokens(text):
    """Split **bold**, *italic*, `code` into [(text, style)]."""
    toks = []
    for part in re.split(r"(\*\*.+?\*\*|`.+?`|\*[^*\s][^*]*?\*)", text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            toks.append((part[2:-2], "b"))
        elif part.startswith("`") and part.endswith("`"):
            toks.append((part[1:-1], "c"))
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            toks.append((part[1:-1], "i"))
        else:
            toks.append((part, ""))
    return toks


def inline_html(text):
    out = []
    for t, st in inline_tokens(text):
        e = htmllib.escape(t)
        out.append({"b": f"<b>{e}</b>", "i": f"<i>{e}</i>", "c": f"<code>{e}</code>"}.get(st, e))
    return "".join(out)


# ------------------------------------------------------------------------- HTML / PDF
CSS = """
@page { size: A4; margin: 0.9in 0.85in 0.9in 0.85in; }
* { box-sizing: border-box; }
body { font-family: 'Times New Roman', Times, 'Liberation Serif', serif; font-size: 9.6pt; line-height: 1.28; color: #000; margin: 0; }
.cover { page-break-after: always; height: 9.7in; display: flex; flex-direction: column; align-items: center; text-align: center; padding-top: .3in; }
.cover .uni { font-size: 22pt; font-weight: bold; letter-spacing: .04em; color: #1a2a5e; } .cover .school { font-size: 12pt; margin-top: 4pt; }
.cover .rule { width: 70%; border-top: 2.5px solid #1a2a5e; margin: 18pt 0 14pt; }
.cover .course { font-size: 13pt; font-weight: bold; } .cover .title { font-size: 21pt; font-weight: bold; margin: 34pt 0 8pt; line-height: 1.15; max-width: 6.2in; }
.cover .sub { font-size: 12.5pt; font-style: italic; margin-bottom: 28pt; }
.cover table { border-collapse: collapse; margin: 6pt auto; font-size: 11pt; } .cover td, .cover th { border: 1px solid #667; padding: 5pt 12pt; text-align: left; } .cover th { background: #e8ecf8; }
.cover .meta { margin-top: 24pt; font-size: 11.5pt; line-height: 1.8; } .cover .meta b { display: inline-block; min-width: 1.5in; text-align: right; margin-right: 8pt; }
.cover .foot { margin-top: auto; font-size: 10pt; color: #444; }
.head { column-span: all; text-align: center; margin-bottom: 8pt; }
.head h1 { font-size: 20pt; font-weight: bold; line-height: 1.12; margin: 0 0 8pt; }
.authors { display: flex; justify-content: center; gap: 22pt; flex-wrap: wrap; font-size: 10pt; } .authors div { min-width: 1.4in; } .authors small { display: block; font-size: 8.4pt; font-style: italic; }
.affil { font-size: 9pt; font-style: italic; margin-top: 6pt; }
.cols { column-count: 2; column-gap: 0.25in; text-align: justify; hyphens: auto; }
.abstract { font-weight: bold; font-size: 9pt; line-height: 1.2; margin-bottom: 4pt; text-align: justify; }
h2.sec { font-size: 9.6pt; text-align: center; text-transform: uppercase; font-weight: normal; margin: 10pt 0 4pt; letter-spacing: .02em; break-after: avoid; }
h3.sub { font-size: 9.6pt; font-style: italic; font-weight: normal; margin: 7pt 0 2pt; break-after: avoid; }
p { margin: 0 0 4.5pt; text-indent: 0; } ul, ol { margin: 0 0 5pt; padding-left: 15pt; } li { margin-bottom: 1.5pt; }
code { font-family: 'Courier New', Courier, monospace; font-size: 8.3pt; }
pre { font-family: 'Courier New', Courier, monospace; font-size: 7.4pt; line-height: 1.25; background: #f3f4f8; border: 1px solid #c9ccd8; padding: 4pt 5pt; margin: 3pt 0 6pt; white-space: pre-wrap; break-inside: avoid; text-align: left; }
figure { margin: 4pt 0 7pt; text-align: center; break-inside: avoid; } figure img { max-width: 100%; height: auto; } figure.span { column-span: all; margin: 8pt 0; }
figcaption, .tcap { font-size: 8pt; margin-top: 2pt; text-align: center; }
.tcap { text-transform: uppercase; font-size: 7.6pt; margin: 6pt 0 2pt; break-after: avoid; } .tcap i { text-transform: none; }
table.t { width: 100%; border-collapse: collapse; font-size: 8pt; margin-bottom: 6pt; line-height: 1.15; text-align: left; } table.t th, table.t td { border: .6px solid #444; padding: 1.6pt 3pt; vertical-align: top; } table.t th { background: #e6e9f4; font-weight: bold; }
table.t td.pass { color: #0a6b2a; font-weight: bold; }
.tblock { break-inside: auto; } .tblock.span { column-span: all; margin: 6pt 0; } tr { break-inside: avoid; }
.refs { font-size: 8.3pt; padding-left: 0; list-style: none; text-align: left; } .refs li { padding-left: 21pt; text-indent: -21pt; margin-bottom: 2pt; }
.members { margin: 4pt 0 6pt; } .mem { font-size: 12pt; margin: 4pt 0; }
.index { page-break-after: always; padding-top: .2in; } .index h2 { font-size: 14pt; text-align: center; letter-spacing: .08em; margin: 0 0 10pt; color: #1a2a5e; }
table.ix { width: 100%; border-collapse: collapse; font-size: 9.4pt; } table.ix th, table.ix td { border: .8px solid #444; padding: 2.6pt 6pt; vertical-align: top; text-align: left; } table.ix th { background: #e6e9f4; } td.c { text-align: center; white-space: nowrap; }
ul.dl { padding-left: 13pt; } ul.dl li { margin-bottom: 2.5pt; } p.lead { margin-bottom: 2pt; break-after: avoid; }
.kw { font-size: 9pt; font-weight: bold; margin-bottom: 4pt; }
"""


def build_html(blocks):
    n_h1 = n_h2 = n_fig = n_tab = 0
    parts = []
    # ---- cover
    rows = "".join(f"<div class=\"mem\"><b>{htmllib.escape(n)}</b> &nbsp;·&nbsp; {e} &nbsp;·&nbsp; {r}</div>" for n, e, r in C.TEAM)
    parts.append(f"""<section class="cover">
<img src="figures/bennett_logo.png" style="width:3.5in" alt="Bennett University"><div class="school">{C.SCHOOL}</div><div class="rule"></div>
<div class="course">{C.COURSE}</div>
<div class="title">{htmllib.escape(C.SHORT_TITLE)}</div>
<div class="sub">Technical Project Report — Milestone-II: Final Simulator Demonstration &amp; Evaluation</div>
<div class="members">{rows}</div>
<div class="meta"><div><b>Batch:</b>{C.BATCH}</div><div><b>Faculty:</b>{C.FACULTY}</div>
<div><b>Submission date:</b>{C.DATE}</div><div><b>Evaluation window:</b>{C.EVAL_WINDOW}</div></div>
<div class="foot">Source code and README: see the accompanying SourceCode/ folder and GitHub repository.</div></section>""")
    secs, figs = C.index_data(blocks)
    srows = "".join(f"<tr><td class=\"c\">{n}</td><td><b>{htmllib.escape(t)}</b></td><td>{htmllib.escape('; '.join(sub))}</td></tr>" for n, t, sub in secs)
    frows = "".join(f"<tr><td class=\"c\">Fig. {n}</td><td>{inline_html(c)}</td></tr>" for n, c in figs)
    parts.append(f'''<section class="index"><h2>INDEX</h2><table class="ix"><thead><tr><th style="width:9%">Section</th><th style="width:30%">Title</th><th>Topics covered</th></tr></thead><tbody>{srows}</tbody></table>
<h2 style="margin-top:22pt">INDEX OF FIGURES</h2><table class="ix"><thead><tr><th style="width:12%">Figure</th><th>Caption</th></tr></thead><tbody>{frows}</tbody></table></section>''')
    # ---- title block
    auth = "".join(f"<div><b>{htmllib.escape(n)}</b><small>{e} · {r}</small></div>" for n, e, r in C.TEAM)
    parts.append(f"""<div class="head"><h1>{htmllib.escape(C.TITLE)}</h1><div class="authors">{auth}</div>
<div class="affil">{C.SCHOOL}, {C.UNIVERSITY}, Greater Noida, India · {C.COURSE} · Faculty: {C.FACULTY} · Batch {C.BATCH}</div></div>""")
    body = ['<div class="cols">',
            f'<div class="abstract"><i>Abstract</i>—{htmllib.escape(C.ABSTRACT)}</div><div class="kw"><i>Index Terms</i>—{htmllib.escape(C.KEYWORDS)}.</div>']
    for blk in blocks:
        k = blk[0]
        if k == "h1":
            if blk[1] == "APPENDIX":
                body.append('<h2 class="sec">Appendix</h2>')
                continue
            n_h1 += 1
            n_h2 = 0
            body.append(f'<h2 class="sec">{roman(n_h1)}. {htmllib.escape(blk[1])}</h2>')
        elif k == "h2":
            if blk[1][:2] in ("A.", "B.", "C.", "D.", "E.") and n_h1 >= 10:     # appendix subsection (already lettered)
                body.append(f'<h3 class="sub">{htmllib.escape(blk[1])}</h3>')
            else:
                n_h2 += 1
                body.append(f'<h3 class="sub">{chr(64 + n_h2)}. {htmllib.escape(blk[1])}</h3>')
        elif k == "p":
            body.append(f"<p>{inline_html(blk[1])}</p>")
        elif k in ("ul", "ol"):
            body.append(f"<{k}>" + "".join(f"<li>{inline_html(t)}</li>" for t in blk[1]) + f"</{k}>")
        elif k == "code":
            body.append(f"<pre>{htmllib.escape(blk[1])}</pre>")
        elif k == "fig":
            n_fig += 1
            opts = blk[3]
            w = opts.get("width", 3.3)
            body.append(f'<figure class="{"span" if opts.get("span") else ""}"><img src="figures/{os.path.basename(blk[1])}" style="width:{w}in" alt="">'
                        f'<figcaption>Fig. {n_fig}. {inline_html(blk[2])}</figcaption></figure>')
        elif k == "refs":
            body.append('<h2 class="sec">References</h2><ol class="refs">' + "".join(
                f"<li>[{i}]&nbsp;{inline_html(r)}</li>" for i, r in enumerate(C.REFS, 1)) + "</ol>")
        elif k == "table":
            cap, items = C.table_items(blk)
            body.append(f'<p class="lead"><i>{htmllib.escape(cap)}:</i></p><ul class="dl">' + "".join(f"<li>{inline_html(t)}</li>" for t in items) + "</ul>")
    body.append("</div>")
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{htmllib.escape(C.SHORT_TITLE)} — IEEE Report</title><style>{CSS}</style></head><body>' + "".join(parts) + "".join(body) + "</body></html>"


def build_pdf(html_path, pdf_path):
    prof = tempfile.mkdtemp(prefix="chrome-pdf-")
    cmd = [CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={prof}",
           f"--print-to-pdf={pdf_path}", "file://" + html_path]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)


# ------------------------------------------------------------------------- DOCX
def build_docx(blocks, path):
    from docx import Document
    from docx.enum.section import WD_SECTION
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Inches, Pt, RGBColor

    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = "Times New Roman"
    st.font.size = Pt(10)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    st.paragraph_format.space_after = Pt(4)
    st.paragraph_format.space_before = Pt(0)
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.27), Inches(11.69)
    sec.left_margin = sec.right_margin = Inches(0.85)
    sec.top_margin, sec.bottom_margin = Inches(0.9), Inches(0.9)
    sec.different_first_page_header_footer = True

    def set_cols(section, n, space=0.25):
        sectPr = section._sectPr
        for c in sectPr.findall(qn("w:cols")):
            sectPr.remove(c)
        cols = OxmlElement("w:cols")
        cols.set(qn("w:num"), str(n))
        cols.set(qn("w:space"), str(int(space * 1440)))
        sectPr.append(cols)

    def new_section(cols):
        s = doc.add_section(WD_SECTION.CONTINUOUS)
        s.different_first_page_header_footer = False
        set_cols(s, cols)
        return s

    def add_runs(par, text, size=None, base_bold=False, base_italic=False):
        for t, stl in inline_tokens(text):
            r = par.add_run(t)
            r.bold = base_bold or stl == "b"
            r.italic = base_italic or stl == "i"
            if stl == "c":
                r.font.name = "Courier New"
                r.font.size = Pt(8.5)
            elif size:
                r.font.size = Pt(size)
        return par

    def para(text="", align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=None, bold=False, italic=False, after=4, before=0, keep=False):
        p = doc.add_paragraph()
        p.alignment = align
        p.paragraph_format.space_after = Pt(after)
        p.paragraph_format.space_before = Pt(before)
        p.paragraph_format.keep_with_next = keep
        add_runs(p, text, size, bold, italic)
        return p

    def shade(cell, color):
        tcPr = cell._tc.get_or_add_tcPr()
        sh = OxmlElement("w:shd")
        sh.set(qn("w:val"), "clear")
        sh.set(qn("w:color"), "auto")
        sh.set(qn("w:fill"), color)
        tcPr.append(sh)

    def borders(table):
        tblPr = table._tbl.tblPr
        b = OxmlElement("w:tblBorders")
        for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
            e = OxmlElement(f"w:{edge}")
            e.set(qn("w:val"), "single")
            e.set(qn("w:sz"), "4")
            e.set(qn("w:color"), "444444")
            b.append(e)
        tblPr.append(b)

    def add_table(head, rows, total_w, widths, size=8):
        t = doc.add_table(rows=1, cols=len(head))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        borders(t)
        tblPr = t._tbl.tblPr
        lay = OxmlElement("w:tblLayout")
        lay.set(qn("w:type"), "fixed")
        tblPr.append(lay)
        for old in tblPr.findall(qn("w:tblW")):
            tblPr.remove(old)
        tw = OxmlElement("w:tblW")
        tw.set(qn("w:w"), str(int(total_w * 1440)))
        tw.set(qn("w:type"), "dxa")
        tblPr.append(tw)
        ws = [total_w * w for w in (widths or [1 / len(head)] * len(head))]
        for i, h in enumerate(head):
            c = t.rows[0].cells[i]
            c.width = Inches(ws[i])
            c.text = ""
            r = c.paragraphs[0].add_run(h)
            r.bold = True
            r.font.size = Pt(size)
            c.paragraphs[0].paragraph_format.space_after = Pt(0)
            shade(c, "E6E9F4")
        for row in rows:
            cells = t.add_row().cells
            for i, v in enumerate(row):
                cells[i].width = Inches(ws[i])
                cells[i].text = ""
                r = cells[i].paragraphs[0].add_run(str(v))
                r.font.size = Pt(size)
                if str(v) == "Pass":
                    r.bold = True
                    r.font.color.rgb = RGBColor(0x0A, 0x6B, 0x2A)
                cells[i].paragraphs[0].paragraph_format.space_after = Pt(0)
                cells[i].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.LEFT
        return t

    # ---- cover (single column)
    lp = doc.add_paragraph()
    lp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    lp.paragraph_format.space_before = Pt(24)
    lp.add_run().add_picture(os.path.join(FIG, "bennett_logo.png"), width=Inches(3.4))
    para(C.SCHOOL, WD_ALIGN_PARAGRAPH.CENTER, 12, after=14)
    para(C.COURSE, WD_ALIGN_PARAGRAPH.CENTER, 14, True, after=34, before=10)
    para(C.SHORT_TITLE, WD_ALIGN_PARAGRAPH.CENTER, 24, True, after=6)
    para("Technical Project Report — Milestone-II: Final Simulator Demonstration & Evaluation", WD_ALIGN_PARAGRAPH.CENTER, 13, italic=True, after=26)
    for n, e, r_ in C.TEAM:
        p = para(align=WD_ALIGN_PARAGRAPH.CENTER, size=12, after=3)
        rr = p.add_run(n)
        rr.bold = True
        rr.font.size = Pt(12)
        rr2 = p.add_run(f"  ·  {e}  ·  {r_}")
        rr2.font.size = Pt(12)
    para("", after=14)
    for k, v in (("Batch", C.BATCH), ("Faculty", C.FACULTY), ("Submission date", C.DATE), ("Evaluation window", C.EVAL_WINDOW)):
        p = para(align=WD_ALIGN_PARAGRAPH.CENTER, size=12, after=3)
        r = p.add_run(f"{k}: ")
        r.bold = True
        r.font.size = Pt(12)
        r2 = p.add_run(v)
        r2.font.size = Pt(12)
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    # ---- index (the only tables in the document)
    secs, figs = C.index_data(blocks)
    h = para("INDEX", WD_ALIGN_PARAGRAPH.CENTER, 14, True, after=8, before=6)
    h.runs[0].font.color.rgb = RGBColor(0x1A, 0x2A, 0x5E)
    add_table(["Section", "Title", "Topics covered"], [[n, t, "; ".join(sub)] for n, t, sub in secs], 6.5, [0.11, 0.27, 0.62], size=10)
    h = para("INDEX OF FIGURES", WD_ALIGN_PARAGRAPH.CENTER, 14, True, after=8, before=16)
    h.runs[0].font.color.rgb = RGBColor(0x1A, 0x2A, 0x5E)
    add_table(["Figure", "Caption"], [[f"Fig. {n}", c] for n, c in figs], 6.5, [0.14, 0.86], size=10)
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    # ---- title block + body
    para(C.TITLE, WD_ALIGN_PARAGRAPH.CENTER, 20, True, after=8)
    names = "   ·   ".join(f"{n} ({e})" for n, e, _ in C.TEAM)
    para(names, WD_ALIGN_PARAGRAPH.CENTER, 10, after=2)
    para(f"{C.SCHOOL}, {C.UNIVERSITY}, Greater Noida, India · {C.COURSE} · Faculty: {C.FACULTY} · Batch {C.BATCH}", WD_ALIGN_PARAGRAPH.CENTER, 9, italic=True, after=8)
    new_section(2)
    p = para(size=9, bold=True, after=4)
    p.add_run("")
    r = p.runs[0]
    p.clear()
    r = p.add_run("Abstract—")
    r.bold = True
    r.italic = True
    r.font.size = Pt(9)
    r = p.add_run(C.ABSTRACT)
    r.bold = True
    r.font.size = Pt(9)
    p = para(size=9, after=4)
    r = p.add_run("Index Terms—")
    r.bold = True
    r.italic = True
    r.font.size = Pt(9)
    r = p.add_run(C.KEYWORDS + ".")
    r.bold = True
    r.font.size = Pt(9)

    n_h1 = n_h2 = n_fig = n_tab = 0
    for blk in blocks:
        k = blk[0]
        if k == "h1":
            if blk[1] == "APPENDIX":
                para("APPENDIX", WD_ALIGN_PARAGRAPH.CENTER, 10, before=8, after=3, keep=True)
                continue
            n_h1 += 1
            n_h2 = 0
            para(f"{roman(n_h1)}. {blk[1].upper()}", WD_ALIGN_PARAGRAPH.CENTER, 10, before=8, after=3, keep=True)
        elif k == "h2":
            if blk[1][:2] in ("A.", "B.", "C.", "D.", "E.") and n_h1 >= 10:
                para(blk[1], WD_ALIGN_PARAGRAPH.LEFT, 10, italic=True, before=5, after=2, keep=True)
            else:
                n_h2 += 1
                para(f"{chr(64 + n_h2)}. {blk[1]}", WD_ALIGN_PARAGRAPH.LEFT, 10, italic=True, before=5, after=2, keep=True)
        elif k == "p":
            para(blk[1])
        elif k in ("ul", "ol"):
            for i, t in enumerate(blk[1], 1):
                p = doc.add_paragraph(style="List Bullet" if k == "ul" else "List Number")
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                p.paragraph_format.space_after = Pt(1.5)
                add_runs(p, t)
        elif k == "code":
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(5)
            p.paragraph_format.left_indent = Inches(0.05)
            for i, line in enumerate(blk[1].split("\n")):
                r = p.add_run(line)
                r.font.name = "Courier New"
                r.font.size = Pt(7.3)
                if i < blk[1].count("\n"):
                    r.add_break()
            pPr = p._p.get_or_add_pPr()
            sh = OxmlElement("w:shd")
            sh.set(qn("w:val"), "clear")
            sh.set(qn("w:fill"), "F3F4F8")
            pPr.append(sh)
        elif k == "fig":
            n_fig += 1
            opts = blk[3]
            span = opts.get("span")
            if span:
                new_section(1)
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.keep_with_next = True
            p.add_run().add_picture(blk[1], width=Inches(min(opts.get("width", 3.3), 6.5 if span else 3.1)))
            cap = para(f"Fig. {n_fig}. " + blk[2], WD_ALIGN_PARAGRAPH.CENTER, 8, after=6)
            if span:
                new_section(2)
        elif k == "refs":
            para("REFERENCES", WD_ALIGN_PARAGRAPH.CENTER, 10, before=8, after=3, keep=True)
            for i, r in enumerate(C.REFS, 1):
                p = para(f"[{i}]  " + r, WD_ALIGN_PARAGRAPH.LEFT, 8.5, after=2)
                p.paragraph_format.left_indent = Inches(0.3)
                p.paragraph_format.first_line_indent = Inches(-0.3)
        elif k == "table":
            cap, items = C.table_items(blk)
            para(cap + ":", WD_ALIGN_PARAGRAPH.LEFT, 9.5, italic=True, after=2, keep=True)
            for t in items:
                p = doc.add_paragraph(style="List Bullet")
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.space_after = Pt(1.5)
                add_runs(p, t, 9.5)
    doc.core_properties.title = C.TITLE
    doc.core_properties.author = ", ".join(n for n, _, _ in C.TEAM)
    doc.core_properties.subject = C.COURSE
    doc.save(path)


def main():
    bench = __import__("json").loads(subprocess.run([sys.executable, os.path.join(ROOT, "tools", "benchmark.py")], capture_output=True, text=True).stdout)
    make_crops()
    blocks = C.build(bench)
    html_path = os.path.join(OUT, BASENAME + ".html")
    with open(html_path, "w", encoding="utf-8") as fh:
        fh.write(build_html(blocks))
    pdf_path = os.path.join(OUT, BASENAME + ".pdf")
    build_pdf(html_path, pdf_path)
    build_docx(blocks, os.path.join(OUT, BASENAME + ".docx"))
    print("PDF  ", os.path.exists(pdf_path) and os.path.getsize(pdf_path))
    print("DOCX ", os.path.getsize(os.path.join(OUT, BASENAME + ".docx")))


if __name__ == "__main__":
    main()
