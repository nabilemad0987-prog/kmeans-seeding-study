#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Port paper.md into the official LIPIcs class (lipics-v2021) and write a single .tex."""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "paper", "paper.md")
OUTDIR = os.path.join(ROOT, "paper", "lipics")
OUT = os.path.join(OUTDIR, "kmeans_lipics.tex")

CITES = {"arthur2007", "bahmani2012", "bachem2016", "celebi2013", "fisher1936",
         "franti2019", "holm1979", "kanungo2002", "lecun1998", "lloyd1982",
         "macqueen1967", "ostrovsky2013", "sculley2010", "wilcoxon1945",
         "pedregosa2011"}

SPECIAL = re.compile(r"(\*\*.+?\*\*|`[^`]+`|\[[a-z]+\d{4}\]|D\(x\)\^2|D\^2|R\^2|"
                     r"O\([^)]*\)|\+/-|1e-\d|\bpsi\b|\bphi\(C\)|K-means\\?\|\\?\|)")


def esc(t):
    out = []
    for ch in t:
        if ch in "&%$#_{}":
            out.append("\\" + ch)
        elif ch == "~":
            out.append("\\textasciitilde{}")
        elif ch == "^":
            out.append("\\textasciicircum{}")
        elif ch == "\\":
            out.append("\\textbackslash{}")
        else:
            out.append(ch)
    return "".join(out)


def math_token(tok):
    if tok.startswith("**") and tok.endswith("**"):
        return "\\textbf{" + conv(tok[2:-2]) + "}"
    if tok.startswith("`") and tok.endswith("`"):
        inner = tok[1:-1]
        if "/" in inner or "'" in inner:
            return "\\path{" + inner + "}"
        return "\\texttt{" + esc(inner) + "}"
    if tok.startswith("[") and tok.endswith("]") and tok[1:-1] in CITES:
        return "\\cite{" + tok[1:-1] + "}"
    if tok == "D(x)^2":
        return "$D(x)^2$"
    if tok == "D^2":
        return "$D^2$"
    if tok == "R^2":
        return "$R^2$"
    if tok.startswith("O("):
        inner = tok[2:-1].replace(" ", "")
        inner = inner.replace("psi", "\\psi")
        return "$O(" + inner + ")$"
    if tok == "+/-":
        return "$\\pm$"
    if tok.startswith("1e-"):
        return "$10^{-" + tok[3:] + "}$"
    if tok == "psi":
        return "$\\psi$"
    if tok == "phi(C)":
        return "$\\phi(C)$"
    if tok.replace("\\", "").startswith("K-means||"):
        return "K-means\\ensuremath{\\|}"
    return tok


def conv(text):
    text = text.replace(" - ", " --- ")
    parts = []
    pos = 0
    for m in SPECIAL.finditer(text):
        parts.append(esc(text[pos:m.start()]))
        parts.append(math_token(m.group(0)))
        pos = m.end()
    parts.append(esc(text[pos:]))
    return "".join(parts)


def split_row(line):
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    cells = re.split(r"(?<!\\)\|", line)
    return [c.strip().replace("\\|", "|") for c in cells]


def is_num(s):
    s = s.replace(",", "")
    return bool(re.fullmatch(r"-?\d+(\.\d+)?([eE]-?\d+)?", s))


def make_table(lines, caption, number):
    header = split_row(lines[0])
    rows = [split_row(l) for l in lines[2:]]
    ncol = len(header)
    spec = "l" + "".join("r" if all(is_num(r[i]) for r in rows if i < len(r)) else "l"
                         for i in range(1, ncol))
    body = []
    for r in rows:
        body.append(" & ".join(conv(c) for c in r) + " \\\\")
    lab = "tab:%d" % number
    # wide tables need a smaller face and tighter columns to stay inside the text block
    size = "\\footnotesize" if ncol >= 5 else "\\small"
    tighten = "\\setlength{\\tabcolsep}{4pt}\n" if ncol >= 5 else ""
    return ("\\begin{table}[t]\n\\centering\n" + size + "\n" + tighten +
            "\\begin{tabular}{%s}\n\\toprule\n%s \\\\\n\\midrule\n%s\n\\bottomrule\n"
            "\\end{tabular}\n\\caption{%s}\n\\label{%s}\n\\end{table}\n"
            % (spec, " & ".join(conv(h) for h in header), "\n".join(body), caption, lab))


def make_figure(path, caption, number):
    return ("\\begin{figure}[t]\n\\centering\n"
            "\\includegraphics[width=\\linewidth]{%s}\n\\caption{%s}\n\\label{fig:%d}\n"
            "\\end{figure}\n" % (path, caption, number))


def clean_caption(raw):
    """Strip the leading 'Figure N.' / 'Table N.' that LaTeX will add itself."""
    c = raw.strip()
    c = re.sub(r"^\*\*(Figure|Table) \d+\.\*\*\s*", "", c)
    c = re.sub(r"^(Figure|Table) \d+\.\s*", "", c)
    return conv(c)


def main():
    raw = open(SRC).read()
    raw = re.sub(r"^---\n.*?\n---\n", "", raw, flags=re.S)
    lines = raw.split("\n")
    # the DOCX title block (authors, affiliation, course line) is replaced by the
    # LIPIcs \author macros, so drop everything before the first heading
    while lines and not lines[0].strip().startswith("#"):
        lines.pop(0)

    body = []
    i = 0
    tabno = 0
    figno = 0
    pending_table_caption = None
    in_abstract = False
    sections = []
    while i < len(lines):
        line = lines[i]
        s = line.strip()

        if s.startswith("# "):
            title = s[2:].strip()
            if in_abstract:
                body.append("\\end{abstract}\n")
                in_abstract = False
            if title == "References":
                break
            if title == "Abstract":
                body.append("\\begin{abstract}\n")
                in_abstract = True
                i += 1
                continue
            m = re.match(r"^\d+\s+(.*)$", title)
            name = m.group(1) if m else title
            if title.startswith("Author Contributions") or title.startswith("AI usage"):
                body.append("\\section*{%s}\n" % conv(title))
            else:
                body.append("\\section{%s}\n" % conv(name))
                sections.append(name)
            i += 1
            continue

        if s.startswith("|"):
            block = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                block.append(lines[i])
                i += 1
            caption = ""
            j = i
            while j < len(lines) and not lines[j].strip():
                j += 1
            if j < len(lines) and lines[j].strip().startswith("*Table"):
                caption = clean_caption(lines[j].strip().strip("*"))
                i = j + 1
            tabno += 1
            body.append(make_table(block, caption, tabno))
            continue

        if s.startswith("!["):
            m = re.match(r"!\[(.*)\]\((.*?)\)(\{[^}]*\})?$", s)
            if m:
                figno += 1
                body.append(make_figure(m.group(2), clean_caption(m.group(1)), figno))
                i += 1
                continue

        if s.startswith("- "):
            items = []
            while i < len(lines) and lines[i].strip().startswith("- "):
                items.append(conv(lines[i].strip()[2:]))
                i += 1
            body.append("\\begin{itemize}\n" + "\n".join("\\item " + it for it in items)
                        + "\n\\end{itemize}\n")
            continue

        if not s:
            i += 1
            continue

        para = [s]
        i += 1
        while i < len(lines):
            nxt = lines[i].strip()
            if (not nxt or nxt.startswith("#") or nxt.startswith("|")
                    or nxt.startswith("![") or nxt.startswith("- ") or nxt.startswith("*Table")):
                break
            para.append(nxt)
            i += 1
        body.append(conv(" ".join(para)) + "\n")

    if in_abstract:
        body.append("\\end{abstract}\n")

    preamble = r"""\documentclass[a4paper,UKenglish]{lipics-v2021}
% Official LIPIcs class, obtained from the Dagstuhl author kit
% (lipics-v2021 v2021.1.3, https://submission.dagstuhl.de/styles/download-tag/lipics/v2021.1.3/authors/zip).
\usepackage{booktabs}

\bibliographystyle{plainurl}

\title{When Distance-Aware Seeding Pays Off, and When It Reverses}
\subtitle{A 2,800-run comparison of four K-means initialisation strategies on synthetic and real instances}
\titlerunning{Distance-Aware Seeding: When It Pays Off}

\author{Nabil Emad Salah El-Sayed Negm}{Kafrelsheikh University, Faculty of Artificial Intelligence, Kafrelsheikh, Egypt}{}{}{}
\author{Omar Mohamed El-Sayed Mostafa El-Kenany}{Kafrelsheikh University, Faculty of Artificial Intelligence, Kafrelsheikh, Egypt}{}{}{}
\author{Somaya Hisham El-Sayed Ahmed Ali Gomaa}{Kafrelsheikh University, Faculty of Artificial Intelligence, Kafrelsheikh, Egypt}{}{}{}

\authorrunning{N. Emad, O. El-Kenany, and S. Hisham}

\Copyright{Nabil Emad Salah El-Sayed Negm, Omar Mohamed El-Sayed Mostafa El-Kenany, and Somaya Hisham El-Sayed Ahmed Ali Gomaa}

\ccsdesc[500]{Theory of computation~Unsupervised learning and clustering}
\ccsdesc[300]{Computing methodologies~Cluster analysis}

\keywords{k-means, seeding, K-means++, K-means\ensuremath{\|}, reproducibility, failure rate}

\relatedversion{}

\acknowledgements{This work was carried out as the Algorithms course project at the Faculty of Artificial Intelligence, Kafrelsheikh University, supervised by Dr.\ Fatma Talaat. The code, the run records and the scripts that regenerate every table and figure are in the public repository that accompanies this paper.}

%Editor-only macros:: begin (do not touch as author)
\EventEditors{}
\EventNoEds{0}
\EventLongTitle{Algorithms Course Project 2026}
\EventShortTitle{ACP 2026}
\EventAcronym{ACP 2026}
\DOIPrefix{}
\EventYear{2026}
\EventDate{December 2026}
\EventLocation{Kafrelsheikh, Egypt}
\EventLogo{}
\SeriesVolume{}
\ArticleNo{1}
%Editor-only macros:: end

\begin{document}

\setlength{\emergencystretch}{2em}

\maketitle

"""

    tail = "\n\\bibliography{refs}\n\n\\end{document}\n"
    tex = preamble + "\n".join(body) + tail
    os.makedirs(os.path.join(OUTDIR, "figures"), exist_ok=True)
    open(OUT, "w").write(tex)
    print("wrote", OUT, len(tex), "bytes;", tabno, "tables,", figno, "figures")
    print("sections:", sections)


if __name__ == "__main__":
    main()
