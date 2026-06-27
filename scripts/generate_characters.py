"""Generate Chessiant character assets via the OpenAI image API.

- Reads assets/characters/roster.json
- Generates Nova (8 moods) + the full evil-alien roster as transparent PNGs
- Idempotent: skips files that already exist (safe to re-run / resume)
- Parallel with retry + backoff; writes a manifest.json

Usage:
  python scripts/generate_characters.py [--workers N] [--only nova|villains] [--ids id1,id2]
"""
import argparse, base64, concurrent.futures as cf, json, os, sys, time, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets", "characters")
ROSTER = os.path.join(ASSETS, "roster.json")

MODEL = "gpt-image-1.5"
SIZE = "1024x1024"
QUALITY = "high"

STYLE = (
    "Mobile-game character mascot illustration, friendly modern cartoon style with Duolingo-grade polish. "
    "Bold clean dark outlines (~3px), flat color fills with soft inner gradients, expressive, bouncy, high-contrast, crisp. "
    "Cosmic alien palette: alien-mint #38E1B0, cosmic-magenta #FF6B9D, star-gold #FFC857, nebula-blue #5B8DEF, "
    "deep-space navy #14132B. "
    "ONE single character, centered, full body, facing the viewer, clean readable silhouette, consistent art style. "
    "Fully TRANSPARENT background — no scene, no background, no ground, no cast shadow, no text, no words, no letters, "
    "no logo, no border, no frame, no UI."
)


def load_key():
    for line in open(os.path.join(ROOT, "planning", ".env"), encoding="utf-8"):
        line = line.strip()
        if line.startswith("OPENAI_API_KEY="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit("OPENAI_API_KEY not found in planning/.env")


KEY = load_key()


def generate(prompt, out_path, label):
    if os.path.exists(out_path) and os.path.getsize(out_path) > 1000:
        return (label, "skip", out_path)
    body = json.dumps({
        "model": MODEL, "prompt": prompt, "size": SIZE, "quality": QUALITY,
        "background": "transparent", "output_format": "png", "n": 1,
    }).encode()
    last_err = None
    for attempt in range(5):
        try:
            req = urllib.request.Request(
                "https://api.openai.com/v1/images/generations", data=body,
                headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=420) as r:
                data = json.load(r)
            b64 = data["data"][0]["b64_json"]
            with open(out_path, "wb") as f:
                f.write(base64.b64decode(b64))
            return (label, "ok", out_path)
        except urllib.error.HTTPError as e:
            msg = e.read().decode()[:300]
            last_err = f"HTTP {e.code}: {msg}"
            if e.code in (429, 500, 502, 503, 529):
                time.sleep(min(60, 5 * (2 ** attempt)))
                continue
            return (label, "error", last_err)
        except Exception as e:  # noqa
            last_err = repr(e)
            time.sleep(min(60, 5 * (2 ** attempt)))
    return (label, "error", last_err)


def build_jobs(roster, only, ids):
    jobs = []
    nova = roster["nova"]
    if only in (None, "nova"):
        for m in nova["moods"]:
            if ids and f"nova-{m['mood']}" not in ids:
                continue
            prompt = f"{STYLE} CHARACTER: {nova['base']} Mood: {m['mood']} — {m['expr']}."
            out = os.path.join(ASSETS, "nova", f"nova-{m['mood']}.png")
            jobs.append((prompt, out, f"nova-{m['mood']}"))
    if only in (None, "villains"):
        flavor = roster["tier_flavor"]
        for v in roster["villains"]:
            if ids and v["id"] not in ids:
                continue
            prompt = (
                f"{STYLE} {flavor[str(v['tier'])]} "
                f"CHARACTER: {v['name']} — {v['visual']} "
                f"Personality vibe: {v['vibe']}."
            )
            out = os.path.join(ASSETS, "villains", f"{v['id']}.png")
            jobs.append((prompt, out, v["id"]))
    return jobs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--only", choices=["nova", "villains"], default=None)
    ap.add_argument("--ids", default="")
    args = ap.parse_args()
    ids = set(x.strip() for x in args.ids.split(",") if x.strip())

    roster = json.load(open(ROSTER, encoding="utf-8"))
    jobs = build_jobs(roster, args.only, ids)
    print(f"{len(jobs)} jobs | model={MODEL} quality={QUALITY} workers={args.workers}", flush=True)

    results = []
    done = 0
    with cf.ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(generate, p, o, l): l for (p, o, l) in jobs}
        for fut in cf.as_completed(futs):
            label, status, info = fut.result()
            done += 1
            mark = {"ok": "OK ", "skip": "-- ", "error": "ERR"}[status]
            print(f"[{done}/{len(jobs)}] {mark} {label}" + (f"  :: {info}" if status == "error" else ""), flush=True)
            results.append({"label": label, "status": status, "info": info})

    ok = sum(1 for r in results if r["status"] == "ok")
    skip = sum(1 for r in results if r["status"] == "skip")
    err = [r for r in results if r["status"] == "error"]
    manifest = {"model": MODEL, "quality": QUALITY, "size": SIZE,
                "generated": ok, "skipped": skip, "errors": err, "results": results}
    json.dump(manifest, open(os.path.join(ASSETS, "manifest.json"), "w"), indent=2)
    print(f"\nDONE: {ok} generated, {skip} skipped, {len(err)} errors", flush=True)
    if err:
        for e in err:
            print("  ERROR", e["label"], "::", e["info"], flush=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
