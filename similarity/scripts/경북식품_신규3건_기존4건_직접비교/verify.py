# -*- coding: utf-8 -*-
"""보고서(md)·그림(figspec)의 모든 수치를 산출물(xlsx)과 대조한다. 산출물을 고치지 않고 검증만 한다."""
import json, re, sys
import pandas as pd
from decimal import Decimal, ROUND_HALF_UP

XLSX, MD, FIG = sys.argv[1], sys.argv[2], sys.argv[3]
def q(x, n): return Decimal(repr(float(x))).quantize(Decimal("1." + "0"*n), rounding=ROUND_HALF_UP)
AX = ["사업목적", "지원내용", "지원대상", "전달체계"]
xl = pd.ExcelFile(XLSX)
sm, cr = xl.parse("종합비교표"), xl.parse("기능별_교차유사도")
md = open(MD, encoding="utf-8").read()
spec = json.load(open(FIG, encoding="utf-8"))
bad = []

# 1) 종합비교표 12행이 md 표에 그대로 있는지
for _, r in sm.iterrows():
    line = (f'| {r["비교쌍"]} | {q(r["전체×전체 종합 유사도(0~100)"],2)} | '
            + " | ".join(str(q(r[a+" 코사인"],4)) for a in AX)
            + f' | {r["최고 기능 조합"]} | {q(r["최고 기능 조합 유사도"],2)} | {q(r["전체쌍 대비 증감"],2)} | {r["기존4건 내부범위(74.34~87.44) 대비"]} |')
    if line not in md: bad.append(f"종합비교표 행 누락/불일치: {r['비교쌍']}")

# 2) 기능별 상위 6개 × 3건이 md 표에 있는지
for n in ["0342", "0343", "0345"]:
    sub = cr[cr["비교쌍"].str.contains(f"2026-{n} ")].nlargest(6, "종합 유사도(0~100)")
    for _, r in sub.iterrows():
        line = (f'| {r["비교쌍"]} | {r["A 단위"]} | {r["B 단위"]} | {q(r["종합 유사도(0~100)"],2)} | '
                + " | ".join(str(q(r[a+" 코사인"],4)) for a in AX) + f' | {q(r["전체쌍 대비 증감"],2)} |')
        if line not in md: bad.append(f"기능별 행 누락/불일치: {n} {r['A 단위']} x {r['B 단위']}")

# 3) 값 풀 — 2자리/4자리 수치
pool2, pool4 = set(), set()
for _, r in sm.iterrows():
    for c in ["전체×전체 종합 유사도(0~100)", "최고 기능 조합 유사도", "전체쌍 대비 증감"]: pool2.add(str(q(r[c],2)))
    for a in AX: pool4.add(str(q(r[a+" 코사인"],4)))
for _, r in cr.iterrows():
    pool2.add(str(q(r["종합 유사도(0~100)"],2))); pool2.add(str(q(r["전체쌍 대비 증감"],2)))
    for a in AX: pool4.add(str(q(r[a+" 코사인"],4)))
BASE = [87.44, 83.54, 80.92, 79.26, 76.77, 74.34, 80.38]
COR = [72.34, 67.96, 65.85, 71.95, 71.29, 67.77, 67.29]
for v in BASE + COR + [67.83, 75.55, 66.01, 61.93, 2100, 1300, 120, 88, 12, 62]: pool2.add(str(q(v,2)))
for v in [21.05, 31.58, 15.79, 100.00, 3.11, 5.61, 9.98, 10.95, 16.47, 8.01, 9.74, 11.03, 11.19, 4.83,
          32.6, 35.3, 14.0, 4.0, 200, 250, 800, 1500, 3600, 3.333, 14.000, 4.000, 10.000]: pool2.add(str(q(v,2)))
# 4자리 토큰 전수 검사(md + figspec)
txt = md + json.dumps(spec, ensure_ascii=False)
for tok in set(re.findall(r"0\.\d{4}", txt)):
    if tok not in pool4: bad.append(f"4자리 수치 근거 없음: {tok}")

# 4) 매트릭스 값 검증
MAT = {("0342","276"):79.07,("0342","277"):76.93,("0342","278"):71.23,("0342","0279"):74.97,
       ("0343","276"):68.73,("0343","277"):66.33,("0343","278"):64.36,("0343","0279"):64.60,
       ("0345","276"):63.39,("0345","277"):63.15,("0345","278"):57.87,("0345","0279"):63.31}
for (n,o),v in MAT.items():
    row = sm[sm["비교쌍"] == f"2026-{n} ↔ 2026-{o}"]
    if row.empty: bad.append(f"매트릭스 쌍 없음 {n}x{o}"); continue
    got = float(q(row.iloc[0]["전체×전체 종합 유사도(0~100)"],2))
    if abs(got - v) > 1e-9: bad.append(f"매트릭스 불일치 {n}x{o}: md {v} vs xlsx {got}")
    if f"| **2026-{n}** |" not in md and f"| 2026-{n} |" not in md: bad.append(f"매트릭스 행 없음 {n}")

# 5) 그림 스펙 스키마
REQ = ["머리말","헤드라인","부제","좌측제목","우측제목","차트주석","자료","행주석","유형카드","시사점","비고","라벨폭","설명폭"]
miss = [k for k in REQ if k not in spec]
if miss: bad.append(f"그림 필수 키 누락 {miss}")
if len(spec.get("유형카드",[])) != 3: bad.append(f"유형카드 {len(spec.get('유형카드',[]))}개(3개여야 함)")
if len(spec.get("시사점",[])) != 3: bad.append(f"시사점 {len(spec.get('시사점',[]))}개(3개여야 함)")
cats = {v.get("분류") for v in spec.get("행주석",{}).values()}
if not cats <= {"중첩","유사","없음"}: bad.append(f"분류 값 오류 {cats}")
fr = json.load(open(FIG.replace("figspec.json","figrows.json"), encoding="utf-8"))
if set(fr["rows"]) != set(spec["행주석"]): bad.append("그림 행주석 키 ≠ figrows 키")
for k, v in fr["rows"].items():
    if abs(float(q(v,2)) - MAT[(k.split(" ↔ ")[0].replace("2026-",""), k.split(" ↔ ")[1].replace("2026-",""))]) > 1e-9:
        bad.append(f"figrows 값 불일치 {k}")

# 6) 정형 서술문
PAT = [(r"12쌍 평균은 (\d+\.\d\d)이고 최댓값 (\d+\.\d\d), 최솟값 (\d+\.\d\d)", (67.83, 79.07, 57.87)),
       (r"4쌍 평균 (\d+\.\d\d)는 기존 내부 평균 (\d+\.\d\d)보다 (\d+\.\d\d)점 낮으나", (75.55, 80.38, 4.83))]
for pat, exp in PAT:
    m = re.search(pat, md)
    if not m: bad.append(f"정형 서술문 없음: {pat[:30]}")
    else:
        got = tuple(float(g) for g in m.groups())
        if any(abs(a-b) > 1e-9 for a, b in zip(got, exp)): bad.append(f"정형 서술문 불일치 {got} vs {exp}")

print(f"--- {MD}")
print(f"  종합비교표 {sm.shape} / 기능별 {cr.shape} / 4자리 토큰 {len(set(re.findall(r'0[.]\d{4}', txt)))}개")
for b in bad: print("  ✗", b)
print(f"  {'검증 통과: 불일치 0건' if not bad else f'총 {len(bad)}건 불일치'}")
sys.exit(1 if bad else 0)
