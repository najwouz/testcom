# -*- coding: utf-8 -*-
"""
installer_cartes_depots.py : les cartes DNR, DR, Créances saines et Créances en souffrance de l'écran
Dépôts & Engagements passent au format des cartes des autres écrans (Focus EER…) et sont affichées en premier,
sous un bandeau « SYNTHESE DEPOTS & ENGAGEMENTS ».

Chaque carte : pastille icône, libellé, encours fin de période en grand, encours moyen cumulé, TRO (couleur habituelle)
et écart au budget (vert favorable / rouge défavorable ; pour les créances en souffrance un dépassement est défavorable),
avec l'anneau du TRO à droite. Les anciennes cartes sont cachées (elles restent remplies par le calcul habituel) :
les tableaux prennent toute la largeur. Aucun calcul ni aucune donnée ne change.

À placer à la racine du projet (à côté de app.py), puis :
    py installer_cartes_depots.py            -> installe
    py installer_cartes_depots.py --annuler  -> retire uniquement ce qui a été ajouté

  1. crée     static/js/34_cartes_depots.js
              static/css/cartes_depots.css
  2. modifie  templates/index.html  (1 feuille de style + 1 script ; copie de sauvegarde dans _sauvegarde_cartes_depots/)
"""
import base64
import hashlib
import os
import re
import shutil
import sys
import zlib

RACINE = os.path.dirname(os.path.abspath(__file__))
SAUVEGARDE = os.path.join(RACINE, "_sauvegarde_cartes_depots")
EMPREINTE = "8b3c206584ff7056eb2673e2f0bbbbc2e4ba408d77e3db18cde920aa24553f9f"
_JS = """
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
70uQywhBWiFgpdj6f43JcOuyy3//B4h5Nk4=
"""
_CSS = """
eNqtVMFu00AQvfcrRq1ASemmiZu0wRYSUTEfwBUhtLHH9lJ719odk4Sq/wN3/qA/xqxTN06JSg9c
bO3sm/dm3ox9fgqJtITua4q1ITdKnIPwIQYpgttoKu5/OoQP97/q+9/k4DXEOpc5Vqj5NHC0KZGh
rsv6aJLGQRx/GsLp+dEoSUVuVcmYW0iVq0u5CYEjadQ+BWHFMUKRmLKptAvBYo2SBtMzqJSu5How
PoNJZodDzpB1CJPLeh1BJW2utFgaIlOFEEx98O7ofYWpkjDgPLFSKRWMD+bjej1k/b1inlcPDqjf
Hea/nLb0L+Rnri1TDzy6qZVAtJwlS5VroTiPsQlbjB7eggnX5ImzEtfME/kCuxrGHajRagsymsQK
VV5QCLMx35taJorY/NFVBJ5LkJXaZcayfdpojKBEYj3hPFLnPVZf1COrUz+Q9SfecG7L2BBOrq7n
i/n141TI8JzaMa0KrqdlRK+ysrLeJ30DfYF+frCd6O56yYBOcLII4oAb2evzyvfZRr5LqyS/dVOh
VUkIJJdNKa0PuI7VYf0oyc1uC97ZNOtwUmuUzYPzwhVW6ZueOdbolC8fJjFrF7HonG9PS2NT9tXK
VDXOj+NVtPsWPGl0eO7fGkcq2/Dy8FnT04XwwkJp2on7TdyJb0+HxJcyucmtaXTKVmZZ9n/L4Wnr
J8vSVvL3rO6OCqrKz6kkKajgX8q7Y2eqpcXjL3tr0U397WIxX8xemtffl/gyvo4X/87sebpn0iQO
eOOez78FIZiiVo6455OLi+nFtJX8A8kgzdM=
"""
LIEN = '<link rel="stylesheet" href="/static/css/cartes_depots.css">'
SCRIPT = '<script src="/static/js/34_cartes_depots.js"></script>'
RE_LIEN = r'[ \t]*<link[^>]*cartes_depots\.css[^>]*>[ \t]*\r?\n?'
RE_SCRIPT = r'[ \t]*<script[^>]*34_cartes_depots\.js[^>]*></script>[ \t]*\r?\n?'


def charger(b):
    return zlib.decompress(base64.b64decode("".join(b.split()))).decode("utf-8")


def rel(p):
    return os.path.relpath(p, RACINE).replace("\\", "/")


def index_html():
    for c in (os.path.join(RACINE, "templates", "index.html"), os.path.join(RACINE, "index.html")):
        if os.path.isfile(c):
            return c
    return None


def lire(p):
    with open(p, "rb") as f:
        b = f.read()
    for e in ("utf-8-sig", "utf-8", "cp1252"):
        try:
            return b.decode(e), ("utf-8" if e == "utf-8-sig" else e)
        except UnicodeDecodeError:
            pass
    return b.decode("latin-1"), "latin-1"


def ecrire(p, t, e="utf-8"):
    with open(p, "w", encoding=e, newline="") as f:
        f.write(t)


def annuler():
    ix = index_html()
    if ix:
        t, e = lire(ix)
        n = re.sub(RE_SCRIPT, "", re.sub(RE_LIEN, "", t))
        if n != t:
            ecrire(ix, n, e)
            print("   - %s : feuille de style et script retirés" % rel(ix))
    for r in ("static/js/34_cartes_depots.js", "static/css/cartes_depots.css"):
        p = os.path.join(RACINE, r)
        if os.path.isfile(p):
            os.remove(p)
            print("   - supprimé :", r)
    shutil.rmtree(SAUVEGARDE, ignore_errors=True)
    print("\nAnnulation terminée : les anciennes cartes reviennent. Relance Flask puis Ctrl+F5.")
    return 0


def installer():
    js, css = charger(_JS), charger(_CSS)
    if hashlib.sha256((js + css).encode("utf-8")).hexdigest() != EMPREINTE:
        print("❌ Ce script a été modifié ou abîmé (ouverture dans un éditeur ?). Redemandez le fichier d'origine.")
        return 1
    ix = index_html()
    if not ix or not os.path.isdir(os.path.join(RACINE, "static")):
        print("❌ templates/index.html ou static/ introuvable : place ce script à la racine du projet (à côté de app.py).")
        return 1
    t, e = lire(ix)
    nl = "\r\n" if "\r\n" in t else "\n"
    n = re.sub(RE_SCRIPT, "", re.sub(RE_LIEN, "", t))           # réinstallation : on repart propre
    if "</head>" not in n or "</body>" not in n:
        print("❌ index.html : balises </head> ou </body> introuvables. Rien n'a été modifié.")
        return 1
    i = n.rfind("</head>")
    n = n[:i] + "    " + LIEN + nl + n[i:]
    i = n.rfind("</body>")
    n = n[:i] + SCRIPT + nl + n[i:]
    os.makedirs(SAUVEGARDE, exist_ok=True)
    shutil.copy2(ix, os.path.join(SAUVEGARDE, "index.html"))
    for r, contenu in (("static/js/34_cartes_depots.js", js), ("static/css/cartes_depots.css", css)):
        p = os.path.join(RACINE, r)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(contenu)
        print("   - créé :", r)
    ecrire(ix, n, e)
    print("   - %s : feuille de style et script ajoutés" % rel(ix))
    print("\nInstallation terminée. Sauvegarde : %s/   (py installer_cartes_depots.py --annuler pour retirer)" % rel(SAUVEGARDE))
    print("Relance Flask puis Ctrl+F5. Version légère : py generer_compass_leger.py")
    return 0


if __name__ == "__main__":
    sys.exit(annuler() if "--annuler" in sys.argv else installer())
