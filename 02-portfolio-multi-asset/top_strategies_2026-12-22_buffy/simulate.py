import json, math, datetime as dt
from collections import defaultdict

HUB='docs/strategy_hub/strategies_hub.json'
META='docs/strategy_hub/strategies.json'
TRADES='docs/strategy_hub/all_trades.json'
OUT='/tmp/top_strategy_sim_final.json'
START=dt.date(2024,1,1)
END=dt.date(2026,12,22)

hub=json.load(open(HUB))
meta={r['id']:r for r in json.load(open(META))['rows']}
lb={r['id']:r for r in hub['class_baseline_leaderboard']}
trades=json.load(open(TRADES))

by=defaultdict(list)
for x in trades:
    if x.get('tier')!='BACKTEST': continue
    if not isinstance(x.get('net_pct'),(int,float)): continue
    sid=x.get('strategy_id')
    if sid: by[sid].append(x)

bycls=defaultdict(list)
for sid,r in meta.items():
    L=lb.get(sid,{})
    score=L.get('excess_pct')
    if score is None:
        score=r.get('excess_ann_pct_per_year') if r.get('excess_ann_pct_per_year') is not None else r.get('ann_pct_per_year')
    flag=L.get('flag') or ''
    if r['status'] in ('ELIMINATED','QUARANTINED','RETIRED','BLOCKED_ON_DATA'): continue
    if sid.startswith('BH-') or 'buyhold' in r['name'].lower(): continue
    if (r.get('n_closed_trades') or 0)<20: continue
    if flag=='IMPLAUSIBLE': continue
    if not isinstance(score,(int,float)): continue
    bycls[r['asset_class']].append((score,sid))
sel={}
for ac,lst in bycls.items():
    lst.sort(reverse=True)
    sel[ac]=[sid for _,sid in lst[:3]]

def sleeve_series(sid):
    daily=defaultdict(list); ntr=0
    for tr in by.get(sid,[]):
        try: a=dt.date.fromisoformat(str(tr['entry_ts'])[:10])
        except Exception: continue
        if a < START or a > END: continue
        try: b=dt.date.fromisoformat(str(tr.get('exit_ts'))[:10]) if tr.get('exit_ts') else a
        except Exception: b=a
        if b<a: b=a
        if b>END: b=END
        ntr+=1
        hold=max(1,(b-a).days)
        for i in range(hold):
            day=a+dt.timedelta(days=i)
            if day<=END: daily[day].append(tr['net_pct']/hold)
    if not daily: return None,ntr
    return {d:(sum(v)/len(v))/100.0 for d,v in daily.items()},ntr

cache={sid:sleeve_series(sid) for sids in sel.values() for sid in sids}

def combine(weighted):
    total=sum(w for _,w in weighted)
    out=defaultdict(float)
    for sid,w in weighted:
        rets,_=cache[sid]
        if not rets: continue
        for d,r in rets.items(): out[d]+=(w/total)*r
    return dict(out)

def metrics(rets,label,ntr):
    days=[]; vals=[]; d=START
    while d<=END:
        days.append(d); vals.append(rets.get(d,0.0) if rets else 0.0); d+=dt.timedelta(days=1)
    nav=peak=1.0; mdd=0.0
    for r in vals:
        nav*=1+r
        if nav>peak: peak=nav
        dd=(peak-nav)/peak if peak>0 else 0
        if dd>mdd: mdd=dd
    span=(END-START).days
    cagr=(nav**(365.25/span)-1)*100 if nav>0 else None
    # monthly returns
    mrets=[]; cur=dt.date(START.year,START.month,1)
    while cur<=END:
        nxt=dt.date(cur.year+(cur.month==12), cur.month%12+1,1)
        r=1.0; x=cur
        while x<nxt and x<=END:
            r*=1+(rets.get(x,0.0) if rets else 0.0); x+=dt.timedelta(days=1)
        mrets.append(r-1); cur=nxt
    if len(mrets)>1:
        mu=sum(mrets)/len(mrets); var=sum((x-mu)**2 for x in mrets)/(len(mrets)-1)
        sharpe=(mu/(var**0.5)*(12**0.5)) if var>0 else None
    else: sharpe=None
    return dict(label=label, ntr=ntr, nav=nav, final_1k=1000*nav, final_5k=5000*nav,
                total_ret_pct=(nav-1)*100, cagr_pct=cagr, mdd_pct=mdd*100,
                sharpe_monthly=sharpe, months=len(mrets))

def add(*series):
    out=defaultdict(float)
    for w,rets in series:
        for d,r in rets.items(): out[d]+=w*r
    return dict(out)

results={}
for ac,sids in sorted(sel.items()):
    r1,n1=cache[sids[0]]
    top1=metrics(r1,sids[0],n1)
    w3=[(sid,1/len(sids)) for sid in sids]
    r3=combine(w3); n3=sum(cache[sid][1] for sid in sids)
    top3=metrics(r3,'top3mix',n3)
    blend=metrics(add((0.5,r1),(0.5,r3)),'blend',n1+n3)
    results[ac]={'top1':top1,'top3':top3,'blend':blend,'sids':sids,
                 'meta':{sid:{'name':meta[sid]['name'],'status':meta[sid]['status'],'n_total':meta[sid]['n_closed_trades'],'n_window':cache[sid][1]} for sid in sids}}

w1=[(sel[ac][0],1/len(sel)) for ac in sel]
g1=metrics(combine(w1),'global_top1_mix',sum(cache[sid][1] for sid,_ in w1))
w3=[(sid,(1/len(sel))*(1/len(sel[ac]))) for ac in sel for sid in sel[ac]]
g3=metrics(combine(w3),'global_top3_mix',sum(cache[sid][1] for sid,_ in w3))
gblend=metrics(add((0.5,combine(w1)),(0.5,combine(w3))),'global_blend',g1['ntr']+g3['ntr'])
w3eq=[(sid,1) for ac in sel for sid in sel[ac]]
g3eq=metrics(combine(w3eq),'global_top3_equal_strategy',sum(cache[sid][1] for sid,_ in w3eq))

out={'window':[str(START),str(END)],'selection':'active (not ELIMINATED/QUARANTINED/RETIRED/BLOCKED_ON_DATA), not buyhold, n>=20, not IMPLAUSIBLE; top by annualized excess return (leaderboard excess, else ann)','selected':sel,'results':results,'global':{'top1':g1,'top3':g3,'blend':gblend,'top3_eq_strat':g3eq}}
json.dump(out,open(OUT,'w'),indent=2,default=str)

def row(m):
    sh='n/a' if m['sharpe_monthly'] is None else f"{m['sharpe_monthly']:.2f}"
    return f"{m['label']} | n={m['ntr']} | ${m['final_1k']:,.0f} | ${m['final_5k']:,.0f} | {m['total_ret_pct']:+.1f}% | {m['cagr_pct']:+.1f}% | -{m['mdd_pct']:.1f}% | {sh}"
print('WINDOW',START,END)
for ac in sorted(results):
    r=results[ac]
    print('\n',ac, 'sids:', ', '.join(r['sids']))
    print(' top1:', row(r['top1']))
    print(' top3:', row(r['top3']))
    print(' blend:', row(r['blend']))
print('\nGLOBAL')
for k in ['top1','top3','blend','top3_eq_strat']:
    print(' ',row(out['global'][k]))
