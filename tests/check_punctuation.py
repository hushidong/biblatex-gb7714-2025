"""Run with python3 tests/check_punctuation.py (XeLaTeX, latexmk, Biber, Poppler)."""
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
DOCUMENT = r"""
\documentclass[fontset=fandol]{ctexart}
\usepackage[paperwidth=36cm,margin=2cm]{geometry}
\usepackage[backend=biber,style=STYLE,gbpunctwidth=WIDTH]{biblatex}
\addbibresource{example2025.bib}
\addbibresource{sample.bib}
\begin{document}
\nocite{中华医学会湖北分会1984----,中国图书馆学会1957--1990--,web,art,eng}
\printbibliography
\end{document}
"""
SAMPLE = """
@online{web,author={张三},title={网页标题},date={2025-12-20},
  urldate={2026-01-02},url={https://example.org}}
@article{art,author={张三},title={期刊论文},journal={中文期刊},year={2025}}
@article{eng,author={Smith, Jane},title={Article title},journal={Journal},year={2025}}
"""


def check(case):
    style, width = case
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for name in (style + ".bbx", style + ".cbx", "example2025.bib"):
            shutil.copyfile(ROOT / name, work / name)
        (work / "sample.bib").write_text(SAMPLE, encoding="utf-8")
        (work / "sample.tex").write_text(
            DOCUMENT.replace("STYLE", style).replace("WIDTH", width), encoding="utf-8")
        build = subprocess.run(["latexmk", "-norc", "-xelatex", "-halt-on-error",
                        "-interaction=nonstopmode", "sample.tex"], cwd=work,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if build.returncode:
            print(style, width, build.stdout.decode(errors="replace")[-2000:])
            return False
        text = subprocess.check_output(["pdftotext", "-layout", "sample.pdf", "-"],
                                       cwd=work, encoding="utf-8")
    # Preserve whitespace: dropping it would hide the regression in issue 4.
    dot = "．" if width in ("bylan", "full") else ". "
    english = "．" if width == "full" else ". "
    date_sep = "-" if width == "half" else "–"
    expected = ["临床内科杂志[J]" + dot + "1984", "图书馆学通讯[J]" + dot + "1957",
                "期刊论文[J]" + dot + "中文期刊", "Article title[J]" + english + "Journal",
                date_sep.join(("2025", "12", "20")), date_sep.join(("2026", "01", "02"))]
    missing = [part for part in expected if part not in text]
    print(style, width, "missing " + repr(missing) if missing else "PASS", flush=True)
    return not missing


if __name__ == "__main__":
    cases = product(("gb7714-2025", "gb7714-2025ay"), ("half", "mixed", "full", "bylan"))
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(check, cases))
    raise SystemExit(0 if all(results) else 1)
