# najbolji tim po broju T2 igraca (beam po T2 ogranicenju)
import sys, io, contextlib
sys.argv=["x","--config","round16.json","--players","round16_players.csv","--sims","10","--screen-sims","10","--beam","5"]
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("round_optimizer.py").read())
budget=101-10.8
cands=[n for n in P if n not in mine and P[n]["proj"]>0]
front=[(det_value(mine),frozenset(mine),())]; allr={frozenset(mine):front[0]}
for d in range(3):
    nxt={}
    for _,r,mv in front:
        for o in r:
            if o in {m[1] for m in mv}: continue
            for i in cands:
                if i in r or P[i]["pos"]!=P[o]["pos"]: continue
                nr=frozenset((r-{o})|{i})
                if nr in nxt or nr in allr or cost(nr)>budget+1e-9: continue
                nxt[nr]=(det_value(list(nr)),nr,mv+((o,i),))
    front=sorted(nxt.values(),key=lambda x:-x[0])[:400]
    allr.update({x[1]:x for x in front})
from collections import defaultdict
g=defaultdict(list)
for x in allr.values(): g[sum(P[n]["turn"]==2 for n in x[1])].append(x)
for t2 in sorted(g):
    top=sorted(g[t2],key=lambda x:-x[0])[:12]
    m,c=max(((mc_value(list(c[1]),600)[0],c) for c in top),key=lambda x:x[0])
    m=mc_value(list(c[1]),3000)[0]
    print(f"T2={t2}: {m:6.1f} | ostaje {budget-cost(c[1]):.1f} | "+", ".join(f"{o}->{i}" for o,i in c[2]))
r=(set(mine)-{"Vezenkov","Diop","DaSilva"})|{"Kurucs","Wright","Clyburn"}
show("R16 preporuka (+ trener Itoudis)", list(r), [("Vezenkov","Kurucs"),("Diop","Wright"),("DaSilva","Clyburn")], 4000)
