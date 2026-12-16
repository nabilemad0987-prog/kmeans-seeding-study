LIPIcs version of "When Distance-Aware Seeding Pays Off, and When It Reverses"
=============================================================================

Compile
-------
    pdflatex kmeans_lipics
    bibtex   kmeans_lipics
    pdflatex kmeans_lipics
    pdflatex kmeans_lipics

Files
-----
    kmeans_lipics.tex   the article (single file, as LIPIcs requires)
    refs.bib            BibTeX database, 14 entries, real fields
    figures/            the four figures, unchanged from the DOCX version
    lipics-v2021.cls    official LIPIcs class, v3.1.3 (2023/05/12)
    cc-by.pdf, lipics-logo-bw.pdf, orcid.pdf   class assets

Class provenance
----------------
lipics-v2021 v2021.1.3, downloaded from the Dagstuhl author kit:
https://submission.dagstuhl.de/styles/download-tag/lipics/v2021.1.3/authors/zip
(The file name in the kit is lipics-v2021-authors.zip.) The class is also
mirrored at https://github.com/dagstuhl-publishing/styles.

Notes on the build
------------------
1. The class option thm-restate was dropped; the paper has no restatable
   theorems, and thm-restate.sty is not installed here.
2. Packages missing from this machine's TeX Live were fetched from the TeX Live
   network archive (https://mirror.ctan.org/systems/texlive/tlnet/archive/) into
   a user tree (~/texmf): microtype, booktabs, xcolor, multirow,
   threeparttable, listings, lineno, totpages, colorprofiles, caption,
   subcaption, soul, fontawesome5, etoolbox, xstring, comment, infwarerr,
   pdftexcmds, everyshi, urlbst (for plainurl.bst). No package was replaced by
   a substitute and nothing was edited.
3. \DOIPrefix{} is set empty so that the class does not print a DOI line.
   Left at its default, the class prints 10.4230/LIPIcs.ACP.2026.1, which would
   be an invented identifier for a course submission. Remove that line if the
   paper is ever actually published.
4. The LIPIcs event metadata block is filled with the course itself
   (Algorithms Course Project 2026, ACP 2026, Kafrelsheikh, Egypt) because the
   class prints those fields in the running footer and in the copyright block.
5. The running author head is "N. Emad, O. El-Kenany, and S. Hisham". Confirm
   the surname forms before submission; the full names are in \author and
   \Copyright.
