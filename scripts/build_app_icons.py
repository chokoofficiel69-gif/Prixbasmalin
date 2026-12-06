"""Génère les icônes de l'appli (assets/app/*.png) à partir du logo SVG.

Lancé par le workflow « Construire les icônes de l'appli » (rsvg-convert + Pillow).
"""
import pathlib
import subprocess
import tempfile

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
SVG = ROOT / "assets" / "logo-sac-prix-malin.svg"
OUT = ROOT / "assets" / "app"
FOND = (8, 11, 16, 255)  # même couleur que theme_color


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        png = pathlib.Path(tmp) / "sac.png"
        subprocess.run(["rsvg-convert", "-w", "1024", "-h", "896", str(SVG), "-o", str(png)], check=True)
        sac = Image.open(png).convert("RGBA")
    for taille, echelle, nom in [
        (192, 0.72, "icon-192.png"),
        (512, 0.72, "icon-512.png"),
        (192, 0.56, "icon-maskable-192.png"),
        (512, 0.56, "icon-maskable-512.png"),
    ]:
        im = Image.new("RGBA", (taille, taille), FOND)
        w = int(taille * echelle)
        h = int(w * sac.height / sac.width)
        im.alpha_composite(sac.resize((w, h), Image.LANCZOS), ((taille - w) // 2, (taille - h) // 2 + int(taille * 0.02)))
        im.convert("RGB").save(OUT / nom, optimize=True)
        print("écrit", OUT / nom)


if __name__ == "__main__":
    main()
