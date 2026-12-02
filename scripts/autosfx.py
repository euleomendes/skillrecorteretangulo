"""Monta o sfx.json a partir do scenes.json: troca de cena, pílulas, imagens, logos,
cartões (kinetic, stamp, hud, phone, window, bars, follow), confete e Type Wall.

uso: .venv/bin/python scripts/autosfx.py VIDEO PASTA_DO_VIDEO [tech|pop|classico]
(o tom dos sons segue o formato; sem formato, usa o "format" do scenes.json)"""
import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
K = ROOT / "sfx" / "real"
video, folder = sys.argv[1], Path(sys.argv[2])
r = json.loads((folder / "scenes.json").read_text())
S = r["scenes"] if isinstance(r, dict) else r
flavor = sys.argv[3] if len(sys.argv) > 3 else (r.get("format", "classico") if isinstance(r, dict) else "classico")
out = subprocess.run([sys.executable, str(ROOT / "scripts" / "motion_edit.py"), video, "--print-segments"],
                     capture_output=True, text=True).stdout
segst = [s["edited_start"] for s in json.loads(out[out.index("["):])]
st = [x.get("start", segst[x["segs"][0]]) for x in S]
c = []
def a(t, f, role, **k): c.append(dict(time=round(t, 2), file=str(K / f), role=role, **k))
TR = {"pop": {"whip": ("swish/swing.mp3", "swish"), "swipe": ("whoosh/air.mp3", "whoosh"), "zoom": ("whoosh/wide.mp3", "whoosh")},
      "tech": {"glitch": ("hit/impact.mp3", "hit"), "whip": ("whoosh/deep.mp3", "whoosh"), "zoom": ("whoosh/low.mp3", "whoosh")}}
trans = TR.get(flavor, {})
pops = ["pop/bubble.mp3", "pop/mouth.mp3"]
for i, x in enumerate(S):
    s = st[i]; T = lambda d: s + 0.1 + d
    if i:
        f, ro = trans.get(x.get("transition"), ("whoosh/air.mp3", "whoosh"))
        a(s, f, ro, **({"gain_db": -3} if ro == "hit" else {}))
    if x.get("bigword"): a(T(x["bigword"].get("delay", 0)), "hit/thump.mp3", "hit", gain_db=-2)
    if x.get("wall"):
        sw = trans.get("whip", ("whoosh/air.mp3", "whoosh"))
        for w in x["wall"].get("words", [])[1:]:
            a(T(x["wall"].get("delay", 0) + w["at"]), sw[0], sw[1], gain_db=-9, duration=0.4)
    for k, p in enumerate(x.get("pills", [])):
        if p.get("anim") == "stamp": a(T(p["delay"]), "stamp/stamp.mp3", "stamp")
        else: a(T(p.get("delay", 0)), pops[k % 2] if flavor == "pop" else "click/button.mp3", "pop" if flavor == "pop" else "click")
    for im in x.get("images", []):
        pol = im.get("frame") == "polaroid"
        a(T(im.get("delay", 0)), "paper/slide.mp3" if pol else "shutter/camera.mp3", "paper" if pol else "shutter", gain_db=-2)
    for lg in x.get("logos", []): a(T(lg.get("delay", 0)), "pop/bubble.mp3", "pop", gain_db=-4)
    cd = x.get("card") or {}; ty = cd.get("type")
    if ty == "kinetic":
        for ln in cd["lines"]: a(T(ln["delay"]), "hit/thump.mp3", "hit", gain_db=-4)
    if ty == "stamp": a(T(cd["stampAt"]), "stamp/stamp.mp3", "stamp")
    if ty == "hud":
        a(T(cd.get("delay", 0)), "typing/keyboard.mp3", "typing", duration=0.6, gain_db=-4); a(T(cd["valueAt"]), "chime/ding.mp3", "chime")
    if ty == "phone":
        a(T(cd["countAt"]), "riser/smooth.mp3", "riser", gain_db=-4)
        for n in cd.get("notifs", []): a(T(n["at"]), "notify/ding.mp3", "notify")
    if ty == "window": a(T(cd.get("delay", 0)), "click/mouse.mp3", "click")
    if ty in ("bars", "list"):
        for rw in cd["rows"]: a(T(rw.get("delay", 0)), "click/mouse.mp3" if ty == "bars" else "chime/ding.mp3", "click", gain_db=-3)
    if ty == "follow": a(T(cd["clickAt"]), "click/button.mp3", "click"); a(T(cd["clickAt"]) + 0.05, "chime/bell.mp3", "chime")
    for b in x.get("bursts", []):
        a(s + 0.1 + b["at"], "coins/drop.mp3" if i == 0 else "chime/ding.mp3", "coins" if i == 0 else "chime", gain_db=-4)
c.sort(key=lambda z: z["time"])
res = []
for z in c:   # não empilha dois sons em menos de 0,15 s (transições passam)
    if res and z["time"] - res[-1]["time"] < 0.15 and z["role"] not in ("whoosh", "swish", "hit"): continue
    res.append(z)
(folder / "sfx.json").write_text(json.dumps(res, indent=1))
print(folder, len(res), "sons")
