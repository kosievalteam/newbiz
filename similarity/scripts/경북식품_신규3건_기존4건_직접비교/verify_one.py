# -*- coding: utf-8 -*-
"""사업별 직접비교 산출물 검증 — 보고서(md)·그림(figspec/figrows)의 수치를 xlsx와 대조한다."""
import json, re, sys
import pandas as pd
from decimal import Decimal, ROUND_HALF_UP
XLSX, MD, FIG, ROWS = sys.argv[1:5]
def q(x, n): return Decimal(repr(float(x))).quantize(Decimal("1." + "0"*n), rounding=ROUND_HALF_UP)
AX = ["사업목적", "지원내용", "지원대상", "전달체계"]
xl = pd.ExcelFile(XLSX); sm, cr = xl.parse("종합비교표"), xl.parse("기능별_교차유사도")
md = open(MD, encoding="utf-8").read(); spec = json.load(open(FIG, encoding="utf-8"))
fr = json.load(open(ROWS, encoding="utf-8")); bad = []

for _, r in sm.iterrows():
    line = (f'| {r["비교쌍"]} | {q(r["전체×전체 종합 유사도(0~100)"],2)} | '
            + " | ".join(str(q(r[a+" 코사인"],4)) for a in AX)
            + f' | {r["최고 기능 조합"]} | {q(r["최고 기능 조합 유사도"],2)} | {q(r["전체쌍 대비 증감"],2)} | {r["기존4건 내부범위(74.34~87.44) 대비"]} |')
    if line not in md: bad.append(f"종합비교표 행 불일치: {r['비교쌍']}")
for _, r in cr.iterrows():
    line = (f'| {r["A 단위"]} | {r["B 단위"]} | {q(r["종합 유사도(0~100)"],2)} | '
            + " | ".join(str(q(r[a+" 코사인"],4)) for a in AX) + f' | {q(r["전체쌍 대비 증감"],2)} |')
    if line not in md: bad.append(f"기능별 행 불일치: {r['비교쌍']} {r['A 단위']} x {r['B 단위']}")

pool2, pool4 = set(), set()
for _, r in sm.iterrows():
    for c in ["전체×전체 종합 유사도(0~100)", "최고 기능 조합 유사도", "전체쌍 대비 증감"]: pool2.add(str(q(r[c],2)))
    for a in AX: pool4.add(str(q(r[a+" 코사인"],4)))
for _, r in cr.iterrows():
    pool2.add(str(q(r["종합 유사도(0~100)"],2))); pool2.add(str(q(r["전체쌍 대비 증감"],2)))
    for a in AX: pool4.add(str(q(r[a+" 코사인"],4)))
txt = md + json.dumps(spec, ensure_ascii=False) + json.dumps(fr, ensure_ascii=False)
for tok in set(re.findall(r"0\.\d{4}", txt)):
    if tok not in pool4: bad.append(f"4자리 수치 근거 없음: {tok}")

# 단위별 평균/최대/최소
g = cr.groupby("A 단위")["종합 유사도(0~100)"].agg(["mean", "max", "min"])
for u, row in g.iterrows():
    for m in re.finditer(re.escape(u) + r" (\d+\.\d\d)", txt):
        v = float(m.group(1))
        if not any(abs(v - float(q(row[k],2))) < 1e-9 for k in ["mean","max","min"]) and str(q(v,2)) not in pool2:
            bad.append(f"단위 수치 근거 없음: {u} {v}")

# figrows ↔ 종합비교표
for k, v in fr["rows"].items():
    row = sm[sm["비교쌍"] == k]
    if row.empty: bad.append(f"figrows 쌍 없음 {k}"); continue
    if abs(float(q(v,2)) - float(q(row.iloc[0]["전체×전체 종합 유사도(0~100)"],2))) > 1e-9: bad.append(f"figrows 값 불일치 {k}")
if set(fr["rows"]) != set(spec["행주석"]): bad.append("행주석 키 ≠ figrows 키")
mean_md = q(sum(fr["rows"].values())/len(fr["rows"]), 2)
if f"비교쌍 4개 평균 {mean_md}" not in fr["foot"]: bad.append(f"figrows 하단 평균 불일치(기대 {mean_md})")
if f"평균 {mean_md}" not in md: bad.append(f"md 평균 {mean_md} 없음")

REQ = ["머리말","헤드라인","부제","좌측제목","우측제목","차트주석","자료","행주석","유형카드","시사점","비고","라벨폭","설명폭"]
miss = [k for k in REQ if k not in spec]
if miss: bad.append(f"그림 필수 키 누락 {miss}")
if len(spec.get("유형카드",[])) != 3: bad.append(f"유형카드 {len(spec.get('유형카드',[]))}개")
if len(spec.get("시사점",[])) != 3: bad.append(f"시사점 {len(spec.get('시사점',[]))}개")
if not {v.get("분류") for v in spec["행주석"].values()} <= {"중첩","유사","없음"}: bad.append("분류 값 오류")
if spec.get("행수") != len(fr["rows"]): bad.append(f"행수 {spec.get('행수')} ≠ {len(fr['rows'])}")

print(f"--- {MD}")
print(f"  종합비교표 {sm.shape} / 기능별 {cr.shape} / 4자리 토큰 {len(set(re.findall(r'0[.]\d{4}', txt)))}개")
for b in bad: print("  ✗", b)
print(f"  {'검증 통과: 불일치 0건' if not bad else f'총 {len(bad)}건 불일치'}")
sys.exit(1 if bad else 0)
