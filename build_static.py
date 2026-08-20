"""
build_static.py
Regenerates the read-only GitHub Pages snapshot in docs/ from an Excel
workbook. Run this locally whenever you want the public github.io page
to show newer data; it does NOT run automatically and does NOT touch
the live Flask app's cache/uploads.

Usage:
    python3 build_static.py path/to/workbook.xlsx

If no path is given, it looks for a file matching *.xlsx in uploads/.
"""
import sys
import os
import json
import glob
import shutil
from datetime import datetime

from parser import parse_workbook

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOCS_DIR = os.path.join(BASE_DIR, "docs")


def find_workbook():
    candidates = glob.glob(os.path.join(BASE_DIR, "uploads", "*.xlsx"))
    if candidates:
        return sorted(candidates)[-1]
    raise SystemExit(
        "No workbook given and none found in uploads/. "
        "Usage: python3 build_static.py path/to/workbook.xlsx"
    )


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else find_workbook()
    print(f"Parsing {path} ...")
    data = parse_workbook(path)
    data["meta"] = {
        "source_file": os.path.basename(path),
        "uploaded_at": datetime.now().isoformat(),
        "uploaded_by": "static-build",
    }

    os.makedirs(os.path.join(DOCS_DIR, "static", "js"), exist_ok=True)
    os.makedirs(os.path.join(DOCS_DIR, "static", "css"), exist_ok=True)

    data_js_path = os.path.join(DOCS_DIR, "static", "js", "data.js")
    with open(data_js_path, "w") as f:
        f.write("// Auto-generated snapshot for the static GitHub Pages demo.\n")
        f.write("// Regenerate with: python3 build_static.py\n")
        f.write("window.FARM_DATA = ")
        json.dump(data, f, indent=2, default=str)
        f.write(";\n")
    print(f"Wrote {data_js_path}")

    # keep the static site's CSS/JS in sync with the live app's copies
    shutil.copy(
        os.path.join(BASE_DIR, "static", "css", "style.css"),
        os.path.join(DOCS_DIR, "static", "css", "style.css"),
    )
    shutil.copy(
        os.path.join(BASE_DIR, "static", "js", "dashboard-static.js"),
        os.path.join(DOCS_DIR, "static", "js", "dashboard-static.js"),
    )
    print("Synced style.css and dashboard-static.js into docs/static/")
    print("Done. Commit and push docs/ to update the GitHub Pages site.")


if __name__ == "__main__":
    main()
