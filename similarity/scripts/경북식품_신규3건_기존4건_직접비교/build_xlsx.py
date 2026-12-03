# -*- coding: utf-8 -*-
"""경북 식품산업과 신규 3건(0342·0343·0345) × 기존 4건(276·277·278·0279) 직접비교 산출물.
기존 경상북도_신규사업4건_유사도_직접비교.xlsx 의 9개 시트 구조·열 이름·열 순서를 그대로 쓰고,
지원조건_비교의 사업 열만 4개 → 7개로 확장한다. 산식·가중치·점수는 direct_compare.py 산출값 그대로."""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/home/user/newbiz/similarity")
import pandas as pd
from decimal import Decimal, ROUND_HALF_UP
from similarity_check import AXES as AX, RAW_W, W
from cond7 import COND, COR
from dup7 import DUP
from log7 import LOG

DC = sys.argv[1] if len(sys.argv) > 1 else "."
ONLY = sys.argv[2] if len(sys.argv) > 2 else None   # 신규사업 1건만 산출할 때 그 코드
NEW = ["0342", "0343", "0345"]; OLD = ["276", "277", "278", "0279"]
NAME = {"0342": "2026-0342 K-푸드 22 스타트업 육성", "0343": "2026-0343 농업-기업 연계 로코노미 상품화 지원",
        "0345": "2026-0345 지역 전통주산업 경쟁력 강화 지원",
        "276": "2026-276 식품창업 스타트업 챌린지", "277": "2026-277 식품창업기업 스케일업 지원",
        "278": "2026-278 식품 스타트업 투자브릿지 지원", "0279": "2026-0279 식품창업 글로벌 브랜드 육성"}
SHORT = {c: f"2026-{c}" for c in NEW + OLD}
PAIRS = [(n, o) for n in NEW for o in OLD]
if ONLY:
    assert ONLY in NEW, ONLY
    NEW = [ONLY]; PAIRS = [(ONLY, o) for o in OLD]
BASE = {"2026-276 ↔ 2026-277": 87.44, "2026-277 ↔ 2026-0279": 83.54, "2026-276 ↔ 2026-0279": 80.92,
        "2026-276 ↔ 2026-278": 79.26, "2026-277 ↔ 2026-278": 76.77, "2026-278 ↔ 2026-0279": 74.34}
BMIN, BMAX = min(BASE.values()), max(BASE.values())

R = {(n, o): {(x["A단위"], x["B단위"]): x for x in
     json.load(open(f"{DC}/직접비교_{n}_{o}.json", encoding="utf-8"))["rows"]} for n, o in PAIRS}
def q(x, n): return float(Decimal(repr(float(x))).quantize(Decimal("1." + "0"*n), rounding=ROUND_HALF_UP))
def pl(n, o): return f"{SHORT[n]} ↔ {SHORT[o]}"

# 1) 종합비교표
rows = []
for n, o in PAIRS:
    r = R[(n, o)][("전체", "전체")]; t = r["종합유사도(0~100)"]
    best = max(R[(n, o)].values(), key=lambda z: z["종합유사도(0~100)"])
    rows.append({"비교쌍": pl(n, o), "신규사업A": NAME[n], "기존협의사업B": NAME[o],
                 "전체×전체 종합 유사도(0~100)": q(t, 2),
                 **{f"{ax} 코사인": q(r[ax+"_유사도"], 4) for ax in AX},
                 "최고 기능 조합": f'{best["A단위"]} × {best["B단위"]}',
                 "최고 기능 조합 유사도": q(best["종합유사도(0~100)"], 2),
                 "전체쌍 대비 증감": q(best["종합유사도(0~100)"] - t, 2),
                 "기존4건 내부범위(74.34~87.44) 대비": ("범위 내" if BMIN <= t <= BMAX else f"범위 하단 대비 {q(t - BMIN, 2):+.2f}")})
sheet_summary = pd.DataFrame(rows).sort_values("전체×전체 종합 유사도(0~100)", ascending=False)

# 2) 종합비교표_매트릭스 (행 신규 3건 × 열 기존 4건 + 참고행)
mat = pd.DataFrame(index=[SHORT[n] for n in NEW], columns=[SHORT[o] for o in OLD], dtype=object)
for n, o in PAIRS: mat.loc[SHORT[n], SHORT[o]] = q(R[(n, o)][("전체", "전체")]["종합유사도(0~100)"], 2)
mat["행 평균"] = [q(sum(R[(n, o)][("전체","전체")]["종합유사도(0~100)"] for o in OLD)/4, 2) for n in NEW]
mat = mat.reset_index().rename(columns={"index": "전체×전체 종합 유사도"})
ref = pd.DataFrame([{"전체×전체 종합 유사도": "[참고] 기존 4건 내부 6쌍",
                     "2026-276": "276↔277 87.44", "2026-277": "277↔0279 83.54", "2026-278": "276↔0279 80.92",
                     "2026-0279": "276↔278 79.26 / 277↔278 76.77 / 278↔0279 74.34", "행 평균": q(sum(BASE.values())/6, 2)}])
mat = pd.concat([mat, ref], ignore_index=True)

# 3) 전체_직접유사도
rows = []
for n, o in PAIRS:
    r = R[(n, o)][("전체", "전체")]
    rows += [{"비교쌍": pl(n, o), "항목": "비교쌍", "값": f"신규사업A {SHORT[n]} 전체 ↔ 기존협의사업B {SHORT[o]} 전체"},
             {"비교쌍": pl(n, o), "항목": "종합 유사도(0~100)", "값": q(r["종합유사도(0~100)"], 2)},
             {"비교쌍": pl(n, o), "항목": "산식", "값": "Σ(정규화 가중치 × 축별 코사인 유사도)"},
             {"비교쌍": pl(n, o), "항목": "가중치 합", "값": 100},
             {"비교쌍": pl(n, o), "항목": "대칭성", "값": "대칭(양쪽 모두 신규사업 축 서술을 그대로 인코딩 → 코사인은 대칭). 기존 4건 비교에서 전치 실증 완료"},
             {"비교쌍": pl(n, o), "항목": "A 코퍼스 최고점(참고)", "값": COR[n]},
             {"비교쌍": pl(n, o), "항목": "B 코퍼스 최고점(참고)", "값": COR[o]},
             {"비교쌍": pl(n, o), "항목": "기존 4건 내부 6쌍 범위(같은 척도 기준선)", "값": f"{BMIN:.2f} ~ {BMAX:.2f}"},
             {"비교쌍": pl(n, o), "항목": "5단계 등급·지표(안) 환산점수", "값": "미산출 — 코퍼스 내 z-점수로 정의되므로 7건 상호비교에서는 평균·표준편차가 성립하지 않음"},
             {"비교쌍": pl(n, o), "항목": "단위 조합 수", "값": len(R[(n, o)])}]
sheet_total = pd.DataFrame(rows)

# 4) 분석축별_유사도
rows = []
for n, o in PAIRS:
    r = R[(n, o)][("전체", "전체")]; tot = r["종합유사도(0~100)"]
    for ax in AX:
        wp = r[ax+"_유사도"] * W[ax]
        rows.append({"비교쌍": pl(n, o), "분석축": ax, "참고2 원가중치": RAW_W[ax],
                     "정규화 가중치(합100)": q(W[ax], 2), "코사인 유사도": q(r[ax+"_유사도"], 4),
                     "가중점수": q(wp, 2), "종합 기여율(%)": q(wp/tot*100, 1)})
sheet_axis = pd.DataFrame(rows)

# 5) 기능별_교차유사도
rows = []
for n, o in PAIRS:
    base = R[(n, o)][("전체", "전체")]["종합유사도(0~100)"]
    for (ua, ub), r in R[(n, o)].items():
        rows.append({"비교쌍": pl(n, o), "A 단위": ua, "B 단위": ub,
                     "종합 유사도(0~100)": q(r["종합유사도(0~100)"], 2),
                     **{f"{ax} 코사인": q(r[ax+"_유사도"], 4) for ax in AX},
                     "전체쌍 대비 증감": q(r["종합유사도(0~100)"] - base, 2)})
sheet_cross = pd.DataFrame(rows)

# 6) 원문_비교근거
PROF = {}
for c in NEW: PROF[c] = json.load(open(f"{os.environ['SP']}/b/{c}/profile.json", encoding="utf-8"))
old = json.load(open("/home/user/newbiz/similarity/results/new_project_profiles_경상북도_신규사업4건_직접비교.json", encoding="utf-8"))
OKEY = {"276": "2026-276 식품창업 스타트업 챌린지", "277": "2026-277 식품창업기업 스케일업 지원",
        "278": "2026-278 식품 스타트업 투자브릿지 지원", "0279": "2026-0279 식품창업 글로벌 브랜드 육성"}
for c, k in OKEY.items(): PROF[c] = old[k]
rows = []
for c in NEW + OLD:
    for u, spec in PROF[c]["units"].items():
        for ax in AX:
            rows.append({"사업": NAME[c], "구분": "신규 3건" if c in NEW else "기존 4건",
                         "단위": u, "분석축": ax, "임베딩에 투입한 축 서술(원자료 기반)": spec[ax]})
sheet_src = pd.DataFrame(rows)

OUT = (f"유사도_직접비교_{ONLY}_기존4건.xlsx" if ONLY else "경북식품_신규3건_기존4건_유사도_직접비교.xlsx")
with pd.ExcelWriter(OUT, engine="openpyxl") as w:
    sheet_summary.to_excel(w, sheet_name="종합비교표", index=False)
    mat.to_excel(w, sheet_name="종합비교표_매트릭스", index=False)
    sheet_total.to_excel(w, sheet_name="전체_직접유사도", index=False)
    sheet_axis.to_excel(w, sheet_name="분석축별_유사도", index=False)
    sheet_cross.to_excel(w, sheet_name="기능별_교차유사도", index=False)
    sheet_src.to_excel(w, sheet_name="원문_비교근거", index=False)
    _cond = pd.DataFrame(COND)
    if ONLY:
        _cond = _cond[["비교 항목"] + [f"2026-{o}" for o in OLD] + [f"2026-{ONLY}"]]
    _cond.to_excel(w, sheet_name="지원조건_비교", index=False)
    _dup = pd.DataFrame(DUP)
    if ONLY:
        _dup = _dup[_dup["비교쌍"].str.startswith(f"2026-{ONLY} ")]
    _dup.to_excel(w, sheet_name="실질적_중복검토", index=False)
    pd.DataFrame(LOG).to_excel(w, sheet_name="검증_로그", index=False)
print("저장", OUT)
for nm, d in [("종합비교표", sheet_summary), ("종합비교표_매트릭스", mat), ("전체_직접유사도", sheet_total),
              ("분석축별_유사도", sheet_axis), ("기능별_교차유사도", sheet_cross), ("원문_비교근거", sheet_src),
              ("지원조건_비교", _cond), ("실질적_중복검토", _dup), ("검증_로그", pd.DataFrame(LOG))]:
    print(f"  {nm}: {d.shape}")
