# What is in this folder

| file | what it is | built from |
| --- | --- | --- |
| `paper.pdf` | the paper, LIPIcs style, 11 pages of body plus references | `paper/paper.md` via `scripts/make_lipics.py` and `pdflatex` |
| `deck.pdf` | the 14-slide presentation for the 10-minute session, with speaker notes | `deck/build_deck_v2.py` |

The same paper is also built as `paper/paper.docx` (Word) and `paper/paper.pdf`
(A4, from the Word source), and the deck as `deck/KMeans_Seeding_Deck.pptx`.
Every number in both documents comes from `results/`, which `make all` regenerates.
