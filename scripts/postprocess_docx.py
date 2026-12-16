#!/usr/bin/env python3
"""Post-process the pandoc DOCX: even table widths and no figure/caption splits."""
import sys
from docx import Document
from docx.shared import Cm
from docx.oxml.ns import qn

TOTAL_CM = 16.0


def _el(tag):
    from docx.oxml import OxmlElement
    return OxmlElement(tag)


def fix_tables(doc):
    for t in doc.tables:
        grid = t._tbl.find(qn('w:tblGrid'))
        if grid is None:
            continue
        cols = grid.findall(qn('w:gridCol'))
        widths = []
        for c in cols:
            w = c.get(qn('w:w'))
            widths.append(float(w) if w else 1.0)
        s = sum(widths) or 1.0
        for c, w in zip(cols, widths):
            c.set(qn('w:w'), str(int(round(w / s * TOTAL_CM / 2.54 * 1440))))
        t.autofit = False
        tblPr = t._tbl.tblPr
        for tag in ('w:tblLayout', 'w:tblW'):
            for old in tblPr.findall(qn(tag)):
                tblPr.remove(old)
        layout = _el('w:tblLayout'); layout.set(qn('w:type'), 'fixed'); tblPr.append(layout)
        tw = _el('w:tblW'); tw.set(qn('w:w'), '5000'); tw.set(qn('w:type'), 'pct'); tblPr.append(tw)
        for row in t.rows:
            for i, cell in enumerate(row.cells):
                if i < len(widths):
                    cell.width = Cm(widths[i] / s * TOTAL_CM)
        if len(widths) >= 5:
            from docx.shared import Pt
            for row in t.rows:
                for cell in row.cells:
                    for para in cell.paragraphs:
                        for run in para.runs:
                            run.font.size = Pt(7.5)


def fix_figures(doc):
    paras = doc.paragraphs
    for i, p in enumerate(paras):
        has_img = bool(p._p.findall('.//' + qn('w:drawing')))
        if has_img:
            p.paragraph_format.keep_with_next = True
            p.paragraph_format.keep_together = True
            for j in range(i + 1, min(i + 2, len(paras))):
                paras[j].paragraph_format.keep_with_next = True
                paras[j].paragraph_format.keep_together = True


def fix_layout(doc):
    """Tighter body layout so the document stays inside a 12-page body."""
    from docx.shared import Pt, Cm as _Cm
    for sec in doc.sections:
        sec.top_margin = _Cm(2.0)
        sec.bottom_margin = _Cm(2.0)
        sec.left_margin = _Cm(2.0)
        sec.right_margin = _Cm(2.0)
    normal = doc.styles["Normal"]
    normal.font.size = Pt(10.5)
    pf = normal.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(4)
    pf.line_spacing = 1.0


def main(path):
    doc = Document(path)
    fix_layout(doc)
    fix_tables(doc)
    fix_figures(doc)
    doc.save(path)


if __name__ == '__main__':
    main(sys.argv[1])
