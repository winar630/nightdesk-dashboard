"""raw.json → data.json: 방향 점수·매수 유형(엔진 규칙)·타점(실행기 규칙)·검증표를 계산한다."""
import json,sys,os,datetime as dt,statistics as st
HERE=os.path.dirname(os.path.abspath(__file__)); EXEC=os.path.dirname(HERE)
sys.path[:0]=[os.environ.get('ND_ENGINE_SRC',os.path.join(EXEC,'engine')),os.environ.get('ND_EXEC_SRC',EXEC)]
import nd.config as C, nd.scan as S, nd.zone as Z
from nd.ind import volume_profile
from ndx import paper
S.tick=Z.tick=lambda p:0.01
RAW,OUT=(sys.argv+['raw.json','data.json'][len(sys.argv)-1:])[1:3]
WJ=json.load(open(os.path.join(HERE,'weights.json'),encoding='utf-8')); W=WJ['w']; tot=sum(W.values())
D=json.load(open(RAW,encoding='utf-8')); G=D.pop('_')
def sm(c,n,i): return sum(c[i-n+1:i+1])/n if i>=n-1 else None
def mid(c,i):
    if i<64: return None
    a,b,q,p=sm(c,5,i),sm(c,20,i),sm(c,60,i),sm(c,20,i-5)
    g=lambda t,w:w if t else -w
    return g(c[i]>b,30)+g(c[i]>q,20)+g(a>b,25)+g(b>p,25)
KO=dict(SOXL='반도체 3배 ETF',AVGO='브로드컴',AMD='AMD',MU='마이크론',INTC='인텔',NVDA='엔비디아',TXN='텍사스인스트루먼트',ADI='아날로그디바이스',QCOM='퀄컴',MPWR='모놀리식파워',NXPI='NXP',KLAC='KLA',MRVL='마벨',AMAT='어플라이드',TSM='TSMC',LRCX='램리서치',SKHY='SK하이닉스',TER='테라다인',MCHP='마이크로칩',ALAB='아스테라랩스',ON='온세미',ASML='ASML',ENTG='엔테그리스',MTSI='메이콤',CBRS='세레브라스',CRDO='크레도',TSEM='타워세미',ASX='ASE',UMC='UMC',STM='ST마이크로',ARM='Arm')
w={k:v/tot for k,v in W.items()}
R=lambda x,n=2:None if x is None else round(x,n)
def short(x,i=None):
    m=[r[4] for r in x['m']]; i=len(m)-1 if i is None else i
    day=x['m'][i][0][:5]; dc=[r[4] for r in x['d'] if r[0][5:]<day]+[m[i]]
    g=lambda t,k:k if t else -k
    return g(m[i]>sm(m,240,i),35)+g(sm(m,20,i)>sm(m,36,i),35)+g(m[i]>sm(m,60,i),15)+g(m[i]>sm(dc,5,len(dc)-1),15)
last=D['SOXL']['d'][-1][0]
T={}
ev=[]
for k,x in D.items():
    d=x['d'];c=[r[4] for r in d];m=[r[4] for r in x['m']];i=len(c)-1;j=len(m)-1
    s=[(r[0],r[1],r[2],r[3],r[4],r[5],r[4]*r[5]) for r in d]
    ma={n:sm(c,n,i) for n in(5,20,60)}; mm={n:sm(m,n,j) for n in(20,36,60,240)}
    pre=x['pre']; xb=lambda z:[[r[0]]+[R(q) for q in r[1:5]]+[round(r[5]/1e3)] for r in z]
    o=dict(t=k,name=KO.get(k,k),w=R(w.get(k,0)*100),c=c[-1],chg=R((c[-1]/c[-2]-1)*100),pre=pre[1] if pre else None,prechg=R((pre[1]/c[-1]-1)*100) if pre else None,
        ma={a:R(b) for a,b in ma.items()},mm={a:R(b) for a,b in mm.items()},mid=mid(c,i),sht=short(x),
        rows=[[r[0][5:]]+[R(q) for q in r[1:5]]+[round(r[5]/1e3)] for r in d[-125:]],m30=[[r[0]]+[R(q) for q in r[1:5]]+[round(r[5]/1e3)] for r in x['m'][-305:]])
    f=x['f'];fc=[r[4] for r in f];q=len(fc)-1
    o['fm']={n:R(sm(fc,n,q)) for n in(20,60)}; op=next(r[1] for r in f if r[0][:5]==f[-1][0][:5])
    g5=lambda t,z:z if t else -z
    o['s5']=g5(fc[q]>o['fm'][20],35)+g5(o['fm'][20]>o['fm'][60],35)+g5(fc[q]>o['fm'][60],15)+g5(fc[q]>op,15)
    o['m5']=[[r[0]]+[R(z) for z in r[1:5]]+[round(r[5]/1e3)] for r in f[-150:]]
    mn=lambda s:(s[:5],int(s[6:8])*60+int(s[9:11]))
    ends=[(a,t+30) for a,t in (mn(r[0]) for r in x['m'])]; o['sig']=[]
    for a in range(20,len(f)):
        dy,tt=mn(f[a][0]); kk=max((n for n,e in enumerate(ends) if e<=(dy,tt+5)),default=-1)
        if kk>=240 and paper.big5(f,a) and m[kk]>sm(m,240,kk) and sm(m,20,kk)>sm(m,36,kk) and f[a][4]>sm(m,240,kk): o['sig'].append(f[a][0])
    if x['ext']: o['x5']=xb(x['ext']); o['x30']=xb(x['ext30'])
    v=[r[5] for r in d]
    if v[-1]: o['vr']=R(v[-1]/(sum(v[-21:-1])/20))
    if k[0]!='^':
        g=S.classify(s); o['type']=None
        if g:
            z=Z.zone(s,c[-1],g[1]); sp=(c[-1]-g[1])/c[-1]
            m1=S.m1_filter(s) if g[0]=='매수1' else True
            why='' if sp<=C.MAX_STOP_PCT else f'손절폭 {sp*100:.1f}% > 10%'
            if not why and z[0]==-9: why='저항이 너무 가까움'
            if not why and not m1: why='이격·상승폭 초과'
            o['type']=dict(n=S.TYPE_LABEL[g[0]],stop=R(g[1]),sp=R(sp*100,1),t1=R(c[-1]+1.5*(c[-1]-g[1])),ok=not why,why=why,zone=z[2])
        o['con']=R(w.get(k,0)*(c[-1]/c[-2]-1)*300)
        a=lambda n:(c[-2]>sm(c,n,i-1),c[-1]>sm(c,n,i))
        for n in(5,20,60):
            p,q=a(n)
            if p!=q: ev.append([k,KO[k],f"{n}일선 {'회복' if q else '이탈'}",1 if q else -1,n*10+w.get(k,1)])
        bars=sum(r[0][:5]==last[5:] for r in x['m'])
        g0=sm(m,20,j-bars)>sm(m,36,j-bars); g1=mm[20]>mm[36]
        if g0!=g1: ev.append([k,KO[k],f"30분봉 20·36선 {'골든크로스' if g1 else '데드크로스'}",1 if g1 else -1,100+w.get(k,1)])
        b0=m[j-bars]>sm(m,240,j-bars); b1=m[j]>mm[240]
        if b0!=b1: ev.append([k,KO[k],f"30분봉 240선 {'돌파' if b1 else '이탈'}",1 if b1 else -1,150+w.get(k,1)])
    T[k]=o
ev.sort(key=lambda e:-e[4])
ks=list(W)
wa=lambda f:sum(w[k]*f(k) for k in ks)
pos={k:{r[0]:i for i,r in enumerate(D[k]['d'])} for k in D}; cl={k:[r[4] for r in D[k]['d']] for k in D}
days=[r[0] for r in D['SOXL']['d']][-60:]
def hist(f):
    out=[]
    for d in days:
        z=[(w[k],f(cl[k],pos[k][d])) for k in ks if d in pos[k] and pos[k][d]>=64]
        out.append(R(sum(a*b for a,b in z)/sum(a for a,_ in z),1))
    return out
H=dict(mid=hist(mid),b20=hist(lambda c,i:100*(c[i]>sm(c,20,i))),b520=hist(lambda c,i:100*(sm(c,5,i)>sm(c,20,i))))
N=len(D['SOXL']['m']); assert all(len(D[k]['m'])==N and D[k]['m'][-1][0]==D['SOXL']['m'][-1][0] for k in ks),'30분봉 길이 불일치'
H['sht']=[R(wa(lambda k:short(D[k],i)),1) for i in range(N-65,N)]
H['b240']=[R(wa(lambda k:100*(D[k]['m'][i][4]>sm([r[4] for r in D[k]['m']],240,i))),1) for i in range(N-65,N)]
for s,n in(('SOXL','dx'),('^SOX','sox'),('^IXIC','ixic')): H[n]=[R((cl[s][i]/sm(cl[s],20,i)-1)*100) for i in range(len(cl[s])-60,len(cl[s]))]
v=[r[5] for r in D['SOXL']['d']]; H['vr']=[R(v[i]/(sum(v[i-20:i])/20)) for i in range(len(v)-60,len(v))]
# 분해 정확도: 최근 60일
err=[];sg=0
for d in days[1:]:
    i=pos['SOXL'][d]; a=(cl['SOXL'][i]/cl['SOXL'][i-1]-1)*100
    e=sum(w[k]*(cl[k][pos[k][d]]/cl[k][pos[k][d]-1]-1)*300 for k in ks); err.append(abs(e-a)); sg+=(e>0)==(a>0)
pk=[k for k in ks if T[k]['prechg'] is not None]
x=T['SOXL']; s=[(r[0],*r[1:6],r[4]*r[5]) for r in D['SOXL']['d']]
lo10=min(r[3] for r in D['SOXL']['d'][-10:]); lo60=min(r[3] for r in D['SOXL']['d'][-60:])
gate=max(x['ma'][20],x['mm'][240])
lo,stp,vv=volume_profile([r[2] for r in s[-120:]],[r[3] for r in s[-120:]],[r[4] for r in s[-120:]],[r[5] for r in s[-120:]])
hv=sorted(vv)[int(24*.7)]; shelf=next((lo+q*stp for q,z in enumerate(vv) if lo+q*stp>gate*1.02 and z>=hv),None)
# 점수 검증
ds=[r[0] for r in D['SOXL']['d']]; sc=cl['SOXL']; SC=[]
for d in ds:
    z=[(W[k],mid(cl[k],pos[k][d])) for k in W if d in pos[k] and pos[k][d]>=64]
    SC.append(sum(a*b for a,b in z)/sum(a for a,_ in z) if sum(a for a,_ in z)>.8*tot else None)
bk=[]
for h in(1,5,10):
    P=[(SC[i],(sc[i+h]/sc[i]-1)*100) for i in range(len(ds)-h) if SC[i] is not None]
    row=dict(h=h,all=round(100*sum(r>0 for _,r in P)/len(P)),n=len(P),c=[])
    for a,b in((-101,-50),(-50,0),(0,50),(50,101)):
        q=[r for t,r in P if a<=t<b]; row['c'].append([len(q),round(100*sum(r>0 for r in q)/len(q)),R(st.mean(q),1)])
    bk.append(row)
meta=dict(last=last,asof=G['at'],kind=G['kind'],open=G['open'],src='Yahoo Finance',wdate=WJ['date'],made=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'),sht=R(wa(lambda k:T[k]['sht']),0),mid=R(wa(lambda k:T[k]['mid']),0),H=H,days=[d[5:] for d in days],ev=ev[:26],
  est=R(sum(T[k]['con'] for k in ks),1),err=R(st.mean(err),1),sg=[sg,len(err)],pre=R(sum(w[k]*T[k]['prechg'] for k in pk)*3,1) if pk else None,precov=R(sum(w[k] for k in pk)*100,0),
  lv=dict(s2=R(lo60),s1=R(lo10),g=R(gate),r=R(shelf)),bk=bk,first=ds[next(i for i,q in enumerate(SC) if q is not None)])
with open(OUT,'w',encoding='utf-8') as f:
    f.write('[\n'+',\n'.join(json.dumps(z,ensure_ascii=False,separators=(',',':')) for z in [meta]+[T[k] for k in T])+'\n]')
print('SOXL',T['SOXL']['c'],'단기',meta['sht'],'중기',meta['mid'],'용량',os.path.getsize(OUT))
