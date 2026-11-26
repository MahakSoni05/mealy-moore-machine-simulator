# Third-party components

| Component | Version | License | Use |
|---|---|---|---|
| [Cytoscape.js](https://js.cytoscape.org/) | 3.30.2 | MIT, (c) 2016-2024 The Cytoscape Consortium | Interactive diagram rendering. Vendored unmodified in `SourceCode/public/vendor/cytoscape.min.js` (the licence text is in the file header). |
| [Flask](https://flask.palletsprojects.com/) | 3.1.3 | BSD-3-Clause | HTTP API / local server (runtime dependency). |
| pytest, python-docx, python-pptx, matplotlib, Pillow | see `requirements-dev.txt` | MIT / BSD / PSF-style | Development only: tests, report, slides, figures. |

JFLAP (not bundled) is mentioned only as a cross-checking tool; the `.jff` import/export is an independent implementation.
