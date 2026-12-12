"""Apply scripts/edition_overrides.json to data/games.json (idempotent) and regenerate js/games-data.js (through scripts/fallbacks.py)."""
import json
from pathlib import Path
B=str(Path(__file__).resolve().parent.parent)
ov=json.load(open(B+"/scripts/edition_overrides.json"))
g=json.load(open(B+"/data/games.json"))
def walk(items):
    for x in items:
        o=ov.get(str(x['bggId']))
        if o:
            x.update({k:v for k,v in o.items() if not k.startswith('_')})
        walk(x.get('expansions') or [])
walk(g)
json.dump(g,open(B+"/data/games.json","w"),indent=1,ensure_ascii=False)
import fallbacks
fallbacks.write_games_js(g)
print("applied",len(ov),"overrides")
