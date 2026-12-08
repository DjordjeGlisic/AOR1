# Runda 16: najbolji tim po broju T2 igraca (max 4 trejda), Vezenkov/Wright opcije
import sys, io, contextlib, itertools
sys.argv=["x","--config","round16.json","--players","round16_players.csv","--sims","10","--screen-sims","10","--beam","5"]
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("round_optimizer.py").read())
budget=101-10.8
cands=[n for n in P if n not in mine and P[n]["proj"]>0 and P[n]["team"]!="BAR"]
from collections import defaultdict
grp=defaultdict(list)
for k in range(0,4):
    for outs in itertools.combinations(mine,k):
        pools=[[c for c in cands if P[c]["pos"]==P[o]["pos"]] for o in outs]
        for ins in itertools.product(*pools):
            if len(set(ins))<len(ins): continue
            r=(set(mine)-set(outs))|set(ins)
            if cost(r)>budget+1e-9: continue
            t2=sum(P[n]["turn"]==2 for n in r)
            grp[t2].append((det_value(list(r)),outs,ins,r))
for t2 in sorted(grp):
    top=sorted(grp[t2],key=lambda x:-x[0])[:20]
    sc=sorted(((mc_value(list(c[3]),600)[0],c) for c in top),key=lambda x:-x[0])[:3]
    for m,c in sc:
        m=mc_value(list(c[3]),3000)[0]
        print(f"T2={t2}: {m:6.1f} FP | ostaje {budget-cost(c[3]):.1f} | "+(", ".join(f'{o}->{i}' for o,i in zip(c[1],c[2])) or 'bez trejda'))
r=(set(mine)-{"Vezenkov","Davidovac","Diop"})|{"Kurucs","Ward","Wright"}
show("R16 preporuka", list(r), [("Vezenkov","Kurucs"),("Davidovac","Ward"),("Diop","Wright")], 4000)
