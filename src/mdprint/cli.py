from __future__ import annotations

import argparse
import os
import sys
import webbrowser
from pathlib import Path

from .renderer import markdown_to_printable_html, write_printable_html


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mdprint",
        description="마크다운을 인쇄(PDF 저장)하기 좋은 HTML로 변환합니다.",
    )
    parser.add_argument("input", help="입력 마크다운 파일 경로")
    parser.add_argument(
        "-o",
        "--output",
        help="출력 HTML 파일 경로 (기본: 입력 파일명 + .html)",
        default=None,
    )
    parser.add_argument("--title", help="HTML <title> 값", default=None)
    parser.add_argument("--no-toc", help="목차 생성 비활성화", action="store_true")
    parser.add_argument(
        "--css",
        help="추가 CSS 파일 경로(기본 스타일 뒤에 덧붙임)",
        default=None,
    )
    parser.add_argument("--open", help="생성 후 브라우저에서 열기", action="store_true")
    parser.add_argument("--encoding", help="입력 파일 인코딩", default="utf-8")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    input_path = Path(args.input).expanduser()
    if not input_path.exists():
        print(f"파일을 찾을 수 없음: {input_path}", file=sys.stderr)
        return 2

    output_path: Path
    if args.output:
        output_path = Path(args.output).expanduser()
    else:
        output_path = input_path.with_suffix(".html")

    extra_css = ""
    if args.css:
        css_path = Path(args.css).expanduser()
        if not css_path.exists():
            print(f"CSS 파일을 찾을 수 없음: {css_path}", file=sys.stderr)
            return 2
        extra_css = css_path.read_text(encoding="utf-8")

    md_content = input_path.read_text(encoding=args.encoding)
    title = args.title or input_path.stem

    html = markdown_to_printable_html(
        md_content,
        title=title,
        include_toc=not args.no_toc,
        extra_css=extra_css,
    )
    write_printable_html(html, output_path)

    print(f"입력: {input_path.name}")
    print(f"출력: {output_path.name}")

    if args.open:
        webbrowser.open(f"file://{os.path.abspath(output_path)}")

    return 0
