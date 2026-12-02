# 경북 식품산업과 신규 3건 × 기존 4건 직접비교

2026-0342·0343·0345(신규)를 2026-276·277·278·0279(기존)와 직접 비교한다.
기존 `similarity_check.py`·`direct_compare.py`·`report_figure.py`를 **수정하지 않는다**.

## 실행 순서

```bash
SP=<scratchpad>            # b/0342, b/0343, b/0345 의 profile.json 이 있는 곳
export SP

# 1) 12쌍 프로필 생성 → direct_compare.py 를 쌍마다 1회 호출 (쌍당 약 16초)
#    pair_<신규>_<기존>.json → 직접비교_<신규>_<기존>.json
for n in 0342 0343 0345; do for o in 276 277 278 0279; do
  python3 -I /home/user/newbiz/similarity/direct_compare.py pair_${n}_${o}.json 직접비교_${n}_${o}.json
done; done

# 2) 산출물 9시트 — 3건 통합
python3 build_xlsx.py <직접비교 json 디렉터리>
#    사업별로 1건만 산출(종합비교표 4행, 지원조건 열은 기존 4건 + 해당 1건)
for c in 0342 0343 0345; do python3 build_xlsx.py <같은 디렉터리> $c; done

# 3) 보고그림 (chrome 경로를 인자로 받는다 — 컨테이너마다 다름)
python3 -I render_fig7.py figspec.json figrows.json <출력.png> /opt/pw-browsers/chromium-1243/chrome-linux64/chrome

# 3-1) 사업별 보고그림
for c in 0342 0343 0345; do
  python3 -I render_fig7.py figspec_$c.json figrows_$c.json <출력.png> <chrome 경로>
done

# 4) 검증 — 보고서·그림의 모든 수치를 xlsx와 대조
python3 -I verify.py <통합 xlsx> <통합 md> figspec.json            # 3건 통합
python3 -I verify_one.py <사업별 xlsx> <사업별 md> figspec_<코드>.json figrows_<코드>.json
```

## 파일

| 파일 | 내용 |
|---|---|
| `build_xlsx.py` | 9시트 산출물. 기존 4건 산출물의 시트 구조·열 이름·열 순서를 유지하고 `지원조건_비교`의 사업 열만 4 → 7개로 확장 |
| `cond7.py` | 지원조건 비교 원자료. 276~0279 값은 기존 `경상북도_신규사업4건_직접비교/data_cond.py`의 `COND`를 import 해서 쓰고 신규 3건 열만 추가 |
| `dup7.py` | 실질적 중복검토 13행. 점수가 아니라 요청서·사업설명서 기재 대조 결과 |
| `log7.py` | 검증 로그 11행 |
| `render_fig7.py` | 기존 `render_fig.py`와 동일 방식(`report_figure.build_html` + 하단 문장 치환). chrome 경로만 인자로 받음 |
| `verify.py` | 종합비교표 12행·기능별 상위 6×3행의 md 표 일치, 4자리 수치 전수 대조, 매트릭스·그림 스키마·정형 서술문 검사 |
| `verify_one.py` | 사업별 검증. 종합비교표 4행과 **기능별 전체 조합**(36/36/48행)의 md 표 일치, 4자리 수치 전수 대조, 단위별 평균·최대·최소 근거 확인, figrows ↔ 종합비교표 대조, 하단 평균의 반올림(ROUND_HALF_UP) 일치, 그림 스키마 |
| `figrows.json` | 통합 그림 행 값(12쌍)과 하단 문장 |
| `figrows_0342.json` 등 | 사업별 그림 행 값(4쌍)과 하단 문장 |

## 주의

- **척도**: 직접비교(신규×신규)는 양쪽이 모두 요청서 기반 축 서술이어서 코퍼스 비교(신규×기존 예산사업)보다 점수가 체계적으로 높다. 두 수치를 직접 비교하지 않는다. 같은 척도 기준선은 **기존 4건 내부 6쌍 74.34~87.44(평균 80.38)**이며, 기존 산출물에서 **인용**하고 재계산하지 않는다.
- **등급·환산점수**: 코퍼스 내 z-점수로 정의되므로 상호비교에서는 산출하지 않는다. 대체 산식을 만들지 않는다.
- **대칭성**: 양쪽 인코딩 경로가 같아 코사인은 대칭이다. 기존 4건 비교에서 276 ↔ 0279 전치 대조로 최대 절대차 0을 실증했으므로(`results/대칭성검증_0279_276.json`) 방향별 24쌍이 아니라 12쌍이다.
- `cond7.py`는 파일명이 `data_cond.py`이면 기존 모듈과 이름이 충돌해 import 가 실패한다.
- **평균 표기**: 하단 문장의 평균은 `%.2f`가 아니라 `Decimal(...).quantize(ROUND_HALF_UP)`로 적는다. 0343의 네 쌍 평균 66.005는 `%.2f`가 66.00을, 반올림 규칙은 66.01을 주므로 보고서와 그림이 어긋난다. `verify_one.py`가 이 일치를 검사한다.
