# najbolji tim po broju T1/T2 igraca (beam po grupi T2), 19. kolo bez Monekea
import sys, io, contextlib
from collections import defaultdict
S="/tmp/claude-0/s/108866585260/scratchpad"
NT=int(sys.argv[1]) if len(sys.argv)>1 else 4
sys.argv=["x","--config","round19.json","--players",f"{S}/r19nomon.csv","--sims","10","--screen-sims","10","--beam","5"]
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("round_optimizer.py").read())
budget=104.1-7.1
t2=lambda r: sum(P[n]["turn"]==2 for n in r)
cands=[n for n in P if n not in mine and P[n]["proj"]>0]
start=(det_value(mine),frozenset(mine),())
allr={start[1]:start}; front=[start]
for d in range(NT):
    nxt={}
    for _,r,mv in front:
        for o in r:
            if o in {m[1] for m in mv}: continue
            for i in cands:
                if i in r or P[i]["pos"]!=P[o]["pos"]: continue
                nr=frozenset((r-{o})|{i})
                if nr in nxt or nr in allr or cost(nr)>budget+1e-9: continue
                nxt[nr]=(det_value(list(nr)),nr,mv+((o,i),))
    g=defaultdict(list)
    for x in nxt.values(): g[t2(x[1])].append(x)
    front=[y for k in g for y in sorted(g[k],key=lambda x:-x[0])[:120]]
    allr.update({x[1]:x for x in front})
g=defaultdict(list)
for x in allr.values(): g[t2(x[1])].append(x)
for k in sorted(g):
    top=sorted(g[k],key=lambda x:-x[0])[:10]
    m,c=max(((mc_value(list(c[1]),800)[0],c) for c in top),key=lambda x:x[0])
    m=mc_value(list(c[1]),3000)[0]
    print(f"T1/T2={10-k}/{k}: {m:6.1f} | ostaje {budget-cost(c[1]):.1f} | "+", ".join(f"{o}->{i}({P[i]['team']} T{P[i]['turn']} {P[i]['credits']})" for o,i in c[2]))
if NT==0:
    mv=[("Saric","Leaf"),("Spagnolo","JonesCZV"),("Forrest","WashingtonJr"),("Papanikolaou","Wainright")]
    r=(set(mine)-{o for o,_ in mv})|{i for _,i in mv}
    show("R19 balans 5/5", list(r), mv, 4000)
    for n in ["Leaf","JonesCZV","WashingtonJr","Wainright"]: print(n,P[n]["team"],P[n]["opp"],P[n]["credits"],"proj",round(P[n]["proj"],1),"sez",P[n]["season_pir"],"rec",P[n]["recent_pir"])
