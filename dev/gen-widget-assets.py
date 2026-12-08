#!/usr/bin/env python3
"""index.html 의 DEFAULTS(자산 표)를 뽑아 widget.html 의 자산 목록과 맞춘다.

widget.html 은 index.html 과 같은 69종 표를 쓰지만, index.html 을 건드리지 않기 위해
표를 자기 파일 안에 복사해 둔다. 종목이 늘거나 값이 바뀌면 이 스크립트로 다시 만든다:

    python3 dev/gen-widget-assets.py

dev/widget.template.html 의 __ASSETS_JSON__ 자리를 바꿔 widget.html 을 쓴다.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "index.html")
TPL = os.path.join(ROOT, "dev", "widget.template.html")
OUT = os.path.join(ROOT, "widget.html")

FIELDS_STR = ("id", "name", "liveName", "preName", "aftName", "tag", "mkt", "src",
              "yahoo", "histSym", "fxSym", "kp", "nv", "nvw", "hl", "okx", "cur", "suf",
              "athDate", "chgLabel", "kind")
# histSym:null 처럼 null 인 값도 그대로 옮긴다
NUM_RE = r"-?\d+(?:\.\d+)?"


def extract_block(text):
    start = text.index("var DEFAULTS = [")
    end = text.index("\n  ];", start)
    return text[start:end]


def parse_asset(line):
    m = re.search(r'\{\s*id\s*:\s*"([^"]+)"', line)
    if not m:
        return None
    a = {"id": m.group(1)}
    for key in FIELDS_STR:
        if key == "id":
            continue
        mm = re.search(key + r'\s*:\s*"([^"]*)"', line)
        if mm:
            a[key] = mm.group(1)
        elif re.search(key + r'\s*:\s*null\b', line):
            a[key] = None
    mm = re.search(r'\bdec\s*:\s*(\d+)', line)
    if mm:
        a["dec"] = int(mm.group(1))
    mm = re.search(r'\bath\s*:\s*(' + NUM_RE + r')', line)
    if mm:
        a["ath"] = float(mm.group(1))
    for flag in ("dual", "ext"):
        if re.search(r'\b' + flag + r'\s*:\s*true\b', line):
            a[flag] = True
    return a


def main():
    text = open(SRC, encoding="utf-8").read()
    block = extract_block(text)
    assets, skipped = [], []
    for raw in block.splitlines():
        s = raw.strip()
        if not s.startswith("{"):
            continue
        a = parse_asset(s)
        if a and a.get("ath") is not None:
            assets.append(a)
        elif a:
            skipped.append(a.get("id"))
    if not assets:
        sys.exit("자산 표를 찾지 못했습니다")
    # index.html 순서(화면 기본 목록 순서) 그대로
    tpl = open(TPL, encoding="utf-8").read()
    if "__ASSETS_JSON__" not in tpl:
        sys.exit("템플릿에 __ASSETS_JSON__ 자리가 없습니다")
    payload = json.dumps(assets, ensure_ascii=False, separators=(",", ":"))
    out = tpl.replace("__ASSETS_JSON__", payload)
    open(OUT, "w", encoding="utf-8").write(out)
    print("자산 %d종 · widget.html %d bytes%s" %
          (len(assets), len(out.encode("utf-8")),
           (" · 건너뜀 " + ",".join(skipped)) if skipped else ""))


if __name__ == "__main__":
    main()
