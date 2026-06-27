"""Single-image smoke test for the OpenAI image API (gpt-image-2, transparent PNG)."""
import base64, json, os, sys, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def load_key():
    env = os.path.join(ROOT, "planning", ".env")
    for line in open(env, encoding="utf-8"):
        line = line.strip()
        if line.startswith("OPENAI_API_KEY="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit("no key")

KEY = load_key()

STYLE = (
    "Children's-book / mobile-game mascot illustration in a friendly cartoon style. "
    "Bold clean 3px dark outlines, flat color fills with soft inner gradients, expressive and bouncy. "
    "Cosmic palette: alien-mint #38E1B0, cosmic-magenta #FF6B9D, star-gold #FFC857, nebula-blue #5B8DEF, deep-space navy #14132B. "
    "Single character, centered, full body or bust, facing viewer, clean silhouette. "
    "Fully TRANSPARENT background (no scene, no ground shadow, no text, no logos, no frame). "
    "High polish, Duolingo-grade, vector-clean look."
)

prompt = (
    STYLE + " CHARACTER: Nova, a friendly good-alien professor mascot. "
    "Teal/mint smooth skin, big warm dark friendly eyes, two slender antennae each tipped with a glowing star-gold star, "
    "small round scholarly floating spectacles, a tiny encouraging smile, gentle confident posture. "
    "Mood: idle, calm and welcoming."
)

body = json.dumps({
    "model": "gpt-image-2",
    "prompt": prompt,
    "size": "1024x1024",
    "quality": "high",
    "background": "transparent",
    "output_format": "png",
    "n": 1,
}).encode()

req = urllib.request.Request(
    "https://api.openai.com/v1/images/generations",
    data=body,
    headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"},
)
try:
    with urllib.request.urlopen(req, timeout=300) as r:
        data = json.load(r)
except urllib.error.HTTPError as e:
    print("HTTP", e.code, e.read().decode()[:2000])
    sys.exit(1)

print("keys:", list(data.keys()))
print("usage:", data.get("usage"))
item = data["data"][0]
print("item keys:", list(item.keys()))
b64 = item["b64_json"]
out = os.path.join(ROOT, "assets", "characters", "nova", "nova-idle.png")
with open(out, "wb") as f:
    f.write(base64.b64decode(b64))
print("saved", out, os.path.getsize(out), "bytes")
