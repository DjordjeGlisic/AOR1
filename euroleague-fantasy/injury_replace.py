# Runda 15: Maledon i Abalde povredjeni (role=0) -> najbolje zamene, 0/1/2 trejda
import sys, io, contextlib, itertools, os
sys.argv=["x","--config","round15.json","--players","round15_players.csv"]
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("round_optimizer.py").read())
COACH=float(os.environ.get("COACH","10.6"))
spare=101-COACH-cost(mine)
print(f"slobodno kredita: {spare:.1f}")
outs_all=["Maledon","Abalde"]
cands=[n for n in P if n not in mine and P[n]["proj"]>0]
opts=[]
for k in (0,1,2):
    for outs in itertools.combinations(outs_all,k):
        pools=[[c for c in cands if P[c]["pos"]==P[o]["pos"] or True] for o in outs]
        for ins in itertools.product(*pools):
            if len(set(ins))<len(ins): continue
            r=(set(mine)-set(outs))|set(ins)
            g=sum(P[n]["pos"]=="G" for n in r); f=sum(P[n]["pos"]=="F" for n in r); c=sum(P[n]["pos"]=="C" for n in r)
            if (g,f,c)!=(4,4,2): continue
            left=spare+cost(mine)-cost(r)
            if left<-1e-9: continue
            opts.append((det_value(list(r)),outs,ins,left,r))
from collections import defaultdict
grp=defaultdict(list)
for o in opts: grp[len(o[1])].append(o)
for k in sorted(grp):
    top=sorted(grp[k],key=lambda x:-x[0])[:15]
    sc=sorted(((mc_value(list(c[4]),800)[0],c) for c in top),key=lambda x:-x[0])[:5]
    print(f"\n== {k} trejd(a) ==")
    for m,c in sc:
        m=mc_value(list(c[4]),3000)[0]
        print(f"{m:6.1f} FP | ostaje {c[3]:.1f} | "+(", ".join(f"{o}->{i} ({P[i]['team']} {P[i]['credits']}, T{P[i]['turn']}, proj {P[i]['proj']:.1f})" for o,i in zip(c[1],c[2])) or "bez trejda"))
best=max(grp[2],key=lambda x:x[0])
r=(set(mine)-{"Maledon","Abalde"})|{"Micic","DaSilva"}
show("Najbolje: Maledon->Micic, Abalde->DaSilva", list(r), [("Maledon","Micic"),("Abalde","DaSilva")], 3000)
