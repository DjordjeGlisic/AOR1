# EuroLeague Fantasy – predlog trejdova

```
pip install requests
python fantasy_trades.py            # poslednjih 5 kola, roster.json + prices.csv
python fantasy_trades.py --no-web   # bez pretrage fantasy sajtova
```

- `roster.json` – tvoj tim, budzet (98), broj trejdova (4), sledece kolo i dozvoljeni timovi
  (OLY, Zvezda=RED, Hapoel=HTA, Bayern=MUN, Milano=MIL, Monaco=MCO – menjaj po potrebi).
- `prices.csv` – cene igraca iz aplikacije (`name,team,pos,credits`). Samo igraci sa cenom
  ulaze u optimizaciju trejdova; tabela PIR-a se ispisuje za sve.
- Podaci: `api-live.euroleague.net` (utakmice po kolu) i `live.euroleague.net/api/Boxscore` (PIR = Valuation).
- Vrednost tima = kapiten x2 + 5 sledecih 100% + klupa 50%; trejd uvek ista pozicija (G/F/C).
  Prosek je korigovan za propustene utakmice (DNP/povreda).

## Optimizator kola (round_optimizer.py)

```
python round_optimizer.py --config round14.json --players round14_players.csv
```
- Projekcija = ansambl: tezinski prosek forme, bajesovsko sazimanje (regresija ka proseku), trzisna cena.
- Faktor meca iz domacinstva i verovatnoce pobede (kladionicarske kvote) u `round14.json`.
- Kvote: P(>=20), P(>=30) i fer kvota po igracu.
- Monte Carlo sa korelacijom saigraca i re-optimizacijom postave izmedju T1 i T2.
- Za novo kolo: kopiraj `round14.json` / `round14_players.csv`, azuriraj termine, kvote, cene i PIR.

## Rizik da igrac ne igra (dodato posle 17. kola – Vezenkov DNP)
- Kolona `play` u `roundXX_players.csv` (nije obavezna): verovatnoca da igrac igra.
  Broj 0–1 ili status: `OUT`=0, `DOUBT`/`Q`=0.5, `GTD`/`PROBABLE`=0.8. Prazno = `base_play` (podrazumevano 0.95).
- Ako u napomeni pise `POVREDJEN`, `OUT`, `DNP` ili `NE IGRA`, a `play` je prazno, igrac se racuna kao 0.
- Monte Karlo simulira i "nije igrao" (0 poena), pa skripta sama izbegava rizicne kapitene
  i ceni rezerve iz T2.
- Na kraju se ispisuje **PROVERI PRE SAVE**: rizicni igraci, procenjene cene, nepoznat raspored
  i pravilo za kapitena posle T1.

## Zvanicni EuroLeague API (el_live.py)
Okruzenje `AOR1` dozvoljava `api-live.euroleague.net`, `live.euroleague.net`, `feeds.incrowdsports.com` (bez kljuca).
- `python el_live.py build --round 18 --base round17_players.csv --config round17.json`
  pravi `round18.json` + `round18_players.csv`: raspored, T1/T2 po danu, verovatnoce pobede iz gol-razlike,
  PIR sezona / poslednjih 5, kolona `play` za igrace koji su propustili poslednje utakmice.
- `python el_live.py live --round 17 --players round17_players.csv` – uzivo PIR mojih igraca, ko nije igrao, zamene posle T1.
- `python el_live.py coaches --round 18` – ocekivani poeni trenera za sve timove.
Cene i fantasy pozicije API ne daje: uzimaju se iz `--base` CSV-a; novi igraci dobijaju procenu (`credits_known=0`).
