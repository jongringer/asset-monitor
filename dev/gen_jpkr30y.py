#!/usr/bin/env python3
"""yen-carry-risk.html 의 '일본·한국 30년물 국채금리 추세' 그래프 데이터 생성기.

investing.com 공개 캔들 API(사이트 차트가 쓰는 주소)에서
  · 일본 30년물 JP30YT = pair 23904
  · 한국 30년물 KR30YT = pair 1052525
일별 종가(p1d)를 받아 두 시장의 '공통 거래일'만 짝지어
[YYYYMMDD, JP×1000, KR×1000] 배열로 만든다.

사용법:
  python3 dev/gen_jpkr30y.py            # 데이터만 출력
  python3 dev/gen_jpkr30y.py --write    # yen-carry-risk.html 의 YC_Y 블록에 주입

※ 한쪽 시장만 거래한 날(휴장 차이)은 진짜 '두 나라 종가'가 아니므로
   forward-fill 하지 않고 공통 거래일 교집합만 쓴다.
"""
import json
import os
import re
import sys
import urllib.request

PAIRS = {"jp": 23904, "kr": 1052525}
API = "https://endpoints.investing.com/pd-instruments/v1/instruments/{pair}/charts/candles/p1d?limit={limit}&domain_id=1"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = os.path.join(ROOT, "yen-carry-risk.html")


def fetch(pair, limit=800):
    req = urllib.request.Request(API.format(pair=pair, limit=limit), headers={
        "User-Agent": UA,
        "Accept": "application/json",
        "Referer": "https://www.investing.com/",
    })
    with urllib.request.urlopen(req, timeout=40) as r:
        data = json.load(r)
    out = {}
    for c in data.get("candles", []):
        if c.get("c") is None:
            continue
        out[str(c["t"])[:10]] = float(c["c"])
    return out


def build():
    jp = fetch(PAIRS["jp"])
    kr = fetch(PAIRS["kr"])
    common = sorted(set(jp) & set(kr))
    rows = []
    for d in common:
        rows.append([int(d.replace("-", "")), int(round(jp[d] * 1000)), int(round(kr[d] * 1000))])
    return rows, jp, kr


def js_block(rows):
    body = ",".join("[%d,%d,%d]" % tuple(r) for r in rows)
    return "var YC_Y = [" + body + "];"


def main():
    rows, jp, kr = build()
    last = rows[-1]
    print("공통 거래일 %d일 · %s ~ %s" % (len(rows), rows[0][0], rows[-1][0]))
    print("최신: JP %.3f%% · KR %.3f%% · 스프레드 %+.3f%%p (%+.1fbp)" % (
        last[1] / 1000, last[2] / 1000, (last[1] - last[2]) / 1000, (last[1] - last[2]) / 10))
    # 최근 연속 역전 구간
    inv = [r[1] > r[2] for r in rows]
    if inv[-1]:
        i = len(rows) - 1
        while i > 0 and inv[i - 1]:
            i -= 1
        print("최근 연속 역전: %s ~ %s (%d거래일)" % (rows[i][0], rows[-1][0], len(rows) - i))
    block = js_block(rows)
    if "--write" in sys.argv:
        html = open(HTML, encoding="utf-8").read()
        new, n = re.subn(r"/\* YC_Y_START \*/.*?/\* YC_Y_END \*/",
                         "/* YC_Y_START */" + block + "/* YC_Y_END */", html, flags=re.S)
        if n != 1:
            raise SystemExit("YC_Y 마커를 찾지 못했습니다: %d" % n)
        open(HTML, "w", encoding="utf-8").write(new)
        print("yen-carry-risk.html 에 주입 완료 (%d bytes)" % len(block))
    else:
        print(block)


if __name__ == "__main__":
    main()
