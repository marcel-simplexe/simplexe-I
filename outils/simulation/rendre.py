"""Rend des instants de l'aperçu : rendre.py page.html sortie_prefixe largeur hauteur attente_s instant[,rendu] ..."""
import sys, asyncio
from playwright.async_api import async_playwright
page_f, pref, W, H, att = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5])
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--autoplay-policy=no-user-gesture-required"])
        for k, inst in enumerate(sys.argv[6:]):
            nom, h = inst.split("=", 1)
            pg = await b.new_page(viewport={"width": W, "height": H})
            err = []
            pg.on("pageerror", lambda e: err.append(str(e))); pg.on("console", lambda m: err.append(m.text) if m.type == "error" else None)
            await pg.goto(f"file://{page_f}#{h}")
            await pg.wait_for_timeout(att * 1000)
            await pg.screenshot(path=f"{pref}{nom}.png")
            print(nom, "erreurs :", err[:3] if err else "aucune", flush=True)
            await pg.close()
        await b.close()
asyncio.run(main())
