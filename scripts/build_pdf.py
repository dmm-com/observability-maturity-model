#!/usr/bin/env python3
"""csv/ の2つのCSVから、pdf/ の閲覧用PDF（A4横・1ページ）を生成する。

CSVを正とし、PDFは派生物として扱う。CSVを HTML の表に変換し、Chrome（ヘッドレス）の
印刷機能でPDFにする。Python 標準ライブラリだけで動く。

使い方:
    python3 scripts/build_pdf.py

Chrome は次の順で探す。見つからない場合は、環境変数 CHROME に実行ファイルのパスを指定する。
    1. 環境変数 CHROME
    2. macOS・Windows の標準のインストール先の Google Chrome
    3. PATH 上の google-chrome・chromium など

動作を確認しているのは macOS だけである。Windows と Linux は、実機で確認していない。

PDFには、実行した環境のフォントが埋め込まれる。OS やフォントが違うと文字の幅が変わり、
1ページに収まらないことがある。その場合は scripts/verify_pdf.py が検出する
（CONTRIBUTING.md の「PDFの更新について」を参照）。
"""

import csv
import html
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV_DIR = ROOT / "csv"
PDF_DIR = ROOT / "pdf"

# 評価項目ごとの行の背景色（成熟度モデルの評価項目の順）。能力成熟度モデル統合（CMMI）の行は白。
ITEM_COLORS = ["#f4cccc", "#fce5cd", "#fff2cc", "#d9ead3", "#d0e0e3", "#c9daf8"]
HEADER_COLOR = "#666666"

# ファイルごとの設定。
#   widths: 列幅（%）。CSV の列の順
#   font_size: 文字サイズ（pt）。A4横の1ページに収まる大きさにする
#   row_colors: True なら評価項目ごとの行の背景色（ITEM_COLORS）にする
#   column_colors: 列ごとの背景色（CSV の列の順。空文字は色なし）。row_colors が True の行では、行の色を優先する
# CSV の行を増やして1ページに収まらなくなった場合は、font_size を下げるか widths を調整する。
# 1ページに収まっているかは scripts/verify_pdf.py で確認する。
TARGETS = {
    "observability-maturity-model": {
        "widths": [12, 7, 36, 45],
        "font_size": 5.0,
        "row_colors": True,
        "column_colors": ["", "", "", ""],
    },
    "improvement-action-plan": {
        "widths": [10, 7, 28, 28, 27],
        "font_size": 4.3,
        "row_colors": False,
        "column_colors": ["", "", "#c9daf8", "#d0e0e3", "#fce5cd"],
    },
}

CSS = """
@page {{ size: A4 landscape; margin: 6mm; }}
body {{
  margin: 0;
  font-family: "Hiragino Sans", "Yu Gothic", "Meiryo", "Noto Sans CJK JP", sans-serif;
  font-size: {font_size}pt;
  line-height: 1.25;
}}
table {{ border-collapse: collapse; width: 100%; table-layout: fixed; }}
td {{
  border: 0.5px solid #888;
  padding: 1px 2px;
  vertical-align: top;
  white-space: pre-line;
  overflow-wrap: anywhere;
}}
td.top {{ border: none; }}
td.title {{ font-weight: bold; font-size: 1.3em; }}
td.heading {{ font-weight: bold; }}
tr.header td {{
  background: {header_color};
  color: #fff;
  font-weight: bold;
  text-align: center;
  vertical-align: middle;
}}
td.name {{ font-weight: bold; }}
"""


def chrome_candidates():
    """Chrome の実行ファイルの候補のパスを、優先順に返す。"""
    candidates = [
        os.environ.get("CHROME"),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    ]
    # Windows の標準のインストール先（システム全体・ユーザー単位）
    for variable in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
        base = os.environ.get(variable)
        if base:
            candidates.append(str(Path(base) / "Google" / "Chrome" / "Application" / "chrome.exe"))
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome"):
        candidates.append(shutil.which(name))
    return candidates


def find_chrome():
    """Chrome の実行ファイルのパスを返す。"""
    for path in chrome_candidates():
        if path and Path(path).is_file() and os.access(path, os.X_OK):
            return path
    sys.exit("Chrome が見つかりません。環境変数 CHROME に実行ファイルのパスを指定してください。")


def read_rows(path):
    """CSV を行のリストとして読む（セル内の改行・カンマ・CRLF は csv モジュールが扱う）。"""
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.reader(f))


def split_table(rows):
    """行を、見出しより前の行（タイトル・定義）、見出し行、評価項目ごとの行のグループに分ける。

    見出し行は、全列に値がある最初の行。評価項目名は各グループの先頭行だけにある。
    """
    header_index = next(i for i, r in enumerate(rows) if all(r))
    groups = []
    for row in rows[header_index + 1 :]:
        if row[0] or not groups:
            groups.append([row])
        else:
            groups[-1].append(row)
    return rows[:header_index], rows[header_index], groups


def cell(text, css_class="", rowspan=1, background=""):
    """表のセルの HTML を返す。"""
    attrs = ""
    if css_class:
        attrs += f' class="{css_class}"'
    if rowspan > 1:
        attrs += f' rowspan="{rowspan}"'
    if background:
        attrs += f' style="background:{background}"'
    return f"<td{attrs}>{html.escape(text)}</td>"


def render_html(title, rows, config):
    """CSV の行から、印刷用の HTML を作る。"""
    widths = config["widths"]
    count = len(widths)
    top, header, groups = split_table(rows)

    out = [
        "<!doctype html>",
        '<meta charset="utf-8">',
        f"<title>{html.escape(title)}</title>",
        "<style>"
        + CSS.format(font_size=config["font_size"], header_color=HEADER_COLOR)
        + "</style>",
        "<table>",
        "".join(f'<col style="width:{w}%">' for w in widths),
    ]
    for i, row in enumerate(top):
        css_class = "top " + ("title" if i == 0 else "heading" if row[0].startswith("【") else "")
        out.append(f'<tr><td colspan="{count}" class="{css_class.strip()}">{html.escape(row[0])}</td></tr>')
    out.append('<tr class="header">' + "".join(cell(c) for c in header) + "</tr>")

    for group_index, group in enumerate(groups):
        # 先頭のグループは能力成熟度モデル統合（CMMI）で、色を付けない
        row_color = ""
        if config["row_colors"] and group_index > 0:
            row_color = ITEM_COLORS[(group_index - 1) % len(ITEM_COLORS)]
        for row_index, row in enumerate(group):
            cells = []
            if row_index == 0:
                cells.append(cell(group[0][0], "name", len(group), row_color))
            for column_index in range(1, count):
                background = row_color or config["column_colors"][column_index]
                cells.append(cell(row[column_index], background=background))
            out.append("<tr>" + "".join(cells) + "</tr>")
    out.append("</table>")
    return "\n".join(out)


def print_pdf(chrome, html_path, pdf_path, profile_dir):
    """Chrome（ヘッドレス）で HTML をPDFに印刷する。"""
    command = [
        chrome,
        "--headless",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--user-data-dir={profile_dir}",
        f"--print-to-pdf={pdf_path}",
        html_path.as_uri(),
    ]
    result = subprocess.run(command, capture_output=True, text=True, timeout=120)
    if result.returncode != 0 or not pdf_path.is_file():
        sys.exit(f"PDFの生成に失敗しました: {html_path.name}\n{result.stderr}")


def main():
    chrome = find_chrome()
    PDF_DIR.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        for name, config in TARGETS.items():
            rows = read_rows(CSV_DIR / f"{name}.csv")
            html_path = tmp_dir / f"{name}.html"
            pdf_path = tmp_dir / f"{name}.pdf"
            html_path.write_text(render_html(rows[0][0], rows, config), encoding="utf-8")
            print_pdf(chrome, html_path, pdf_path, tmp_dir / "chrome-profile")
            # 生成に成功したものだけを pdf/ に置く
            shutil.copyfile(pdf_path, PDF_DIR / f"{name}.pdf")
            print(f"生成しました: pdf/{name}.pdf")


if __name__ == "__main__":
    main()
