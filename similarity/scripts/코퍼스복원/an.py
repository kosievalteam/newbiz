import pandas as pd,numpy as np,sys
from decimal import Decimal,ROUND_HALF_UP
def q(x,n=2): return str(Decimal(repr(float(x))).quantize(Decimal('1.'+'0'*n),rounding=ROUND_HALF_UP))
C='종합유사도(0~100)'; AX=['사업목적','지원내용','지원대상','전달체계']
xl=pd.ExcelFile(sys.argv[1]); REG=sys.argv[2]
for sh in xl.sheet_names:
    if sh in ('가중치','공고매핑'): continue
    d=xl.parse(sh); m,s=d[C].mean(),d[C].std(ddof=0); p=np.percentile(d[C],99)
    lr=int(d[d[C]>=p]['순위'].max())
    print(f'=== {sh} | n {len(d)} 평균 {q(m,1)} σ {q(s,1)} 최대 {q(d[C].max(),1)} 최소 {q(d[C].min(),1)} | p99 {q(p,4)} 경계 {lr}위({q(d[d["순위"]==lr].iloc[0][C])}) 다음 {q(d[d["순위"]==lr+1].iloc[0][C])} | 2σ {q(m+2*s)} 초과 {(d[C]>m+2*s).sum()}')
    for _,r in d.head(20).iterrows():
        nn=(' > '+str(r['내내역명'])) if str(r['내내역명']) not in ('','nan') and pd.notna(r['내내역명']) else ''
        print(f'| {r["순위"]} | 「{r["세부사업명"]} > {r["내역사업명"]}{nn}」({r["부처"]}) | {r["단위"]} | {q(r[C],1)} | '+' | '.join(q(r[a+"_유사도"]) for a in AX)+f' | {q(r["참고2지표점수(0~100)"],1)} |')
    v=d[C].head(21).tolist(); print('  gaps',[q(v[i]-v[i+1]) for i in range(20)])
    t=d.head(20); print('  부처',dict(t['부처'].value_counts()),'| 단위',dict(t['단위'].value_counts()),'| 연도',dict(t['연도'].value_counts()))
    print('  축범위',{a:(q(t[a+'_유사도'].min()),q(t[a+'_유사도'].max())) for a in AX})
    print('  세부사업수',t['세부사업명'].nunique(),{k:v for k,v in t['세부사업명'].value_counts().items() if v>1})
    for a in AX:
        rr=d.loc[d[a+'_유사도'].idxmax()]; print(f'   poolmax {a} {q(rr[a+"_유사도"],4)} 순위{rr["순위"]} {str(rr["세부사업명"])[:32]} | {rr["부처"]} | {rr["기관"]}')
d=xl.parse('전체'); g=d[d['부처']==REG]
print(f'[{REG}] {len(g)} 평균 {q(g[C].mean(),1)} / 중앙 {len(d)-len(g)} 평균 {q(d[d["부처"]!=REG][C].mean(),1)}')
core=g['지원대상_텍스트'].astype(str).str.replace(r'\s*\(대상유형.*$','',regex=True).str.strip()
nf=int(core.str.match(r'^(<)?\s*(시비|도비|국비|지방비|자체사업|자체)').sum())
print(f'[{REG}] 지원대상란 재원 기재 {nf}/{len(g)} ({q(nf/len(g)*100,1)}%) | 지원대상축 평균 {q(g["지원대상_유사도"].mean(),4)} vs 중앙 {q(d[d["부처"]!=REG]["지원대상_유사도"].mean(),4)}')
print(f'[{REG}] 상위 8:')
for _,r in g.head(8).iterrows(): print(f'   {r["순위"]} {q(r[C],1)} {str(r["세부사업명"])[:40]} | {r["기관"]} | {r["규모"]}')
print('공고이름 top8:', [str(x) for x in d.head(8)['공고이름']])
