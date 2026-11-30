# Poredi najbolje timove po broju T2 igraca (sa/bez promene trenera), runda 15
import sys, io, contextlib, itertools
sys.argv=["x","--config","round15.json","--players","round15_players.csv"]
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("round_optimizer.py").read())
BART=float(__import__("os").environ.get("BART","8.0"))  # cena Bartzokasa
inc=["Joseph","Papanikolaou","Ward","MillerMcIntyre","Hall","Milutinov","Dobric","Abalde"]
spare0=101-6.2-cost(mine)
res=[]
for coach in (False,True):
    ntr=4-(1 if coach else 0)
    budget=spare0+(6.2-BART if coach else 0)
    for k in range(0,ntr+1):
        for outs in itertools.combinations(mine,k):
            pools=[[i for i in inc if P[i]["pos"]==P[o]["pos"]] for o in outs]
            for ins in itertools.product(*pools):
                if len(set(ins))<len(ins): continue
                r=(set(mine)-set(outs))|set(ins)
                left=budget+cost(mine)-cost(r)
                if left<-1e-9: continue
                t2=sum(P[n]["turn"]==2 for n in r)
                res.append((t2,coach,outs,ins,left,r))
print(len(res))
best={}
for t2,coach,outs,ins,left,r in res:
    key=(t2,coach)
    d=det_value(list(r))
    if key not in best or d>best[key][0]: best.setdefault(key,None); best[key]=(d,outs,ins,left,r)
# MC top per key (recompute with MC over top 15 det for each key)
from collections import defaultdict
grp=defaultdict(list)
for t2,coach,outs,ins,left,r in res: grp[(t2,coach)].append((det_value(list(r)),outs,ins,left,r))
for key in sorted(grp):
    cand=sorted(grp[key],key=lambda x:-x[0])[:12]
    sc=[(mc_value(list(c[4]),800)[0],c) for c in cand]
    m,c=max(sc,key=lambda x:x[0]); m=mc_value(list(c[4]),4000)[0]
    coachfp=14.0 if key[1] else 2.7
    print(f"T2={key[0]} trener={'Bartzokas' if key[1] else 'Laso'}: igraci {m:.1f} + trener {coachfp} = {m+coachfp:.1f} | ostaje {c[3]:.1f} | " + ", ".join(f"{o}->{i}" for o,i in zip(c[1],c[2])))
