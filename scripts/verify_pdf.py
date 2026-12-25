#!/usr/bin/env python3
"""pdf/ のPDFが csv/ のCSVと一致しているかを確認する。

PDFごとに、次の2点を確認する。
    1. ページ数が1である（A4横の1ページに収まっている）
    2. PDFから取り出した文字が、CSVの全セルを行の順に並べた文字と完全に一致する
       （全セルが含まれ、CSVにない文字が無く、セルが別の位置に入っていない）

文字の比較では、空白だけを除き、Unicode 正規化はしない。見た目は同じでも、「用」が康熙部首の
「⽤」（U+2F64）になっているPDFは、Chrome のPDFビューアで検索できないため、不一致として
検出する（scripts/build_pdf.py が生成時に直す）。

文字切れ・重なりは、この確認では分からない。PDFを画像にして目視で確認する
（CONTRIBUTING.md の「PDFの更新について」を参照）。

必要なもの: pypdf（pip install pypdf）

使い方:
    python3 scripts/verify_pdf.py
"""

import csv
import difflib
import sys
from pathlib import Path

try:
    from pypdf import PdfReader
except ImportError:
    sys.exit("pypdf が見つかりません。pip install pypdf でインストールしてください。")

ROOT = Path(__file__).resolve().parent.parent
CSV_DIR = ROOT / "csv"
PDF_DIR = ROOT / "pdf"


def normalize(text):
    """空白（改行を含む）だけを除く。文字の種類は変えない。"""
    return "".join(c for c in text if not c.isspace())


def csv_cells(path):
    """CSV の空でないセルを、行の順に、空白を除いて返す。"""
    with open(path, encoding="utf-8", newline="") as f:
        return [normalize(c) for row in csv.reader(f) for c in row if c]


def pdf_text(reader):
    """PDF の全ページの文字を、空白を除いて返す。"""
    return normalize("".join(page.extract_text() for page in reader.pages))


def describe_difference(expected, actual):
    """CSV（expected）とPDF（actual）の文字が違うときに、違いの手がかりを返す。"""
    matcher = difflib.SequenceMatcher(None, expected, actual, autojunk=False)
    differences = [op for op in matcher.get_opcodes() if op[0] != "equal"]
    messages = [f"  違う箇所: {len(differences)} 箇所（CSV {len(expected)} 文字、PDF {len(actual)} 文字）"]
    for _, i1, i2, j1, j2 in differences[:5]:
        csv_text, pdf_text_ = expected[i1:i2], actual[j1:j2]
        messages.append(
            f"  CSV「{csv_text[:20]}」{codepoints(csv_text)} → PDF「{pdf_text_[:20]}」{codepoints(pdf_text_)}"
        )
    if len(differences) > 5:
        messages.append("  （以降の違いは省略）")
    return messages


def codepoints(text):
    """文字列の先頭の数文字のコードポイントを、U+XXXX の形で返す。"""
    return " ".join(f"U+{ord(c):04X}" for c in text[:4])


def verify(name):
    """1つのPDFを確認し、問題の一覧を返す。"""
    problems = []
    reader = PdfReader(PDF_DIR / f"{name}.pdf")
    if len(reader.pages) != 1:
        problems.append(f"  ページ数が {len(reader.pages)} です（1ページに収まっていません）")
    cells = csv_cells(CSV_DIR / f"{name}.csv")
    expected = "".join(cells)
    text = pdf_text(reader)
    if text != expected:
        problems.append("  PDFの文字がCSVと一致しません")
        problems.extend(describe_difference(expected, text))
    return problems, len(cells)


def main():
    failed = False
    for csv_path in sorted(CSV_DIR.glob("*.csv")):
        name = csv_path.stem
        if not (PDF_DIR / f"{name}.pdf").is_file():
            print(f"NG pdf/{name}.pdf がありません")
            failed = True
            continue
        problems, cell_count = verify(name)
        if problems:
            failed = True
            print(f"NG pdf/{name}.pdf")
            print("\n".join(problems))
        else:
            print(f"OK pdf/{name}.pdf（1ページ、CSVの全 {cell_count} セルが順番どおりに一致）")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
