#!/usr/bin/env python3
"""
EuroLeague LIVE podaci (zvanicni API, bez kljuca) -> ulaz za round_optimizer.py

Izvori:
  api-live.euroleague.net/v2/...           raspored, rezultati, rosteri (pozicije)
  live.euroleague.net/api/Boxscore         PIR (Valuation), minuti, DNP po utakmici

Komande:
  python el_live.py build --round 18 --base round17_players.csv
      -> round18.json + round18_players.csv (raspored, T1/T2, verovatnoce pobede iz
         gol-razlike, PIR sezona / poslednjih 5, ko je propustio utakmice -> kolona play)
  python el_live.py live --round 17 --players round17_players.csv
      -> uzivo: koliko je svaki moj igrac napravio u kolu, ko nije igrao, koga ubaciti
  python el_live.py coaches --round 18
      -> ocekivani poeni trenera za sve timove u kolu

Cene (krediti) i fantasy pozicije API ne daje: uzimaju se iz --base CSV-a,
a za nove igrace se procenjuju (credits_known=0) -> proveri u aplikaciji.
"""
import argparse, csv, json, os, re, sys, time, urllib.request
from statistics import NormalDist

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, ".cache")
SEASON = "E2026"
API = "https://api-live.euroleague.net/v2/competitions/E/seasons/" + SEASON
BOX = "https://live.euroleague.net/api/Boxscore?gamecode={}&seasoncode=" + SEASON

# kodovi iz aplikacije (tvCode); stari kodovi iz ranijih CSV-ova -> novi
TEAM_ALIAS = {"RED": "CZV", "BAS": "KBA", "FEN": "FBT", "EFE": "EFS", "PRS": "PBB", "BES": "BJK",
              "MAD": "RMB", "MUN": "BAY", "TEL": "MTA", "PAN": "PAO", "IST": "EFS", "ULK": "FBT", "PAM": "VBC"}
# dozvoljeni timovi (tvoja pravila: bez crno-belih PAR/VIR/BJK, bez ZAL, VBC, PBB, PAO, FBT)
ALLOWED = ["OLY", "CZV", "HTA", "BAY", "MIL", "RMB", "KBA", "BAR", "MTA", "DUB", "EFS", "ASV"]
NAME_ALIAS = {"mckwright": "wrightiv"}  # CSV ime -> prezime u API-ju
POS = {"Guard": "G", "Forward": "F", "Center": "C"}
N = NormalDist()


def tv(code):
    code = (code or "").strip().upper()
    return TEAM_ALIAS.get(code, code)


def get(url, cache_name=None, max_age=None):
    """GET JSON sa kesom. max_age=None -> kes vazi zauvek (zavrsene utakmice)."""
    path = os.path.join(CACHE, cache_name) if cache_name else None
    if path and os.path.exists(path) and (max_age is None or time.time() - os.path.getmtime(path) < max_age):
        return json.load(open(path))
    req = urllib.request.Request(url, headers={"User-Agent": "el-fantasy-script"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.loads(r.read().decode("utf-8"))
    if path:
        os.makedirs(CACHE, exist_ok=True)
        json.dump(data, open(path, "w"))
    return data


def games():
    return get(API + "/games", "games.json", max_age=600)["data"]


def boxscore(game, live=False):
    name = None if (live or not game["played"]) else f"box_{game['gameCode']}.json"
    try:
        return get(BOX.format(game["gameCode"]), name)
    except Exception:
        return None


def norm(s):
    return re.sub(r"[^a-z]", "", s.lower())


def last_name(api_name):
    return norm(api_name.split(",")[0])


def mins(m):
    if not m or m == "DNP":
        return 0.0
    mm, _, ss = m.partition(":")
    return int(mm) + int(ss or 0) / 60


# ------------------------------------------------------------------ statistika sezone iz box score-ova
def season_stats(gl, upto_round):
    """PIR po igracu za sve odigrane utakmice do kola upto_round (ukljucivo)."""
    played = sorted([g for g in gl if g["played"] and g["round"] <= upto_round], key=lambda g: g["utcDate"])
    team_games = {}   # tim -> lista (round, set igraca koji su igrali)
    pl = {}           # (tim, prezime) -> dict
    margin = {}       # tim -> lista razlika
    for g in played:
        b = boxscore(g)
        h, a = tv(g["local"]["club"]["tvCode"]), tv(g["road"]["club"]["tvCode"])
        hs, as_ = g["local"]["score"], g["road"]["score"]
        margin.setdefault(h, []).append(hs - as_)
        margin.setdefault(a, []).append(as_ - hs)
        if not b:
            continue
        for side, team in zip(b["Stats"], (h, a)):
            # box score navodi timove redom domacin, gost
            played_set = set()
            for p in side["PlayersStats"]:
                key = (team, last_name(p["Player"]))
                d = pl.setdefault(key, {"name": p["Player"], "team": team, "code": p["Player_ID"].strip().lstrip("P"),
                                        "games": {}})
                m = mins(p["Minutes"])
                if m > 0:
                    played_set.add(key)
                    d["games"][g["round"]] = (p["Valuation"], m)
            team_games.setdefault(team, []).append((g["round"], played_set))
    return pl, team_games, margin


def player_summary(d, tgames):
    rounds = [r for r, _ in tgames]
    played = [d["games"][r] for r in rounds if r in d["games"]]
    if not played:
        return None
    pir = [v for v, _ in played]
    last5 = [d["games"][r][0] for r in rounds[-5:] if r in d["games"]]
    miss = 0
    for r in reversed(rounds):          # uzastopno propustene poslednje utakmice
        if r in d["games"]:
            break
        miss += 1
    return {"season": sum(pir) / len(pir), "recent": (sum(last5) / len(last5)) if last5 else sum(pir) / len(pir),
            "n": len(pir), "min": sum(m for _, m in played) / len(played), "miss": miss,
            "last": d["games"].get(rounds[-1], (None,))[0] if rounds else None}


def play_from_miss(miss):
    return {0: "", 1: "0.5", 2: "0.25"}.get(miss, "0")


# ------------------------------------------------------------------ raspored kola + verovatnoce
def round_fixtures(gl, rnd, margin):
    rg = sorted([g for g in gl if g["round"] == rnd], key=lambda g: g["utcDate"])
    days = sorted({g["utcDate"][:10] for g in rg})
    fx = {}
    for g in rg:
        h, a = tv(g["local"]["club"]["tvCode"]), tv(g["road"]["club"]["tvCode"])
        turn = 1 if g["utcDate"][:10] == days[0] else 2
        mh = sum(margin.get(h, [0])) / max(1, len(margin.get(h, [])))
        ma = sum(margin.get(a, [0])) / max(1, len(margin.get(a, [])))
        exp = (mh - ma) / 2 + 3.0                    # +3 prednost domaceg terena
        ph = min(0.95, max(0.05, N.cdf(exp / 11.0)))
        fx[h] = {"opp": f"vs {a}", "turn": turn, "home": True, "win": round(ph, 2), "date": g["utcDate"]}
        fx[a] = {"opp": f"@ {h}", "turn": turn, "home": False, "win": round(1 - ph, 2), "date": g["utcDate"]}
    return fx


def coach_fp(p):
    sd = 12.0
    mu = sd * N.inv_cdf(min(0.99, max(0.01, p)))
    d = NormalDist(mu, sd)
    t = lambda lo, hi: d.cdf(hi) - d.cdf(lo)
    return (10 * t(0, 10) + 20 * t(10, 20) + 25 * t(20, 999)
            - 10 * t(-10, 0) - 15 * t(-20, -10) - 20 * t(-999, -20))


# ------------------------------------------------------------------ build
def roster_positions(team):
    try:
        ppl = get(f"{API}/clubs/{team}/people", f"people_{team}.json", max_age=86400 * 3)
    except Exception:
        return {}
    return {last_name(x["person"]["name"]): POS.get(x.get("positionName"), "F")
            for x in ppl if x.get("type") == "J"}


def api_club_code(gl, team):
    for g in gl:
        for s in ("local", "road"):
            if tv(g[s]["club"]["tvCode"]) == team:
                return g[s]["club"]["code"]
    return team


def cmd_build(a):
    gl = games()
    pl, tg, margin = season_stats(gl, a.round - 1)
    fx = round_fixtures(gl, a.round, margin)
    base = {}
    if a.base and os.path.exists(a.base):
        for r in csv.DictReader(open(a.base)):
            r["team"] = tv(r["team"])
            base[(r["team"], NAME_ALIAS.get(norm(r["name"]), norm(r["name"])))] = r
    teams = [t for t in (a.teams.split(",") if a.teams else ALLOWED)]
    rows, seen = [], set()
    for team in teams:
        if team not in fx:
            continue
        pos_map = roster_positions(api_club_code(gl, team))
        for (t, ln), d in pl.items():
            if t != team:
                continue
            s = player_summary(d, tg.get(team, []))
            b = base.get((t, ln))
            if not s or (not b and (s["season"] < a.min_pir or s["n"] < 3)):
                continue
            seen.add((t, ln))
            est = round(min(20.0, max(4.0, 0.8 * s["season"] + 1)), 1)
            note = []
            if s["miss"]:
                note.append(f"propustio poslednje {s['miss']} ut.")
            if s["last"] is not None:
                note.append(f"prosla ut. PIR {s['last']}")
            rows.append({
                "name": b["name"] if b else d["name"].split(",")[0].title().replace(" ", ""),
                "team": team, "pos": (b["pos"] if b else pos_map.get(ln, "F")),
                "credits": b["credits"] if b else est,
                "credits_known": b["credits_known"] if b else 0,
                "season_pir": round(s["season"], 1), "recent_pir": round(s["recent"], 1),
                "prior_pir": b["prior_pir"] if b else round(s["season"], 1),
                "n_games": s["n"], "role": 1.0,
                "mine": b["mine"] if b else 0,
                "note": "; ".join(note) + (" [API]" if not b else ""),
                "play": play_from_miss(s["miss"]),
            })
    # igraci iz base koje API nije nasao (npr. ime se ne poklapa) -> zadrzi, uz upozorenje
    for key, b in base.items():
        if key not in seen and b.get("mine") == "1" and b["team"] in fx:
            b = dict(b)
            b["note"] = "NIJE NADJEN U API-JU - proveri ime/tim; " + b.get("note", "")
            b.setdefault("play", "")
            rows.append(b)
            print(f"UPOZORENJE: {b['name']} ({b['team']}) nije nadjen u box score-ovima", file=sys.stderr)
    out = a.out or f"round{a.round}"
    fields = ["name", "team", "pos", "credits", "credits_known", "season_pir", "recent_pir", "prior_pir",
              "n_games", "role", "mine", "note", "play"]
    with open(os.path.join(HERE, out + "_players.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    prev = {}
    if a.config and os.path.exists(a.config):
        prev = json.load(open(a.config))
    cfg = {"round": a.round, "budget": prev.get("budget", 101.0),
           "head_coach_credits": prev.get("head_coach_credits", 8.0),
           "max_trades": prev.get("max_trades", 4), "captain_multiplier": 2.0, "base_play": 0.95,
           "_note": "Generisano iz EuroLeague API-ja (el_live.py). T1 = prvi dan kola. Verovatnoce iz gol-razlike. "
                    "Budzet/trener/trejdove proveri u aplikaciji.",
           "fixtures": {t: {k: v for k, v in f.items() if k != "date"} for t, f in fx.items()}}
    json.dump(cfg, open(os.path.join(HERE, out + ".json"), "w"), indent=2)
    print(f"{out}.json + {out}_players.csv: {len(rows)} igraca, {len(fx)} timova u kolu {a.round}")
    days = sorted({f['date'][:10] for f in fx.values()})
    print("T1 = " + days[0] + ("  |  T2 = " + ", ".join(days[1:]) if len(days) > 1 else ""))
    risky = [r for r in rows if r["play"] not in ("", None) and r.get("mine") in ("1", 1)]
    for r in risky:
        print(f"  ! {r['name']}: {r['note']} -> play={r['play']}")


# ------------------------------------------------------------------ live
def cmd_live(a):
    gl = games()
    rg = [g for g in gl if g["round"] == a.round]
    mine = [r for r in csv.DictReader(open(a.players)) if r["mine"] == "1"]
    stats = {}   # (tim, prezime) -> (PIR, min) ili "DNP"
    status = {}  # tim -> 'zavrseno'/'uzivo'/'nije pocelo'
    for g in rg:
        h, aw = tv(g["local"]["club"]["tvCode"]), tv(g["road"]["club"]["tvCode"])
        b = boxscore(g, live=not g["played"])
        st = "zavrseno" if g["played"] else ("uzivo" if b and b.get("Live") else "nije pocelo")
        status[h] = status[aw] = st
        if not b or st == "nije pocelo":
            continue
        for side, team in zip(b["Stats"], (h, aw)):
            for p in side["PlayersStats"]:
                m = mins(p["Minutes"])
                stats[(team, last_name(p["Player"]))] = (p["Valuation"], m) if m > 0 else "DNP"
    print(f"=== KOLO {a.round} UZIVO ===")
    out = []
    for r in mine:
        t = tv(r["team"])
        key = (t, NAME_ALIAS.get(norm(r["name"]), norm(r["name"])))
        st = status.get(t, "?")
        v = stats.get(key)
        if st == "nije pocelo":
            txt = "jos nije igrao"
        elif v == "DNP" or (v is None and st == "zavrseno"):
            txt = "NIJE IGRAO (0)"
        elif v is None:
            txt = "nema podataka"
        else:
            txt = f"PIR {v[0]} ({v[1]:.0f} min)" + (" - uzivo" if st == "uzivo" else "")
        out.append((r["name"], t, r["pos"], st, txt, v))
        print(f"  {r['pos']} {r['name']:<15}{t:<5}{txt}")
    done = [o for o in out if o[3] == "zavrseno"]
    wait = [o for o in out if o[3] == "nije pocelo"]
    if done and wait:
        weak = sorted(done, key=lambda o: (o[5][0] if isinstance(o[5], tuple) else -99))
        print("\nZAMENE (ubaci igraca koji jos nije igrao umesto najslabijeg koji je zavrsio):")
        for o in weak[:3]:
            print(f"  najslabiji: {o[0]} ({o[4]})")
        print("  na raspolaganju: " + ", ".join(f"{o[0]} ({o[2]})" for o in wait))
        print("  kapiten: ako kapiten iz T1 ima malo ili nije igrao -> prebaci na najboljeg iz T2")


def cmd_coaches(a):
    gl = games()
    _, _, margin = season_stats(gl, a.round - 1)
    fx = round_fixtures(gl, a.round, margin)
    print(f"{'tim':<5}{'mec':<10}{'T':<3}{'P(pob)':>7}{'trener FP':>10}")
    for t, f in sorted(fx.items(), key=lambda x: -coach_fp(x[1]["win"])):
        print(f"{t:<5}{f['opp']:<10}T{f['turn']:<2}{f['win']:>6.0%}{coach_fp(f['win']):>10.1f}"
              + ("" if t in ALLOWED else "   (iskljucen tim)"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build"); b.add_argument("--round", type=int, required=True)
    b.add_argument("--base"); b.add_argument("--config"); b.add_argument("--out")
    b.add_argument("--teams"); b.add_argument("--min-pir", type=float, default=6.0)
    l = sub.add_parser("live"); l.add_argument("--round", type=int, required=True); l.add_argument("--players", required=True)
    c = sub.add_parser("coaches"); c.add_argument("--round", type=int, required=True)
    a = ap.parse_args()
    {"build": cmd_build, "live": cmd_live, "coaches": cmd_coaches}[a.cmd](a)
