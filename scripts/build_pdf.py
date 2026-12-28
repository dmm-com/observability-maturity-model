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

Chrome が出力するPDFは、フォントによって「用」「行」などの文字が、見た目は同じ康熙部首
（U+2F64 など）として記録される。この状態のPDFは、Chrome のPDFビューアで「自動」などの語を
検索できない（Acrobat では検索できる）。また、英単語の間の空白が制御文字（U+0001）として
記録される。このため、生成後に、PDFの文字の対応表（ToUnicode）を書き換えて、通常の漢字と
空白に直す（fix_text_mapping）。表示は変わらない。
"""

import bisect
import csv
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import zlib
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

# 文字の対応表（ToUnicode）で、通常の漢字に直す対象。CJK 部首補助と康熙部首
RADICAL_RANGES = ((0x2E80, 0x2EFF), (0x2F00, 0x2FDF))
CMAP_SECTION = re.compile(r"(\d+) begin(bfchar|bfrange)\n(.*?)end\2\n", re.S)


def fix_char(char):
    """対応表の文字を、通常の文字に直す。康熙部首・部首補助は NFKC で対応する漢字に、U+0001 は空白にする。"""
    code = ord(char)
    if code == 0x01:
        return " "
    if any(low <= code <= high for low, high in RADICAL_RANGES):
        normalized = unicodedata.normalize("NFKC", char)
        if len(normalized) == 1:
            return normalized
    return char


def fix_destination(destination_hex):
    """対応表の変換先（UTF-16BE の16進数）を直す。"""
    text = bytes.fromhex(destination_hex).decode("utf-16-be")
    return "".join(fix_char(c) for c in text).encode("utf-16-be").hex().upper()


def cmap_sections(kind, entries):
    """対応表の bfchar・bfrange のセクションを書き出す（1セクション100件まで）。"""
    out = []
    for i in range(0, len(entries), 100):
        chunk = entries[i : i + 100]
        lines = "".join(" ".join(f"<{x}>" for x in entry) + "\n" for entry in chunk)
        out.append(f"{len(chunk)} begin{kind}\n{lines}end{kind}\n")
    return "".join(out)


def fix_cmap(text):
    """ToUnicode の対応表の文字列を、通常の漢字と空白を返すように書き換える。"""
    chars, ranges = [], []
    matches = list(CMAP_SECTION.finditer(text))
    if not matches:
        raise ValueError("対応表に bfchar・bfrange がありません")
    for match in matches:
        for line in match.group(3).splitlines():
            parts = re.findall(r"<([0-9A-Fa-f]+)>", line)
            if match.group(2) == "bfchar" and len(parts) == 2:
                chars.append((parts[0], fix_destination(parts[1])))
            elif match.group(2) == "bfrange" and len(parts) == 3:
                low, high, destination = parts
                count = int(high, 16) - int(low, 16) + 1
                base = int(destination, 16)
                simple = len(destination) == 4 and base + count <= 0xD800
                if simple and any(fix_char(chr(base + i)) != chr(base + i) for i in range(count)):
                    # 範囲の途中に直す文字がある場合は、1文字ずつの対応に展開する
                    for i in range(count):
                        source = f"{int(low, 16) + i:0{len(low)}X}"
                        chars.append((source, fix_destination(f"{base + i:04X}")))
                else:
                    ranges.append((low, high, destination))
            else:
                raise ValueError(f"対応表の行を解釈できません: {line!r}")
    head = text[: matches[0].start()]
    tail = text[matches[-1].end() :]
    return head + cmap_sections("bfchar", chars) + cmap_sections("bfrange", ranges) + tail


def fix_text_mapping(data):
    """PDF（バイト列）の文字の対応表（ToUnicode）を書き換え、xref を作り直したPDFを返す。

    Chrome が出力するPDFは、旧形式の xref を1つだけ持ち、オブジェクトストリームを使わない。
    この形式であることを確認できない場合は、書き換えずにエラーにする。
    """
    xref_match = re.search(rb"\nxref\n0 (\d+)\n", data)
    start_match = re.search(rb"startxref\n(\d+)\n%%EOF\s*$", data)
    if not xref_match or not start_match or b"/ObjStm" in data or data.count(b"\nxref\n") != 1:
        sys.exit("想定外のPDFの構造です（旧形式の xref が1つのPDFだけに対応しています）。")
    xref_start = xref_match.start() + 1
    if int(start_match.group(1)) != xref_start:
        sys.exit("PDFの xref の位置が startxref と一致しません。")

    edits = []  # (置き換える範囲の開始, 終了, 置き換え後のバイト列)
    for number in sorted({int(n) for n in re.findall(rb"/ToUnicode (\d+) 0 R", data)}):
        match = re.search(rb"\n%d 0 obj\n<<([^>]*)>> stream\n" % number, data)
        length = re.search(rb"/Length (\d+)", match.group(1)) if match else None
        if not match or not length or b"/FlateDecode" not in match.group(1):
            sys.exit(f"ToUnicode（オブジェクト {number}）の形式が想定と違います。")
        start = match.end()
        end = start + int(length.group(1))
        if data[end : end + 10] != b"\nendstream":
            sys.exit(f"ToUnicode（オブジェクト {number}）のストリームの長さが想定と違います。")
        fixed = fix_cmap(zlib.decompress(data[start:end]).decode("ascii"))
        compressed = zlib.compress(fixed.encode("ascii"))
        dictionary = re.sub(rb"/Length \d+", b"/Length %d" % len(compressed), match.group(1))
        edits.append((match.start(1), end, dictionary + b">> stream\n" + compressed))

    # 置き換えた範囲より後ろのオブジェクトは、位置がずれる。ずれた量を、xref に反映する
    starts = [e[0] for e in edits]
    shifts, total = [], 0
    for start, end, replacement in edits:
        total += len(replacement) - (end - start)
        shifts.append(total)

    def new_offset(old_offset):
        index = bisect.bisect_left(starts, old_offset)
        return old_offset + (shifts[index - 1] if index else 0)

    pieces, position = [], 0
    for start, end, replacement in edits:
        pieces.append(data[position:start])
        pieces.append(replacement)
        position = end
    pieces.append(data[position:])
    result = b"".join(pieces)

    count = int(xref_match.group(1))
    table_start = xref_match.end()
    entries = []
    for i in range(count):
        entry = data[table_start + 20 * i : table_start + 20 * (i + 1)]
        if len(entry) != 20 or entry[17:18] not in (b"n", b"f"):
            sys.exit("PDFの xref の形式が想定と違います。")
        if entry[17:18] == b"n":
            entry = b"%010d" % new_offset(int(entry[:10])) + entry[10:]
        entries.append(entry)
    new_table_start = new_offset(table_start)
    result = result[:new_table_start] + b"".join(entries) + result[new_table_start + 20 * count :]
    result = re.sub(
        rb"startxref\n\d+\n%%EOF\s*$", b"startxref\n%d\n%%%%EOF\n" % new_offset(xref_start), result
    )

    # 全オブジェクトの位置が、xref の記録と一致することを確認する
    for i, entry in enumerate(entries):
        if entry[17:18] == b"n" and not result.startswith(b"%d 0 obj\n" % i, int(entry[:10])):
            sys.exit(f"書き換え後のPDFで、オブジェクト {i} の位置が xref と一致しません。")
    return result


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
            pdf_path.write_bytes(fix_text_mapping(pdf_path.read_bytes()))
            # 生成に成功したものだけを pdf/ に置く
            shutil.copyfile(pdf_path, PDF_DIR / f"{name}.pdf")
            print(f"生成しました: pdf/{name}.pdf")


if __name__ == "__main__":
    main()
