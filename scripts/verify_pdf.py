#!/usr/bin/env python3
"""pdf/ のPDFが csv/ のCSVと一致しているかを確認する。

PDFごとに、次の2点を確認する。
    1. ページ数が1である（A4横の1ページに収まっている）
    2. PDFから取り出した文字が、CSVの全セルを行の順に並べた文字と完全に一致する
       （全セルが含まれ、CSVにない文字が無く、セルが別の位置に入っていない）

文字の比較では、Unicode 正規化（NFKC）をしたうえで、空白と制御文字を除く。
PDFの文字には「⼒」「⾏」などの康熙部首が含まれ、英単語の間の空白が制御文字で出力されるため。

文字切れ・重なりは、この確認では分からない。PDFを画像にして目視で確認する
（CONTRIBUTING.md の「PDFの更新について」を参照）。

必要なもの: pypdf（pip install pypdf）

使い方:
    python3 scripts/verify_pdf.py
"""

import csv
import sys
import unicodedata
from pathlib import Path

try:
    from pypdf import PdfReader
except ImportError:
    sys.exit("pypdf が見つかりません。pip install pypdf でインストールしてください。")

ROOT = Path(__file__).resolve().parent.parent
CSV_DIR = ROOT / "csv"
PDF_DIR = ROOT / "pdf"


def normalize(text):
    """NFKC 正規化をして、空白と制御文字を除く。"""
    text = unicodedata.normalize("NFKC", text)
    return "".join(c for c in text if not c.isspace() and unicodedata.category(c)[0] != "C")


def csv_cells(path):
    """CSV の空でないセルを、行の順に正規化して返す。"""
    with open(path, encoding="utf-8", newline="") as f:
        return [normalize(c) for row in csv.reader(f) for c in row if c]


def pdf_text(reader):
    """PDF の全ページの文字を正規化して返す。"""
    return normalize("".join(page.extract_text() for page in reader.pages))


def describe_difference(cells, text):
    """CSV とPDFの文字が違うときに、違いの手がかりを返す。"""
    messages = []
    position = 0
    for cell in cells:
        found = text.find(cell, position)
        if found < 0:
            messages.append(f"  PDFに順番どおりに含まれないセル: {cell[:40]}")
        else:
            if found > position:
                messages.append(f"  CSVにない文字: {text[position:found][:40]}")
            position = found + len(cell)
    if position < len(text):
        messages.append(f"  末尾にCSVにない文字: {text[position:][:40]}")
    return messages or ["  違いの位置を特定できませんでした（セルの並び順が違う可能性があります）"]


def verify(name):
    """1つのPDFを確認し、問題の一覧を返す。"""
    problems = []
    reader = PdfReader(PDF_DIR / f"{name}.pdf")
    if len(reader.pages) != 1:
        problems.append(f"  ページ数が {len(reader.pages)} です（1ページに収まっていません）")
    cells = csv_cells(CSV_DIR / f"{name}.csv")
    text = pdf_text(reader)
    if text != "".join(cells):
        problems.append("  PDFの文字がCSVと一致しません")
        problems.extend(describe_difference(cells, text))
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
