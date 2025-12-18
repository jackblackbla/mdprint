from __future__ import annotations

import os
import re
from pathlib import Path

DEFAULT_CSS = r"""
@media print {
    body { font-size: 10pt; }
    .no-print { display: none; }
    h1, h2 { page-break-after: avoid; }
    h3, h4 { page-break-after: avoid; }
    .page-break { page-break-before: always; }
}

@page {
    margin: 2cm;
}

body {
    font-family: 'Noto Sans KR', 'Malgun Gothic', 'Apple SD Gothic Neo', sans-serif;
    line-height: 1.8;
    max-width: 210mm;
    margin: 0 auto;
    padding: 20px 40px;
    color: #1a1a1a;
    background: #fff;
}

h1 {
    font-size: 1.8em;
    border-bottom: 3px solid #2c3e50;
    padding-bottom: 10px;
    margin-top: 40px;
    color: #2c3e50;
}

h2 {
    font-size: 1.3em;
    border-bottom: 2px solid #3498db;
    padding-bottom: 8px;
    margin-top: 35px;
    color: #2c3e50;
}

/* 번호 붙은 주요 섹션은 새 페이지에서 시작 */
h2[id^="1-"], h2[id^="2-"], h2[id^="3-"], h2[id^="4-"], h2[id^="5-"], h2[id^="6-"] {
    page-break-before: always;
    margin-top: 0;
    padding-top: 20px;
}

h3 {
    font-size: 1.1em;
    margin-top: 20px;
    color: #34495e;
    border-left: 4px solid #3498db;
    padding-left: 12px;
}

p {
    margin: 8px 0;
}

strong {
    color: #2980b9;
}

ul, ol {
    margin: 12px 0;
    padding-left: 25px;
}

li {
    margin: 6px 0;
}

hr {
    border: none;
    border-top: 1px solid #bdc3c7;
    margin: 25px 0;
}

/* 표 */
table.md-table {
    width: 100%;
    border-collapse: collapse;
    margin: 14px 0;
    font-size: 0.9em;
}

table.md-table th,
table.md-table td {
    border: 1px solid #bdc3c7;
    padding: 8px 10px;
    vertical-align: top;
}

table.md-table thead th {
    background: #f1f3f5;
    color: #2c3e50;
    font-weight: 700;
}

@media print {
    table.md-table { page-break-inside: avoid; }
}

/* 코드 */
pre {
    background: #f6f8fa;
    border: 1px solid #dee2e6;
    border-radius: 6px;
    padding: 10px 12px;
    overflow-x: auto;
    margin: 14px 0;
}

code {
    font-family: 'D2Coding', ui-monospace, Consolas, monospace;
    font-size: 0.9em;
    background: #f1f3f5;
    padding: 2px 5px;
    border-radius: 3px;
}

pre code {
    background: none;
    padding: 0;
}

/* 인용문 (권장 등) */
blockquote {
    background: #e8f4fd;
    border-left: 4px solid #3498db;
    margin: 14px 0;
    padding: 12px 16px;
    border-radius: 0 6px 6px 0;
    color: #2c3e50;
}

blockquote strong {
    color: #2980b9;
}

/* 목차 */
.toc-container {
    background: #f8f9fa;
    border: 1px solid #dee2e6;
    border-radius: 8px;
    padding: 20px 30px;
    margin: 0 0 30px 0;
    page-break-after: always;
}

.toc-container h2 {
    border: none;
    margin-top: 0;
    font-size: 1.3em;
    color: #2c3e50;
}

.toc {
    list-style: none;
    padding-left: 0;
    margin: 0;
}

.toc li {
    margin: 8px 0;
    padding: 4px 0;
    border-bottom: 1px dotted #dee2e6;
}

.toc li:last-child {
    border-bottom: none;
}

.toc a {
    color: #2980b9;
    text-decoration: none;
}

.toc a:hover {
    text-decoration: underline;
}

@media print {
    .toc-container {
        background: none;
        border: 1px solid #ccc;
        page-break-after: always;
    }
    .toc li {
        border-bottom: 1px dotted #999;
    }
}

/* 인쇄 버튼 */
.print-btn {
    position: fixed;
    top: 20px;
    right: 20px;
    background: #3498db;
    color: white;
    border: none;
    padding: 12px 24px;
    border-radius: 6px;
    cursor: pointer;
    font-size: 14px;
    font-weight: bold;
    box-shadow: 0 2px 8px rgba(0,0,0,0.2);
}

.print-btn:hover {
    background: #2980b9;
}
"""


def _escape_html(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _format_inline(text: str) -> str:
    text = re.sub(r"`(.+?)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*(.+?)\*", r"<em>\1</em>", text)
    return text


def _split_table_row(raw_line: str) -> list[str]:
    s = raw_line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [_format_inline(cell.strip()) for cell in s.split("|")]


def _is_table_separator_line(raw_line: str) -> bool:
    s = raw_line.strip()
    if "|" not in s:
        return False
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    parts = [p.strip() for p in s.split("|")]
    if len(parts) < 1:
        return False
    return all(re.fullmatch(r":?-{2,}:?", p) is not None for p in parts if p)


def _get_table_alignments(separator_line: str, column_count: int) -> list[str]:
    s = separator_line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    parts = [p.strip() for p in s.split("|")]
    aligns: list[str] = []
    for p in parts[:column_count]:
        if p.startswith(":") and p.endswith(":"):
            aligns.append("center")
        elif p.endswith(":"):
            aligns.append("right")
        elif p.startswith(":"):
            aligns.append("left")
        else:
            aligns.append("left")
    while len(aligns) < column_count:
        aligns.append("left")
    return aligns


def _is_table_row_line(raw_line: str) -> bool:
    s = raw_line.strip()
    if not s:
        return False
    if s.startswith("<"):
        return False
    return s.startswith("|") and s.endswith("|") and len(s) > 2


def markdown_to_html(md_content: str) -> str:
    lines = md_content.split("\n")
    result_lines: list[str] = []
    in_list = False
    list_type: str | None = None
    in_code_block = False
    code_lines: list[str] = []

    def close_list_if_open() -> None:
        nonlocal in_list, list_type
        if in_list and list_type:
            result_lines.append(f"</{list_type}>")
        in_list = False
        list_type = None

    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if stripped.startswith("```"):
            if in_code_block:
                code_html = _escape_html("\n".join(code_lines))
                result_lines.append(f"<pre><code>{code_html}</code></pre>")
                in_code_block = False
                code_lines = []
            else:
                close_list_if_open()
                in_code_block = True
                code_lines = []
            i += 1
            continue

        if in_code_block:
            code_lines.append(line)
            i += 1
            continue

        if stripped.startswith("> "):
            close_list_if_open()
            content = _format_inline(stripped[2:])
            result_lines.append(f"<blockquote>{content}</blockquote>")
            i += 1
            continue

        if stripped.startswith("### "):
            close_list_if_open()
            title = _format_inline(stripped[4:].strip())
            result_lines.append(f"<h3>{title}</h3>")
            i += 1
            continue
        if stripped.startswith("## "):
            close_list_if_open()
            title = _format_inline(stripped[3:].strip())
            result_lines.append(f"<h2>{title}</h2>")
            i += 1
            continue
        if stripped.startswith("# "):
            close_list_if_open()
            title = _format_inline(stripped[2:].strip())
            result_lines.append(f"<h1>{title}</h1>")
            i += 1
            continue

        if re.fullmatch(r"---+", stripped or ""):
            close_list_if_open()
            result_lines.append("<hr>")
            i += 1
            continue

        if i + 1 < len(lines) and _is_table_row_line(line) and _is_table_separator_line(
            lines[i + 1]
        ):
            close_list_if_open()
            header_cells = _split_table_row(line)
            alignments = _get_table_alignments(lines[i + 1], len(header_cells))

            table_lines: list[str] = []
            table_lines.append('<table class="md-table">')
            table_lines.append("  <thead>")
            table_lines.append("    <tr>")
            for idx, cell in enumerate(header_cells):
                align = alignments[idx] if idx < len(alignments) else "left"
                table_lines.append(f'      <th style="text-align:{align}">{cell}</th>')
            table_lines.append("    </tr>")
            table_lines.append("  </thead>")
            table_lines.append("  <tbody>")

            i += 2
            while i < len(lines) and _is_table_row_line(lines[i]) and not _is_table_separator_line(
                lines[i]
            ):
                row_cells = _split_table_row(lines[i])
                if len(row_cells) < len(header_cells):
                    row_cells.extend([""] * (len(header_cells) - len(row_cells)))
                table_lines.append("    <tr>")
                for idx, cell in enumerate(row_cells[: len(header_cells)]):
                    align = alignments[idx] if idx < len(alignments) else "left"
                    table_lines.append(f'      <td style="text-align:{align}">{cell}</td>')
                table_lines.append("    </tr>")
                i += 1

            table_lines.append("  </tbody>")
            table_lines.append("</table>")
            result_lines.extend(table_lines)
            continue

        if re.match(r"^\d+\.\s+", stripped):
            if not in_list or list_type != "ol":
                close_list_if_open()
                result_lines.append("<ol>")
                in_list = True
                list_type = "ol"
            content = re.sub(r"^\d+\.\s+", "", stripped)
            result_lines.append(f"  <li>{_format_inline(content)}</li>")
            i += 1
            continue

        if stripped.startswith("- "):
            if not in_list or list_type != "ul":
                close_list_if_open()
                result_lines.append("<ul>")
                in_list = True
                list_type = "ul"
            content = stripped[2:]
            result_lines.append(f"  <li>{_format_inline(content)}</li>")
            i += 1
            continue

        if in_list:
            close_list_if_open()
            continue

        if not stripped:
            result_lines.append("")
            i += 1
            continue

        if stripped.startswith("<"):
            result_lines.append(line)
            i += 1
            continue

        result_lines.append(f"<p>{_format_inline(line)}</p>")
        i += 1

    if in_code_block:
        code_html = _escape_html("\n".join(code_lines))
        result_lines.append(f"<pre><code>{code_html}</code></pre>")

    close_list_if_open()
    return "\n".join(result_lines)


def generate_toc(md_content: str) -> str:
    toc_items: list[str] = []
    for line in md_content.split("\n"):
        if line.startswith("## "):
            title = line.replace("## ", "").strip()
            if title == "목차":
                continue
            anchor = re.sub(r"[^\w\s-]", "", title).replace(" ", "-").lower()
            toc_items.append(f'<li><a href="#{anchor}">{title}</a></li>')
    return '<ul class="toc">' + "\n".join(toc_items) + "</ul>"


def add_anchors(html_content: str) -> str:
    def add_id(match: re.Match[str]) -> str:
        tag = match.group(1)
        title = match.group(2)
        anchor = re.sub(r"[^\w\s-]", "", title).replace(" ", "-").lower()
        return f'<{tag} id="{anchor}">{title}</{tag}>'

    return re.sub(r"<(h[23])>(.+?)</\1>", add_id, html_content)


def remove_markdown_toc(md_content: str) -> str:
    lines = md_content.split("\n")
    result: list[str] = []
    skip = False

    for line in lines:
        if line.strip() == "## 목차":
            skip = True
            continue
        if skip and line.startswith("## ") and line.strip() != "## 목차":
            skip = False
        if skip:
            continue
        result.append(line)

    return "\n".join(result)


def markdown_to_printable_html(
    md_content: str,
    *,
    title: str = "mdprint",
    include_toc: bool = True,
    extra_css: str = "",
) -> str:
    md_content = remove_markdown_toc(md_content)

    toc_html = generate_toc(md_content) if include_toc else ""
    body_html = add_anchors(markdown_to_html(md_content))

    toc_block = ""
    if include_toc:
        toc_block = f"""
    <div class="toc-container">
        <h2>목차</h2>
        {toc_html}
    </div>
"""

    css = DEFAULT_CSS + ("\n" + extra_css if extra_css else "")

    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <style>
{css}
    </style>
</head>
<body>
    <button class="print-btn no-print" onclick="window.print()">PDF로 저장</button>
{toc_block}
{body_html}
</body>
</html>
"""


def write_printable_html(html: str, output_path: os.PathLike[str] | str) -> Path:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")
    return output_path
