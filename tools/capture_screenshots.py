"""Capture the report/presentation screenshots with headless Google Chrome.

Usage:  python tools/capture_screenshots.py [base_url]      (default http://127.0.0.1:8000)
The app must be running.  Every screenshot is a URL-addressable view (hash route + parameters).
"""
import os
import shutil
import subprocess
import sys
import tempfile

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Screenshots")

SHOTS = [  # (file, route, width, height)
    ("01_dashboard", "#/dashboard", 1440, 1180),
    ("02_editor_mealy", "#/editor", 1440, 900),
    ("03_editor_moore", "#/editor?ex=moore-traffic-light", 1440, 900),
    ("04_simulate_mealy_step", "#/simulate?input=1010101&step=5", 1440, 1180),
    ("05_simulate_moore_compare", "#/simulate?ex=moore-turnstile&input=coin push coin coin&compare=1", 1440, 1500),
    ("06_convert_mealy_to_moore", "#/convert?ex=mealy-vending", 1440, 1300),
    ("07_minimize", "#/minimize?ex=mealy-redundant", 1440, 1350),
    ("08_equivalence_counterexample", "#/equivalence?ex=mealy-seq101&bex=mealy-parity", 1440, 1500),
    ("09_equivalence_proven", "#/equivalence?ex=mealy-vending&auto=1", 1440, 1200),
    ("10_analysis", "#/analysis?ex=mealy-redundant", 1440, 1350),
    ("11_logic", "#/logic?ex=moore-seq1011", 1440, 1400),
    ("12_fa_toolkit", "#/toolkit", 1440, 1500),
    ("13_realworld", "#/realworld", 1440, 1900),
    ("14_quiz", "#/quiz", 1440, 1000),
    ("15_test_lab", "#/lab", 1440, 1000),
    ("16_theory_about", "#/theory", 1440, 1500),
    ("17_dashboard_light", "#/dashboard?theme=light", 1440, 1180),
]

def main():
    os.makedirs(OUT, exist_ok=True)
    for name, route, w, h in SHOTS:
        prof = tempfile.mkdtemp(prefix="chrome-prof-")
        path = os.path.join(OUT, name + ".png")
        cmd = [CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--window-size={w},{h}",
               "--virtual-time-budget=9000", f"--user-data-dir={prof}", f"--screenshot={path}", BASE + "/" + route]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
        shutil.rmtree(prof, ignore_errors=True)
        print(("ok  " if os.path.exists(path) else "FAIL"), name)

if __name__ == "__main__":
    main()
