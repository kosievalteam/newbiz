"""범용 검증: 보고서 md 의 결과표 전 행과 모든 4자리 소수를 xlsx 산출값과 대조한다.
사용: verify_generic.py <xlsx> <md> <figspec.json> <지역명>
표는 시트 순서(가중치·공고매핑 제외)대로 매칭한다. half-up 반올림."""
import pandas as pd, numpy as np, re, sys, json
from decimal import Decimal, ROUND_HALF_UP
def q(x, n=2): return str(Decimal(repr(float(x))).quantize(Decimal('1.'+'0'*n), rounding=ROUND_HALF_UP))
XLSX, MD, SPEC, REG = sys.argv[1:5]
C='종합유사도(0~100)'; AX=['사업목적','지원내용','지원대상','전달체계']
xl=pd.ExcelFile(XLSX); md=open(MD,encoding='utf-8').read(); fail=[]
SHEETS=[s for s in xl.sheet_names if s not in ('가중치','공고매핑')]
def name_of(r):
    s='「'+str(r['세부사업명'])+' > '+str(r['내역사업명'])
    v=r.get('내내역명')
    if pd.notna(v) and str(v) not in ('','nan'): s+=' > '+str(v)
    return s+'」('+str(r['부처'])+')'
# 1) 표 전수
tables,cur=[],[]
for line in md.split('\n'):
    if line.startswith('|'): cur.append(line)
    else:
        if cur: tables.append(cur); cur=[]
if cur: tables.append(cur)
res=[t for t in tables if '기존사업 단위(부처)' in t[0]]
if len(res)!=len(SHEETS): fail.append(f'결과표 {len(res)}개 ≠ 시트 {len(SHEETS)}개')
for sh,tb in zip(SHEETS,res):
    d=xl.parse(sh); rows=tb[2:]
    if len(rows)!=20: fail.append(f'[{sh}] 표 행수 {len(rows)}')
    for l in rows:
        c=[x.strip() for x in l.strip().strip('|').split('|')]
        rk=int(c[0]); r=d[d['순위']==rk].iloc[0]
        exp=[str(rk),name_of(r),str(r['단위']),q(r[C],1)]+[q(r[a+'_유사도']) for a in AX]+[q(r['참고2지표점수(0~100)'],1)]
        for i,(g,e) in enumerate(zip(c,exp)):
            if g!=e: fail.append(f'[{sh}] {rk}위 열{i+1}: 보고서 "{g}" ≠ 산출 "{e}"')
# 2) 분포 출력 + md 대조용 풀
print(f'--- {MD} ---')
pool=set()
for sh in SHEETS:
    d=xl.parse(sh); m,s=d[C].mean(),d[C].std(ddof=0); p=np.percentile(d[C],99)
    lr=int(d[d[C]>=p]['순위'].max())
    print(f'  {sh}: 평균 {q(m,1)} σ {q(s,1)} 최대 {q(d[C].max(),1)} 최소 {q(d[C].min(),1)} p99 {q(p,4)} 경계 {lr}위({q(d[d["순위"]==lr].iloc[0][C])}) 다음 {q(d[d["순위"]==lr+1].iloc[0][C])} 2σ {q(m+2*s)} 초과 {(d[C]>m+2*s).sum()}')
    for a in AX: pool|={q(x,4) for x in d[a+'_유사도']}|{q(x,2) for x in d[a+'_유사도']}
    pool|={q(x,1) for x in d[C]}|{q(x,2) for x in d[C]}|{q(x,4) for x in d[C]}|{q(x,1) for x in d['참고2지표점수(0~100)']}
d=xl.parse('전체'); g=d[d['부처']==REG]; ce=d[d['부처']!=REG]
pool|={q(g[a+'_유사도'].mean(),4) for a in AX}|{q(ce[a+'_유사도'].mean(),4) for a in AX}
core=g['지원대상_텍스트'].astype(str).str.replace(r'\s*\(대상유형.*$','',regex=True).str.strip()
nf=int(core.str.match(r'^(<)?\s*(시비|도비|국비|지방비|자체사업|자체)').sum())
print(f'  [{REG}] {len(g)}단위 평균 {q(g[C].mean(),1)} / 중앙 {len(ce)} 평균 {q(ce[C].mean(),1)} | 재원기재 {nf} ({q(nf/len(g)*100,1)}%) | 대상축 {q(g["지원대상_유사도"].mean(),4)} vs {q(ce["지원대상_유사도"].mean(),4)}')
# 3) figspec
spec=json.load(open(SPEC,encoding='utf-8')); fig=json.dumps(spec,ensure_ascii=False)
keys=list(spec.get('행주석',{}).keys()); top=[str(x) for x in d.head(int(spec.get('행수',8)))['공고이름']]
if keys!=top: fail.append(f'그림 행주석 키 불일치: {keys[:2]} vs {top[:2]}')
need=['머리말','헤드라인','부제','좌측제목','우측제목','차트주석','자료','행주석','유형카드','시사점','비고','라벨폭','설명폭']
miss=[k for k in need if k not in spec]
if miss: fail.append(f'그림 필수 키 누락 {miss}')
if len(spec.get('유형카드',[]))!=3: fail.append(f'유형카드 {len(spec.get("유형카드",[]))}개(3개여야 함)')
if len(spec.get('시사점',[]))!=3: fail.append(f'시사점 {len(spec.get("시사점",[]))}개(3개여야 함)')
for n in spec.get('행주석',{}).values():
    if n.get('분류') not in ('중첩','유사','없음'): fail.append(f'행 분류 오류 {n.get("분류")}')
# 4) 4자리 소수 전수 대조
for src,tag in [(md,'수치'),(fig,'그림')]:
    for tok in sorted(set(re.findall(r'(?<![\d.])0\.\d{4}',src))):
        if tok not in pool: fail.append(f'[{tag}] {tok} 가 산출결과에 없음')

# 5) 분포 서술문 자동 대조 (보고서 정형 문장)
stats={}
for sh in SHEETS:
    dd=xl.parse(sh); mm,ss=dd[C].mean(),dd[C].std(ddof=0); pp=np.percentile(dd[C],99)
    lr=int(dd[dd[C]>=pp]['순위'].max())
    stats[sh]=dict(mean=q(mm,1),sd=q(ss,1),mx=q(dd[C].max(),1),mn=q(dd[C].min(),1),p99=q(pp,4),
                   lr=lr,lrv=q(dd[dd['순위']==lr].iloc[0][C]),nx=lr+1,nxv=q(dd[dd['순위']==lr+1].iloc[0][C]),
                   sg=q(mm+2*ss),cnt=int((dd[C]>mm+2*ss).sum()))
allv={v for st in stats.values() for v in (st['mean'],st['sd'],st['mx'],st['mn'],st['p99'],st['lrv'],st['nxv'],st['sg'])}
allc={str(st['cnt']) for st in stats.values()}
for m_ in re.finditer(r'평균 ([\d.]+), 표준편차 ([\d.]+), 최댓값 ([\d.]+), 최솟값 ([\d.]+)', md):
    tup=m_.groups()
    if not any(all(tup[i]==st[k] for i,k in enumerate(('mean','sd','mx','mn'))) for st in stats.values()):
        fail.append(f'[분포] 평균 {tup[0]}, σ {tup[1]}, 최대 {tup[2]}, 최소 {tup[3]} 조합이 어느 시트와도 불일치')
for m_ in re.finditer(r'평균 (\d+\.\d), 표준편차 (\d+\.\d), 최댓값 (\d+\.\d)(?!, 최솟값)', md):
    tup=m_.groups()
    if not any(all(tup[j]==st[k] for j,k in enumerate(('mean','sd','mx'))) for st in stats.values()):
        fail.append(f'[분포3] 평균 {tup[0]}, σ {tup[1]}, 최대 {tup[2]} 조합이 어느 시트와도 불일치')
for m_ in re.finditer(r'평균\+2σ인 ([\d.]+)[^\d]*?([\d,]+)개', md):
    a,b=m_.group(1),m_.group(2).replace(',','')
    if not any(st['sg']==a and str(st['cnt'])==b for st in stats.values()):
        fail.append(f'[분포] 평균+2σ {a} / {b}개 조합이 어느 시트와도 불일치')
for m_ in re.finditer(r'p99\)은 ([\d.]+)[^\n]*?(\d+)위\(([\d.]+)\)까지가 이 선 위에 있고 \*{0,2}(\d+)위\(([\d.]+)\)', md):
    p99_,lr_,lrv_,nx_,nxv_=m_.groups()
    ok=any(st['p99']==p99_ and str(st['lr'])==lr_ and st['lrv']==lrv_ and str(st['nx'])==nx_ and st['nxv']==nxv_ for st in stats.values())
    if not ok: fail.append(f'[분포] p99 {p99_} / {lr_}위({lrv_}) / {nx_}위({nxv_}) 조합이 어느 시트와도 불일치')
# 지역 평균 서술
for m_ in re.finditer(r'자체사업 ([\d,]+)단위의 평균 ([\d.]+)[^\n]*?중앙부처 ([\d,]+)단위의 평균 ([\d.]+)', md):
    a,b,c2,d2=m_.groups()
    if not (a.replace(',','')==str(len(g)) and b==q(g[C].mean(),1) and c2.replace(',','')==str(len(ce)) and d2==q(ce[C].mean(),1)):
        fail.append(f'[지역] {a}/{b} vs {c2}/{d2} 불일치 (실제 {len(g)}/{q(g[C].mean(),1)} vs {len(ce)}/{q(ce[C].mean(),1)})')
for m_ in re.finditer(r'([\d,]+)건\((\d+\.\d)%\)의 지원대상란', md):
    a,b=m_.group(1).replace(',',''),m_.group(2)
    if not (a==str(nf) and b==q(nf/len(g)*100,1)): fail.append(f'[지역] 재원기재 {a}건 {b}% ≠ 실제 {nf}건 {q(nf/len(g)*100,1)}%')

print('\n'.join(fail) if fail else '  검증 통과: 불일치 0건')
print(f'  총 {len(fail)}건 불일치')
sys.exit(1 if fail else 0)
