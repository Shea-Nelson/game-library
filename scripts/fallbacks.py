"""One place that writes (and checks) the JS fallback copies of the data files.

The page loads data/games.json and data/videogames.json with fetch. When fetch fails
(for example, opening the file straight from disk) it falls back to js/games-data.js and
js/videogames-data.js. Those two files are generated from the JSON, never edited by hand.

    python3 scripts/fallbacks.py          # regenerate both JS copies from the JSON
    python3 scripts/fallbacks.py --check  # exit 1 if either copy differs from what the JSON produces
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GAMES_JSON = ROOT / "data" / "games.json"
COVERAGE_JSON = ROOT / "data" / "coverage.json"
GAMES_JS = ROOT / "js" / "games-data.js"
VIDEOGAMES_JSON = ROOT / "data" / "videogames.json"
VIDEOGAMES_JS = ROOT / "js" / "videogames-data.js"


def render_games_js(games, coverage):
    meta = {"stats": {"generated": coverage["stats"]["generated"]}}
    return (
        "/* Fallback copy of data/games.json for file:// viewing. Regenerate when data changes. */\n"
        "window.GAMES_DATA=" + json.dumps(games, ensure_ascii=False, separators=(",", ":")) + ";\n"
        "window.GAMES_META=" + json.dumps(meta) + ";\n"
    )


def render_videogames_js(payload):
    return (
        "/* Fallback copy of data/videogames.json for file:// viewing. Regenerate when data changes. */\n"
        "window.VIDEOGAMES_DATA=" + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n"
    )


def write_games_js(games=None):
    games = games if games is not None else json.loads(GAMES_JSON.read_text())
    GAMES_JS.write_text(render_games_js(games, json.loads(COVERAGE_JSON.read_text())))


def write_videogames_js(payload=None):
    payload = payload if payload is not None else json.loads(VIDEOGAMES_JSON.read_text())
    VIDEOGAMES_JS.write_text(render_videogames_js(payload))


def expected():
    """(path, expected text) for each fallback copy."""
    return [
        (GAMES_JS, render_games_js(json.loads(GAMES_JSON.read_text()), json.loads(COVERAGE_JSON.read_text()))),
        (VIDEOGAMES_JS, render_videogames_js(json.loads(VIDEOGAMES_JSON.read_text()))),
    ]


def check():
    """Return the fallback files that differ from what their JSON produces."""
    stale = []
    for path, text in expected():
        if not path.exists() or path.read_text() != text:
            stale.append(path.relative_to(ROOT).as_posix())
    return stale


def main(argv):
    if "--check" in argv:
        stale = check()
        if stale:
            print("OUT OF SYNC (run: python3 scripts/fallbacks.py): " + ", ".join(stale))
            return 1
        print("fallbacks in sync: js/games-data.js, js/videogames-data.js match their JSON")
        return 0
    write_games_js()
    write_videogames_js()
    print("wrote js/games-data.js and js/videogames-data.js from the JSON")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
