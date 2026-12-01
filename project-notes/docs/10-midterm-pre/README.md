# Mid-term presentation (19 Nov 2026)

At most 5 minutes, plus 3 minutes of questions (speakers: Fangxing Liu, David Welzien). Baseline → ArcFable → ArcFlash → ArcZenith.

| File | What |
|---|---|
| `main.tex` | The deck: Beamer, Madrid theme (default blue palette), 11 slides (title, journey, task, baseline, ArcFable, ArcFlash, architecture, recipe, results, future work, thank-you) + 2 backup slides; yellow rubric boxes switch off with `\rubrfalse`; the agent name is set once in `\agentname`. Self-contained: every diagram and chart is TikZ/pgfplots, no image files. |
| `main.pdf` | The compiled deck. |
| `overleaf-main.zip` | `main.tex` + `notes.md` (final version, rubric boxes on), for Overleaf: New Project → Upload Project, compiler pdfLaTeX (the default). |
| `notes.md` | Read-aloud manuscript (about 700 words, slide numbers as in the footer), "under the hood" notes per slide, likely questions. |

Build locally: `latexmk -pdf main.tex` (TeX Live 2024; packages: fontawesome5, pgfplots, appendixnumberbeamer). Clean up with `latexmk -c`.

All numbers come from the graded runs: ArcZenith in `../9-arczenith/README.md` section 6, earlier runs in `../key-insights.md` section 6.
