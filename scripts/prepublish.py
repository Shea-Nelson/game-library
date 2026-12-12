#!/usr/bin/env python3
"""Pre-publish checks for the game shelf. Run this before you merge or publish.

    python3 scripts/prepublish.py                 # fallback check, then link check (report only)
    python3 scripts/prepublish.py --skip-links    # fallback check only (what CI gates on)
    python3 scripts/prepublish.py --strict-links  # also fail when a rulebook, guide or video link is dead (404/410)

1. Fallback copies. js/games-data.js and js/videogames-data.js must match what
   data/games.json and data/videogames.json produce. A mismatch fails the check.
   Fix it with: python3 scripts/fallbacks.py
2. Links. Runs scripts/check_url.py on every board-game rulebook, guide, errata,
   house-rule, publisher and how-to-play video link, then prints a summary.
   Report only unless --strict-links is given, because third-party sites time out
   or refuse scripted requests (BoardGameGeek answers 403, YouTube answers 429).
   Only a clear 404 or 410 counts as dead.
"""
import collections
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlparse

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))
import fallbacks  # noqa: E402


def collect_links(games):
    """Rulebook, guide, errata, house-rule, publisher and video URLs, in file order, without repeats."""
    urls = collections.OrderedDict()

    def add(url):
        if isinstance(url, str) and url.startswith("http"):
            urls[url] = True

    def walk(game):
        links = game.get("links") or {}
        add((links.get("manual") or {}).get("url"))
        for key in ("errata", "guides"):
            for entry in links.get(key) or []:
                add(entry.get("url"))
        for key in ("houseRules", "rulesMistakes"):
            for entry in game.get(key) or []:
                add(entry.get("url"))
        add((game.get("publisherSite") or {}).get("url"))
        add((game.get("video") or {}).get("url"))
        for expansion in game.get("expansions") or []:
            walk(expansion)

    for game in games:
        walk(game)
    return list(urls)


def classify(result):
    code = result["code"]
    if code[:1] in ("2", "3"):
        return "ok"
    if code in ("404", "410"):
        return "dead"
    if code in ("401", "403", "429", "999"):
        return "blocked"
    return "unreachable"  # 000 (timeout or DNS), 5xx


def check_fallbacks():
    stale = fallbacks.check()
    if stale:
        print("FAIL fallback copies out of sync: " + ", ".join(stale))
        print("     fix: python3 scripts/fallbacks.py")
        return False
    print("ok   fallback copies match data/games.json and data/videogames.json")
    return True


def check_links(strict):
    games = json.loads((ROOT / "data" / "games.json").read_text())
    urls = collect_links(games)
    with tempfile.TemporaryDirectory() as tmp:
        url_file = Path(tmp) / "urls.txt"
        out_file = Path(tmp) / "result.json"
        url_file.write_text("\n".join(urls) + "\n")
        run = subprocess.run(
            [sys.executable, str(SCRIPTS / "check_url.py"), str(url_file), str(out_file)],
            capture_output=True, text=True,
        )
        if run.returncode != 0 or not out_file.exists():
            print("FAIL link checker did not run: " + (run.stderr.strip() or "no result file"))
            return False
        results = json.loads(out_file.read_text())

    buckets = collections.defaultdict(list)
    for url, result in results.items():
        buckets[classify(result)].append((url, result["code"]))
    print("links checked: %d (ok %d, dead %d, unreachable %d, blocked/unknown %d)" % (
        len(results), len(buckets["ok"]), len(buckets["dead"]), len(buckets["unreachable"]), len(buckets["blocked"])))
    for label, note in (("dead", "404/410, fix or remove"), ("unreachable", "timeout, DNS or 5xx, recheck")):
        for url, code in buckets[label]:
            print("  %-11s %s  %s" % (label.upper(), code, url))
    blocked = collections.Counter(urlparse(url).netloc for url, _ in buckets["blocked"])
    if blocked:
        print("  blocked/unknown (site refuses scripted requests, cannot tell): " + ", ".join(
            "%s x%d" % (host, n) for host, n in blocked.most_common()))
    if strict and buckets["dead"]:
        print("FAIL %d dead link(s) (--strict-links)" % len(buckets["dead"]))
        return False
    print("ok   link check finished" + ("" if not buckets["dead"] else " (dead links reported above, not failing without --strict-links)"))
    return True


def main(argv):
    ok = check_fallbacks()
    if "--skip-links" not in argv:
        ok = check_links("--strict-links" in argv) and ok
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
