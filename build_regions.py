#!/usr/bin/env python3
"""regions.json -> index.html (내장 데이터 + 정적 요약 HTML) 동기화 스크립트."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
data = json.loads((ROOT / "regions.json").read_text(encoding="utf-8"))
regions = data["regions"]

ZONE_ORDER = ["수도권", "강원", "충청", "전라", "경상", "제주"]
ZONE_LABEL = {
    "수도권": "수도권 (서울·경기·인천)",
    "강원": "강원",
    "충청": "충청 (충남·충북)",
    "전라": "전라 (전북·전남광주)",
    "경상": "경상 (경북·경남)",
    "제주": "제주",
}


def js_data():
    rows = []
    for r in regions:
        items = []
        for it in r["items"]:
            bits = ['n:%s' % json.dumps(it["name"], ensure_ascii=False), "p:%d" % it["points"]]
            if it.get("rep"):
                bits.append("rep:1")
            if it.get("from"):
                bits.append("from:1")
            items.append("{" + ",".join(bits) + "}")
        rows.append(
            '{id:%s,name:%s,province:%s,zone:%s%s,items:[%s]}'
            % (
                json.dumps(r["id"]),
                json.dumps(r["name"], ensure_ascii=False),
                json.dumps(r["province"], ensure_ascii=False),
                json.dumps(r["zone"], ensure_ascii=False),
                ",popular:1" if r.get("popular") else "",
                ",".join(items),
            )
        )
    body = "[\n    " + ",\n    ".join(rows) + "\n  ]"
    # JS 객체 리터럴로 바꾸기 (n: / p: 같은 축약 키를 정식 키로)
    body = re.sub(r'\bn:', 'name:', body)
    body = re.sub(r'\bp:', 'points:', body)
    body = re.sub(r'\brep:1', 'rep:true', body)
    body = re.sub(r'\bfrom:1', 'from:true', body)
    body = re.sub(r'\bpopular:1', 'popular:true', body)
    body = re.sub(r'\bid:', 'id:', body)
    return body


def pts(n):
    return "{:,}P".format(n)


def static_html():
    out = []
    for zone in ZONE_ORDER:
        group = [r for r in regions if r["zone"] == zone]
        if not group:
            continue
        out.append('<div class="sum-zone">')
        out.append("  <h3>%s</h3>" % ZONE_LABEL[zone])
        out.append('  <ul class="sum-list">')
        for r in group:
            picked = [it for it in r["items"] if it.get("rep")] + [
                it for it in r["items"] if not it.get("rep")
            ]
            picked = picked[:4]
            parts = []
            for it in picked:
                parts.append(
                    "%s <span class=\"p\">%s%s</span>"
                    % (it["name"], pts(it["points"]), "~" if it.get("from") else "")
                )
            more = len(r["items"]) - len(picked)
            tail = ' <span class="dot">·</span> 외 %d개' % more if more > 0 else ""
            label = r["name"] if r["province"] == r["name"] else "%s %s" % (r["province"], r["name"])
            joined = ' <span class="dot">·</span> '.join(parts)
            out.append('    <li><strong>%s</strong>%s%s</li>' % (label, joined, tail))
        out.append("  </ul>")
        out.append("</div>")
    return "\n      ".join(out)


def replace_between(text, start, end, new):
    pattern = re.compile(re.escape(start) + r".*?" + re.escape(end), re.S)
    assert pattern.search(text), "marker not found: %s" % start
    return pattern.sub(start + new + end, text, count=1)


html_path = ROOT / "index.html"
html = html_path.read_text(encoding="utf-8")
html = replace_between(html, "/*REGIONS-DATA-START*/", "/*REGIONS-DATA-END*/", js_data())
html = replace_between(html, "<!-- REGIONS-STATIC-START -->", "<!-- REGIONS-STATIC-END -->", static_html())
html_path.write_text(html, encoding="utf-8")
print("ok · %d regions, %d items" % (len(regions), sum(len(r["items"]) for r in regions)))
