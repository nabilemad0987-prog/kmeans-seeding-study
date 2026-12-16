#!/usr/bin/env python3
"""Post-process the pandoc DOCX: even table widths and no figure/caption splits."""
import sys
from docx import Document
from docx.shared import Cm
from docx.oxml.ns import qn

TOTAL_CM = 16.0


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
        t.autofit = True
        for row in t.rows:
            for i, cell in enumerate(row.cells):
                if i < len(widths):
                    cell.width = Cm(widths[i] / s * TOTAL_CM)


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


def main(path):
    doc = Document(path)
    fix_tables(doc)
    fix_figures(doc)
    doc.save(path)


if __name__ == '__main__':
    main(sys.argv[1])
