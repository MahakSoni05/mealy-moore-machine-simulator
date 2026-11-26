# TestCases

| Item | What it is |
|---|---|
| `test_*.py`, `conftest.py` | pytest suite (195 tests) — run `pytest TestCases -q` from the project root |
| `pytest_log.txt` | verbose log of the last full run (evidence: every test name and PASSED) |
| `test_evidence.csv / .md / .json` | Expected-vs-actual table (26 scenario checks) used in the report; regenerate with `python tools/make_test_evidence.py` |
| `example_machines/*.json` | the 13 built-in machines as importable machine definitions (use *Load* in the app) |
| `sample_batches/*.csv` | ready-made `input,expected` files for the *Test Lab* batch runner (include ε, single symbols, a demo string and an invalid-symbol case) |

Test IDs T01–T84 are referenced in the test docstrings and in the report (Section VI, Appendix A).
