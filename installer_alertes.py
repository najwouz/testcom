# -*- coding: utf-8 -*-
"""
installer_alertes.py : système d'alertes COMPASS.

  • Bannière de l'Overview : les 7 messages qui défilent sont remplacés par les VRAIES alertes du périmètre filtré
    (s'il n'y a aucune alerte, les messages habituels reviennent).
  • À l'ouverture de chaque écran qui a des alertes de retard, une fenêtre s'ouvre et les liste
    (case « Ne plus afficher pour cet écran aujourd'hui »).
  • Une cloche en bas à droite indique le nombre d'alertes critiques ; un clic ouvre toutes les alertes.

Règles (réglables en haut de static/js/37_alertes.js) :
  🔴 retard persistant      : TRO < 90 % sur les 3 dernières semaines (objectifs commerciaux, forfaits, bancassurance)
  🔴 créances en souffrance : encours fin de période au-dessus du budget proraté
  🟠 retard de la semaine   : TRO < 90 % cette semaine ; DNR, DR ou créances saines < 95 % du budget proraté
  🟢 bonne nouvelle         : TRO >= 110 %
  + les entités du niveau du dessous sous 70 % (ex. en vue Banque : les délégations ; en vue DRPP : les UC)

Aucun calcul de COMPASS n'est modifié : les alertes lisent les mêmes données que les écrans.

À placer à la racine du projet (à côté de app.py), puis :
    py installer_alertes.py            -> installe
    py installer_alertes.py --annuler  -> retire les alertes et remet les messages qui défilent

  crée     static/js/37_alertes.js , static/css/alertes.css
  modifie  templates/index.html (1 feuille de style + 1 script ; le script des anciens messages défilants est retiré
           tant que les alertes sont installées) — copie de sauvegarde dans _sauvegarde_alertes/
"""
import base64
import hashlib
import json
import os
import re
import shutil
import sys
import zlib

RACINE = os.path.dirname(os.path.abspath(__file__))
SAUVEGARDE = os.path.join(RACINE, "_sauvegarde_alertes")
MANIFESTE = os.path.join(SAUVEGARDE, "manifeste.json")
EMPREINTE = "d9891bf078f6acb066fa4b0bce00285efab1f24b42c4332be74e98e3882486bc"
_JS = """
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
//8FSdqruA==
"""
_CSS = """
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
oL2e
"""
LIEN = '<link rel="stylesheet" href="/static/css/alertes.css">'
SCRIPT = '<script src="/static/js/37_alertes.js"></script>'
RE_LIEN = r'[ \t]*<link[^>]*/alertes\.css[^>]*>[ \t]*\r?\n?'
RE_SCRIPT = r'[ \t]*<script[^>]*37_alertes\.js[^>]*></script>[ \t]*\r?\n?'
RE_HERO = r'[ \t]*<script[^>]*31_hero_messages\.js[^>]*></script>[ \t]*\r?\n?'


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
    man = {}
    if os.path.isfile(MANIFESTE):
        with open(MANIFESTE, encoding="utf-8") as f:
            man = json.load(f)
    if ix:
        t, e = lire(ix)
        nl = "\r\n" if "\r\n" in t else "\n"
        n = re.sub(RE_SCRIPT, "", re.sub(RE_LIEN, "", t))
        hero = man.get("hero")
        if hero and not re.search(RE_HERO, n):
            i = n.rfind("</body>")
            n = n[:i] + hero.strip() + nl + n[i:]
            print("   - messages défilants de la bannière remis")
        if n != t:
            ecrire(ix, n, e)
            print("   - %s : alertes retirées" % rel(ix))
    for r in ("static/js/37_alertes.js", "static/css/alertes.css"):
        p = os.path.join(RACINE, r)
        if os.path.isfile(p):
            os.remove(p)
            print("   - supprimé :", r)
    shutil.rmtree(SAUVEGARDE, ignore_errors=True)
    print("\nAnnulation terminée. Ctrl+F5 dans le navigateur.")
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
    n = re.sub(RE_SCRIPT, "", re.sub(RE_LIEN, "", t))
    if "</head>" not in n or "</body>" not in n:
        print("❌ index.html : balises </head> ou </body> introuvables. Rien n'a été modifié.")
        return 1
    man = {}
    if os.path.isfile(MANIFESTE):
        with open(MANIFESTE, encoding="utf-8") as f:
            man = json.load(f)
    m = re.search(RE_HERO, n)
    if m:
        man["hero"] = m.group(0)
        n = n[:m.start()] + n[m.end():]
    i = n.rfind("</head>")
    n = n[:i] + "    " + LIEN + nl + n[i:]
    i = n.rfind("</body>")
    n = n[:i] + SCRIPT + nl + n[i:]
    os.makedirs(SAUVEGARDE, exist_ok=True)
    if not os.path.isfile(os.path.join(SAUVEGARDE, "index.html")):
        shutil.copy2(ix, os.path.join(SAUVEGARDE, "index.html"))
    with open(MANIFESTE, "w", encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False)
    for r, contenu in (("static/js/37_alertes.js", js), ("static/css/alertes.css", css)):
        p = os.path.join(RACINE, r)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(contenu)
        print("   - créé :", r)
    ecrire(ix, n, e)
    print("   - %s : alertes ajoutées%s" % (rel(ix), " (messages défilants remplacés par les alertes)" if man.get("hero") else ""))
    print("\nInstallation terminée. Sauvegarde : %s/   (py installer_alertes.py --annuler pour retirer)" % rel(SAUVEGARDE))
    print("Pas besoin de relancer Flask : Ctrl+F5 dans le navigateur suffit. Version légère : py generer_compass_leger.py")
    return 0


if __name__ == "__main__":
    sys.exit(annuler() if "--annuler" in sys.argv else installer())
