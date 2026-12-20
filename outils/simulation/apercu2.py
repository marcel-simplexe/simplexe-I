"""Aperçu jouable de Simplexe I, réédition 2.0.0 : un seul fichier HTML, sans dépôt ni réseau.

Embarque l'origine, les origines des ères déjà rendues, le corpus musical et 48 épreuves réduites ; simule les fichiers
de donnees/ pour n'importe quelle heure (vent, Kp, modifications) ; joue une vie simulée de l'effondrement, tirée du Kp
réel d'un cycle solaire passé. Un bandeau permet de sauter dans le temps et d'accélérer.
Usage : apercu2.py page.html sortie.html vie.json ORIGINE_ISO [ere-01.jpg ere-02.jpg ...] [--sans-bandeau]
"""
import base64, io, json, sys
from PIL import Image
args = [a for a in sys.argv[1:] if not a.startswith("--")]
PAGE, SORTIE, VIE, ORIG = args[:4]; ORIGINES = args[4:]; BANDEAU = "--sans-bandeau" not in sys.argv
K = str(__import__("pathlib").Path(__file__).resolve().parents[2]) + "/"
b64 = lambda b: base64.b64encode(b).decode()
def jpeg(f): return "data:image/jpeg;base64," + b64(open(f, "rb").read())
origine = jpeg(K + "origine/origine.jpg")
origines = [origine] + [jpeg(f) for f in ORIGINES]
corpus = open(K + "musique/veillee.json", encoding="utf-8").read()
ep = []
for i in range(48):
    k = 1 + i * 1000 // 48
    im = Image.open(K + f"epreuves/{k:04d}.jpg").convert("L").resize((320, 320), Image.LANCZOS)
    o = io.BytesIO(); im.save(o, "JPEG", quality=72); ep.append("data:image/jpeg;base64," + b64(o.getvalue()))
vie = json.load(open(VIE))
SHIM = r"""<script>
/* APERÇU JOUABLE de Simplexe I (réédition) : les fichiers du dépôt sont remplacés par des données embarquées ou simulées.
   Le vent, le Kp et les modifications de Wikipédia sont fabriqués ici pour toute heure : ce n'est ni le vrai ciel, ni la
   vraie encyclopédie. Les effondrements suivent une vie simulée sur le Kp réel d'un cycle passé (départ historique : __DEPH__). */
(() => {
  const CORPUS = __CORPUS__;
  const q = new URLSearchParams(location.hash.slice(1)), i = Date.parse(q.get("instant") || ""), v = Number(q.get("vitesse"));
  const reel = Date.now(), base = Number.isFinite(i) ? i : reel, vit = Number.isFinite(v) && v > 0 ? v : 1, maint = () => base + (Date.now() - reel) * vit;
  window.__APERCU = {origine: "__ORIGINE__", origines: __ORIGINES__, epreuves: __EPREUVES__, origine_ms: Date.parse("__ORIG__"), vie: __VIE__};
  const fnv = s => { let x = 2166136261; for (const c of s) { x ^= c.codePointAt(0); x = Math.imul(x, 16777619); } return x >>> 0; };
  const hasard = g => () => { g |= 0; g = g + 0x6D2B79F5 | 0; let t = Math.imul(g ^ g >>> 15, 1 | g); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const TITRES = ["Nohant-Vic", "George Sand", "La Mare au Diable", "La Petite Fadette", "Brenne", "Indre (département)", "Berry", "Châteauroux",
    "Bourges", "Cathédrale Saint-Étienne de Bourges", "Feu follet", "Loup-garou", "Lavandière de nuit", "Courbe de Peano", "Courbe de Hilbert",
    "Solide de Platon", "Tétraèdre", "Cube", "Octaèdre", "Dodécaèdre", "Icosaèdre", "Mysterium cosmographicum", "Johannes Kepler",
    "Triangle de Sierpiński", "Simplexe", "Vent solaire", "Point de Lagrange", "Indice Kp", "Aurore polaire", "Champ magnétique terrestre",
    "Cornemuse du Centre", "Vielle à roue", "Bourrée", "Légendes rustiques", "Étang", "Sologne", "Creuse (rivière)", "Cher (rivière)",
    "Encyclopédie", "Wikipédia", "Photographie argentique", "Brume", "Nuit", "Lune", "Comète", "Éclipse solaire", "Géométrie fractale",
    "Benoît Mandelbrot", "Giuseppe Peano", "Euclide", "Platon", "Timée (Platon)", "Musique modale", "Mode dorien", "Mode phrygien"]
    .concat(Array.from({length: 360}, (_, i) => `Article ${i + 1}`));
  const vent = t => { const u = t / 60000; return [420 + 120*Math.sin(u/420) + 45*Math.sin(u/53 + 1), 5 + 2.5*Math.sin(u/190) + Math.sin(u/17), 1.2e5,
    6 + 2*Math.sin(u/300), 3*Math.sin(u/31), -1.5 + 4.5*Math.cos(u/47) + 1.5*Math.sin(u/11)]; };
  function heure(cle){
    const t0 = Date.parse(cle + ":00:00Z"), r = hasard(fnv(cle)), titres = [], num = new Map(), compte = new Map(), modifs = [];
    const V = [], Kp = [];
    for (let m = 0; m < 60; m++) { const w = vent(t0 + m*60000); V.push([m*60 + 30, ...w.map(x => Math.round(x*100)/100)]); Kp.push([m*60, Math.round((2.2 + 1.8*(Math.sin((t0 + m*60000)/1.8e7) + 1)/2)*100)/100]); }
    const n = 900 + Math.floor(r()*600);
    for (let i = 0; i < n; i++) {
      const s = Math.floor(i * 3600 / n + r() * 3), u = r(), ti = TITRES[u < .35 ? Math.floor(r()*55) : 55 + Math.floor(r()*360)];
      if (!num.has(ti)) { num.set(ti, titres.length); titres.push(ti); }
      compte.set(ti, (compte.get(ti) || 0) + 1);
      modifs.push([Math.min(3599, s), Math.floor(t0/1000) + i, num.get(ti), [-80, 12, 30, 250, 1800, -400][Math.floor(r()*6)], (r() < .1 ? 1 : 0) | (r() < .03 ? 2 : 0)]);
    }
    let chef = "", c = 0; for (const [t, k] of compte) if (k > c || (k === c && t < chef)) { chef = t; c = k; }
    return {v: 1, heure: cle, vent: V, kp: Kp, modifs, titres, chef: [chef, c]};
  }
  const vraiFetch = window.fetch.bind(window), CORPUS_TEXTE = JSON.stringify(CORPUS);
  const reponse = o => Promise.resolve(new Response(typeof o === "string" ? o : JSON.stringify(o), {status: 200, headers: {"Content-Type": "application/json"}}));
  window.fetch = (u, opt) => {
    const s = String(u);
    if (s.endsWith("musique/veillee.json")) return reponse(CORPUS_TEXTE);
    if (s.endsWith("donnees/index.json")) { const Y = Math.floor(maint() / 3600000) * 3600000, l = []; for (let k = 8*24; k >= -2; k--) l.push(new Date(Y - k*3600000).toISOString().slice(0, 13)); return reponse({v: 1, heures: l}); }
    const m = s.match(/donnees\/(\d{4}-\d\d-\d\d)\/(\d\d)\.json$/);
    if (m) return reponse(heure(m[1] + "T" + m[2]));
    return vraiFetch(u, opt);
  };
  if (!__BANDEAU__ || q.has("rendu")) return;
  // le bandeau : sauter dans le temps, accélérer (l'aperçu se recharge à l'instant choisi)
  addEventListener("DOMContentLoaded", () => {
    const O = window.__APERCU.origine_ms, J = 864e5, V = window.__APERCU.vie.chutes.map(c => O + c.jours * J);
    const t = maint(), apres = V.find(x => x > t - 300000) || V[0], avant = [...V].reverse().find(x => x <= t) || V[0];
    const iso = x => new Date(x).toISOString().slice(0, 19) + "Z", aller = (x, v = 1) => { location.hash = `instant=${iso(x)}${v !== 1 ? "&vitesse=" + v : ""}`; location.reload(); };
    const b = document.createElement("div"); b.id = "bandeau";
    const st = document.createElement("style");
    st.textContent = `#bandeau{position:fixed;left:10px;top:10px;z-index:9;display:flex;flex-wrap:wrap;gap:4px;max-width:min(560px,90vw);font:12px/1.3 system-ui,sans-serif;opacity:.35;transition:opacity .4s}#bandeau:hover{opacity:.95}#bandeau button{background:#f4f2ee;color:#222;border:0;border-radius:3px;padding:4px 7px;cursor:pointer}#bandeau span{color:#ddd;padding:4px 6px;width:100%}`;
    document.head.append(st);
    const info = document.createElement("span"), d = new Date(t), ans = (t - O) / (365.25 * J);
    info.textContent = `aperçu · ${d.toISOString().slice(0, 16).replace("T", " ")} UTC · âge ${ans < 1 ? Math.round(ans * 365.25) + " j" : ans.toFixed(1) + " ans"} · vitesse ×${vit}`;
    b.append(info);
    for (const [l, f] of [["origine", () => aller(O + 3600000)], ["3 mois", () => aller(O + 91*J)], ["1 an", () => aller(O + 365*J)], ["3 ans", () => aller(O + 3*365.25*J)], ["10 ans", () => aller(O + 10*365.25*J)],
      ["avant la chute", () => aller(apres - 20 * 60000)], ["▶ la chute", () => aller(apres - 15000)], ["juste après", () => aller(apres + 232000)], ["ère nouvelle", () => aller(apres + 6 * 3600000)],
      ["×1", () => aller(maint())], ["×60", () => aller(maint(), 60)], ["×3600", () => aller(maint(), 3600)]]) {
      const x = document.createElement("button"); x.textContent = l; x.addEventListener("click", ev => { ev.stopPropagation(); f(); }); b.append(x);
    }
    document.body.append(b);
  });
})();
</script>
"""
SHIM = (SHIM.replace("__CORPUS__", corpus).replace("__ORIGINES__", json.dumps(origines)).replace("__ORIGINE__", origine).replace("__EPREUVES__", json.dumps(ep))
        .replace("__ORIG__", ORIG).replace("__VIE__", json.dumps({"chutes": vie["chutes"]})).replace("__DEPH__", vie["depart_historique"]).replace("__BANDEAU__", "true" if BANDEAU else "false"))
s = open(PAGE, encoding="utf-8").read()
R = [('const ep = image(`epreuves/${String(graine % 1000 + 1).padStart(4, "0")}.jpg`, "voile-epreuve");',
      'const ep = image(window.__APERCU ? window.__APERCU.epreuves[graine % window.__APERCU.epreuves.length] : `epreuves/${String(graine % 1000 + 1).padStart(4, "0")}.jpg`, "voile-epreuve");'),
     ('<a id="lien" href="pieces/simplexe-i-pieces-ecrites.zip" download="simplexe-i-pieces-ecrites.zip">doc</a>', '<a id="lien" href="#" title="aperçu : la documentation est dans le dépôt">doc</a>')]
for a, b in R:
    assert s.count(a) == 1, a[:50]
    s = s.replace(a, b)
i = s.index("<script>\n{")
s = s[:i] + SHIM + s[i:]
open(SORTIE, "w", encoding="utf-8").write(s)
print(SORTIE, len(s) // 1024, "Ko")
