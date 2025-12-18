# mdprint
Markdown → 인쇄용 PDF(브라우저 인쇄) 변환기. 마크다운 작업명세서를 **인쇄(PDF 저장)하기 좋은 HTML**로 변환하는 파이썬 라이브러리/CLI 입니다.

- 표/코드블록/인용문/리스트/제목 변환
- H2 기준 목차 자동 생성
- 브라우저에서 `PDF로 저장`(인쇄) 버튼 제공

## 설치

GitHub에서 바로 설치:

```bash
pip install git+https://github.com/jackblackbla/mdprint.git
```

## CLI 사용법

```bash
mdprint 입력.md -o 출력.html --open
```

옵션:

- `-o, --output`: 출력 HTML 경로 (기본: 입력 파일명 + `.html`)
- `--title`: HTML `<title>` 지정
- `--no-toc`: 목차 생성 비활성화
- `--css`: 추가 CSS 파일 경로(기본 스타일 뒤에 덧붙임)
- `--open`: 생성 후 브라우저로 열기

## 라이브러리 사용법

```python
from mdprint import markdown_to_printable_html

html = markdown_to_printable_html(md_content, title="작업명세서")
```

## 개발

```bash
python -m pip install -e .
python -m mdprint 예시.md --open
```

## 라이선스

`LICENSE` 참고 (MIT)
