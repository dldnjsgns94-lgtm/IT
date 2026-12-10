"""links.txt 를 읽어 상품별 이동 페이지를 _site 폴더에 만든다.

사용법:  python build.py
- _site/<이름>/index.html : 쿠팡으로 넘어가는 이동 페이지 (GitHub Pages에 올라감)
- 링크목록.html            : 만든 주소를 모아 보는 내 컴퓨터 전용 페이지 (올라가지 않음)
"""
import html
import json
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).parent
SITE = ROOT / "_site"

REDIRECT_PAGE = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="robots" content="noindex, nofollow">
<meta name="referrer" content="no-referrer">
<title>{heading}</title>
<style>
body {{ font-family: -apple-system, "Malgun Gothic", sans-serif; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; background: #fff; }}
.box {{ text-align: center; padding: 0 20px; }}
.loader {{ width: 30px; height: 30px; border: 3px solid #f3f3f3; border-top: 3px solid #007aff; border-radius: 50%; animation: spin 1s linear infinite; margin: 0 auto 20px; }}
@keyframes spin {{ to {{ transform: rotate(360deg); }} }}
h1 {{ font-size: 20px; color: #1d1d1f; }}
p {{ color: #86868b; font-size: 14px; }}
a.go {{ display: inline-block; margin-top: 12px; padding: 10px 22px; border-radius: 8px; background: #007aff; color: #fff; text-decoration: none; font-size: 14px; }}
</style>
</head>
<body>
<div class="box">
<div class="loader"></div>
<h1>{heading}</h1>
<p>{message}</p>
<a class="go" id="go" href="#" rel="nofollow noopener">바로 이동</a>
</div>
<script>
var target = {target_json};
document.getElementById("go").href = target;
setTimeout(function () {{ window.location.replace(target); }}, {delay_ms});
</script>
</body>
</html>
"""

BLANK_PAGE = """<!DOCTYPE html>
<html lang="ko"><head><meta charset="UTF-8"><meta name="robots" content="noindex">
<title>페이지</title></head><body></body></html>
"""

LIST_PAGE = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<title>내 링크 목록</title>
<style>
body {{ font-family: "Malgun Gothic", sans-serif; max-width: 900px; margin: 30px auto; padding: 0 16px; color: #1d1d1f; }}
h1 {{ font-size: 22px; }}
.note {{ color: #86868b; font-size: 13px; }}
input {{ width: 100%; padding: 10px; font-size: 14px; margin: 12px 0; box-sizing: border-box; }}
table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
td, th {{ padding: 8px; border-bottom: 1px solid #eee; text-align: left; word-break: break-all; }}
button {{ padding: 6px 12px; border: 0; border-radius: 6px; background: #007aff; color: #fff; cursor: pointer; white-space: nowrap; }}
button.done {{ background: #34c759; }}
.warn {{ background: #fff4e5; padding: 10px; border-radius: 6px; font-size: 13px; }}
</style>
</head>
<body>
<h1>내 링크 목록 ({count}개)</h1>
<p class="note">이 파일은 내 컴퓨터에만 있습니다. 복사 버튼을 눌러 블로그에 붙여 넣으세요.</p>
{warning}
<input id="q" placeholder="상품명 검색">
<table>
<thead><tr><th>이름</th><th>블로그에 넣을 주소</th><th></th><th>도착지</th></tr></thead>
<tbody id="rows">
{rows}
</tbody>
</table>
<script>
document.getElementById("q").addEventListener("input", function () {{
  var q = this.value.toLowerCase();
  document.querySelectorAll("#rows tr").forEach(function (tr) {{
    tr.style.display = tr.dataset.name.toLowerCase().indexOf(q) >= 0 ? "" : "none";
  }});
}});
document.querySelectorAll("button[data-url]").forEach(function (b) {{
  b.addEventListener("click", function () {{
    navigator.clipboard.writeText(b.dataset.url).then(function () {{
      b.textContent = "복사됨"; b.classList.add("done");
      setTimeout(function () {{ b.textContent = "복사"; b.classList.remove("done"); }}, 1200);
    }});
  }});
}});
</script>
</body>
</html>
"""


def fail(msg):
    print("[오류] " + msg)
    sys.exit(1)


def read_links():
    links = []
    seen = {}
    for no, raw in enumerate((ROOT / "links.txt").read_text(encoding="utf-8-sig").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "|" not in line:
            fail(f"links.txt {no}번째 줄: '이름 | 링크' 형식이 아닙니다 -> {line}")
        name, url = (part.strip() for part in line.rsplit("|", 1))
        if not name or not url:
            fail(f"links.txt {no}번째 줄: 이름이나 링크가 비어 있습니다.")
        if not re.match(r"^https://[^\s\"'<>]+$", url):
            fail(f"links.txt {no}번째 줄: 링크는 https:// 로 시작해야 합니다 -> {url}")
        slug = re.sub(r"\s+", "-", name)
        slug = re.sub(r"[\\/:*?\"<>|#%&+.]", "", slug).strip("-")
        if not slug:
            fail(f"links.txt {no}번째 줄: 이름에 쓸 수 있는 글자가 없습니다 -> {name}")
        if slug.lower() in seen:
            fail(f"links.txt {no}번째 줄: '{name}' 이름이 {seen[slug.lower()]}번째 줄과 겹칩니다.")
        seen[slug.lower()] = no
        if "coupang.com" not in url:
            print(f"[주의] {no}번째 줄: 쿠팡 주소가 아닙니다 -> {url}")
        links.append((name, slug, url))
    return links


def main():
    config = json.loads((ROOT / "config.json").read_text(encoding="utf-8-sig"))
    links = read_links()

    if SITE.exists():
        shutil.rmtree(SITE)
    SITE.mkdir()
    (SITE / ".nojekyll").write_text("", encoding="utf-8")
    (SITE / "index.html").write_text(BLANK_PAGE, encoding="utf-8")
    (SITE / "404.html").write_text(BLANK_PAGE, encoding="utf-8")

    heading = html.escape(config.get("heading", "판매 페이지로 연결 중"))
    message = html.escape(config.get("message", "잠시 후 판매 페이지로 이동합니다."))
    delay_ms = int(float(config.get("delay_seconds", 1.5)) * 1000)

    for name, slug, url in links:
        folder = SITE / slug
        folder.mkdir()
        # </script> 가 끼어들지 못하게 < 를 이스케이프한다
        target_json = json.dumps(url).replace("<", "\\u003c")
        (folder / "index.html").write_text(
            REDIRECT_PAGE.format(heading=heading, message=message,
                                 target_json=target_json, delay_ms=delay_ms),
            encoding="utf-8",
        )

    base = config.get("site_url", "").rstrip("/")
    warning = "" if base else '<p class="warn">config.json 의 site_url 이 비어 있어 주소가 완성되지 않았습니다.</p>'
    rows = []
    for name, slug, url in links:
        full = f"{base}/{quote(slug)}/"
        rows.append(
            f'<tr data-name="{html.escape(name)}"><td>{html.escape(name)}</td>'
            f"<td>{html.escape(base)}/{html.escape(slug)}/</td>"
            f'<td><button data-url="{html.escape(full)}">복사</button></td>'
            f'<td><a href="{html.escape(url)}" target="_blank" rel="noopener">{html.escape(url)}</a></td></tr>'
        )
    (ROOT / "링크목록.html").write_text(
        LIST_PAGE.format(count=len(links), warning=warning, rows="\n".join(rows)),
        encoding="utf-8",
    )
    print(f"완료: 이동 페이지 {len(links)}개 생성")


if __name__ == "__main__":
    main()
