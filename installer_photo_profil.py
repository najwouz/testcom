# -*- coding: utf-8 -*-
"""
installer_photo_profil.py : photo de profil dans COMPASS.

  • Menu du compte (cercle en haut à gauche) : « Ajouter ma photo » / « Changer ma photo » / « Retirer ma photo ».
  • La photo remplace l'initiale dans le cercle ; chaque utilisateur met et ne voit que SA photo.
  • Photos rangées dans photos_profil/ (racine du projet), hors du dossier static : visibles seulement après connexion.
    Recadrées en carré 256 x 256 et réenregistrées en JPEG (JPG, PNG ou WEBP acceptés, 5 Mo maximum).
  • Version légère : rien ne change (initiale habituelle).

À placer à la racine du projet (à côté de app.py), puis :
    py installer_photo_profil.py            -> installe
    py installer_photo_profil.py --annuler  -> retire les ajouts

  1. crée     routes/photo_profil.py          (routes /api/profil/photo : lire, envoyer, retirer)
              static/js/39_photo_profil.js    (cercle du compte + menu)
              static/css/photo_profil.css
  2. modifie  templates/index.html            (feuille de style + script)
              app.py                          (blueprint photo_profil enregistré)
  3. sauvegarde les fichiers modifiés dans _sauvegarde_photo_profil/ ; rien n'est écrit si une vérification échoue.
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
SAUVEGARDE = os.path.join(RACINE, "_sauvegarde_photo_profil")
MANIFESTE = os.path.join(SAUVEGARDE, "manifeste.json")
EMPREINTE = "192da3571fee83549902fb0463b90f58c921e2378f38483d5e655c1ad0c023a5"

_PAYLOAD = {
    "route": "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",
    "js": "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",
    "css": "eNp9kk1ynDAQhfc+RaemUvG4hjHgOD+wyiL7XEGgBjoWapUkZohTuXtaCnYyrophgdTotb73pNsb+DZxZNAIzvNABhrwODujegTzjixFUgZBKxtAvj36Pk0X6Hl2EeHm9mrXRVts6p/gOIiGbepjVKQTtsAn9IPhcwMTaY22hV//qo7OFapwGUQaKK3Jjg2ULXSqfxg9L1Y3sBuGAd7Q7NhHZeMrPXZLQF9s7NLxRIE6MhR//AcAdlm4zQqaxwsjqgtslihGyAaMmexMOk4NVGX5toUJaZzi04y779jHYiCp9Mm6+GCvBckrTUto4D4t0xQkZkHqDPcPmUg8zBiCGvFi/4FW1K3EP8RN23GMPDdQf3JrC9HL6QzspZCHEjteF7LwAHXp1r0gOdVn+0LumGwUGDyhjQJj2YqzR8lL49rAZ3naK7iMvvpSf60/tmLHsP9zFC0MbGMR6BHF+F3iyIXzlsWHMu31dJaVcECVaV9kkf7k/XgtwqR0uiUlVLWsv0uiIkv92Knr8pDe4/v7/eZ5y2dzB8c6AKqAh7+JPNde5HvMd8KknJ+zqV5NstynFr8BLCkPnQ==",
}


def _charger(nom):
    return zlib.decompress(base64.b64decode(_PAYLOAD[nom])).decode("utf-8")


ROUTE = _charger("route")
JS = _charger("js")
CSS = _charger("css")


def lire(chemin):
    with open(chemin, encoding="utf-8", newline="") as f:
        return f.read()


def ecrire(chemin, texte):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, "w", encoding="utf-8", newline="") as f:
        f.write(texte)


def rel(chemin):
    return os.path.relpath(chemin, RACINE).replace("\\", "/")


def fin_de_ligne(texte):
    return "\r\n" if "\r\n" in texte else "\n"


def trouver(*candidats):
    for c in candidats:
        p = os.path.join(RACINE, *c.split("/"))
        if os.path.isfile(p):
            return p
    return None


RETRAITS = {'index.html': ['^[ \\t]*<link rel="stylesheet" href="/static/css/photo_profil\\.css[^"]*">[ \\t]*\\r?\\n',
                           '<script src="/static/js/39_photo_profil\\.js[^"]*"></script>[ \\t]*\\r?\\n'],
            'app.py': ['\\r?\\n[ \\t]*from routes\\.photo_profil import bp as bp_photo_profil[ \\t]*(?=\\r?\\n|\\Z)',
                       '\\r?\\n[ \\t]*app\\.register_blueprint\\(bp_photo_profil\\)[ \\t]*(?=\\r?\\n|\\Z)']}


def _retirer_ajouts(r, texte):
    for motif in RETRAITS.get(os.path.basename(r), []):
        texte = re.sub(motif, "", texte, flags=re.M)
    return texte


def annuler():
    """Retire uniquement ce que cet installeur a ajouté : les ajouts des AUTRES installeurs faits depuis sont conservés
    (avant, le fichier entier était remis dans son état d'avant l'installation, ce qui effaçait leurs ajouts)."""
    if not os.path.exists(MANIFESTE):
        print("Rien à annuler : aucune installation trouvée (_sauvegarde_photo_profil/manifeste.json absent).")
        return 1
    m = json.loads(lire(MANIFESTE))
    for r in m["modifies"]:
        p = os.path.join(RACINE, r)
        src = os.path.join(SAUVEGARDE, r)
        if not os.path.exists(p):
            if os.path.exists(src):
                shutil.copyfile(src, p)
                print(f"  restauré : {r}")
            continue
        actuel = lire(p)
        propre = _retirer_ajouts(r, actuel)
        if propre == actuel:
            print(f"  inchangé : {r} (aucun ajout de cet installeur trouvé)")
            continue
        if r.endswith(".py"):
            try:
                compile(propre, p, "exec")
            except SyntaxError as e:
                if os.path.exists(src):
                    shutil.copyfile(src, p)
                    print(f"  restauré depuis la sauvegarde : {r} (retrait ligne à ligne impossible : {e.msg})")
                continue
        ecrire(p, propre)
        print(f"  ajouts retirés : {r} (le reste du fichier, y compris les autres installeurs, est conservé)")
    for r in m["crees"]:
        p = os.path.join(RACINE, r)
        if os.path.exists(p):
            os.remove(p)
            print(f"  supprimé : {r}")
    shutil.rmtree(SAUVEGARDE, ignore_errors=True)
    print('\nPhoto de profil retirée (les autres installeurs sont conservés ; les photos déjà envoyées restent dans photos_profil/). Relance Flask puis Ctrl+F5.')
    return 0


def patcher_index(html):
    nl = fin_de_ligne(html)
    if "photo_profil.css" in html or "39_photo_profil.js" in html:
        raise ValueError("index.html contient déjà la photo de profil.")
    if "</head>" not in html or "</body>" not in html:
        raise ValueError("balise </head> ou </body> introuvable dans templates/index.html")
    if 'id="btn-profil"' not in html:
        print("  (attention : cercle du compte id=\"btn-profil\" non trouvé dans index.html ; la photo ne pourra pas s'afficher)")
    html = html.replace("</head>", '    <link rel="stylesheet" href="/static/css/photo_profil.css?v=1">' + nl + "</head>", 1)
    i = html.rfind("</body>")
    return html[:i] + '<script src="/static/js/39_photo_profil.js?v=1"></script>' + nl + html[i:]


def patcher_app(py):
    if "bp_photo_profil" in py:
        raise ValueError("le blueprint photo_profil est déjà enregistré")
    nl = fin_de_ligne(py)
    i = re.search(r"^[ \t]*from[ \t]+routes\.bancassurance[ \t]+import[ \t]+bp[ \t]+as[ \t]+bp_bancassurance[ \t]*(?=\r?$)", py, re.M)
    r = re.search(r"^([ \t]*)app\.register_blueprint\(bp_bancassurance\)[ \t]*(?=\r?$)", py, re.M)
    if not i or not r:
        raise ValueError("lignes d'import / d'enregistrement de bp_bancassurance introuvables dans app.py")
    py = py[:r.end()] + nl + r.group(1) + "app.register_blueprint(bp_photo_profil)" + py[r.end():]
    return py[:i.end()] + nl + "from routes.photo_profil import bp as bp_photo_profil" + py[i.end():]


def diagnostiquer(avant, apres, chemin):
    try:
        compile(apres, chemin, "exec")
    except SyntaxError as e:
        try:
            compile(avant, chemin, "exec")
        except SyntaxError as e0:
            raise ValueError(f"{rel(chemin)} contient DEJA une erreur de syntaxe avant l'installation "
                             f"(ligne {e0.lineno} : {e0.msg}). Corrige-la d'abord ; l'installeur n'y touche pas.")
        raise ValueError(f"{e.msg} dans {rel(chemin)}, ligne {e.lineno} (l'erreur vient de l'ajout).")


def verifier_integrite():
    texte = (ROUTE + JS + CSS).replace("\r\n", "\n").replace("\r", "\n")
    if hashlib.sha256(texte.encode("utf-8")).hexdigest() != EMPREINTE:
        print("[ARRET] Ce fichier installer_photo_profil.py n'est plus identique a l'original (il a ete modifie, recopie ou coupe).")
        print("Aucun fichier du projet n'a ete touche. Retelecharge-le depuis la conversation, place-le tel quel a la racine du projet,")
        print("sans l'ouvrir pour le modifier ni le copier-coller, puis relance : py installer_photo_profil.py")
        return False
    return True


def installer():
    if not verifier_integrite():
        return 1
    retire = os.path.exists(MANIFESTE)
    if retire:
        print("Une version précédente est installée : retrait, puis réinstallation.\n")
        if annuler() != 0:
            return 1
        print()
    index = trouver("templates/index.html")
    app_py = trouver("app.py")
    manquants = [n for n, p in (("templates/index.html", index), ("app.py", app_py)) if not p]
    if not os.path.isfile(os.path.join(RACINE, "auth.py")):
        manquants.append("auth.py")
    if manquants:
        print("Fichiers introuvables : " + ", ".join(manquants))
        print("Place ce script à la racine du projet, à côté de app.py.")
        return 1
    crees = {"routes/photo_profil.py": ROUTE, "static/js/39_photo_profil.js": JS, "static/css/photo_profil.css": CSS}
    try:
        nouveaux = {index: patcher_index(lire(index)), app_py: patcher_app(lire(app_py))}
        diagnostiquer(lire(app_py), nouveaux[app_py], app_py)
        compile(ROUTE, "routes/photo_profil.py", "exec")
        for r in crees:
            if os.path.exists(os.path.join(RACINE, r)):
                raise ValueError(f"{r} existe déjà")
    except Exception as e:
        print(f"[ARRÊT] {e}\nAucun fichier n'a été modifié par cette installation.")
        if retire:
            print("ATTENTION : la version précédente a été retirée juste avant : le projet est revenu à son état d'ORIGINE.")
        return 1
    try:
        import PIL  # noqa: F401
        pil = True
    except ImportError:
        pil = False

    modifies = [rel(p) for p in nouveaux]
    os.makedirs(SAUVEGARDE, exist_ok=True)
    for r in modifies:
        dest = os.path.join(SAUVEGARDE, r)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copyfile(os.path.join(RACINE, r), dest)
    ecrire(MANIFESTE, json.dumps({"modifies": modifies, "crees": list(crees)}, indent=2))
    for p, t in nouveaux.items():
        ecrire(p, t)
    for r, t in crees.items():
        ecrire(os.path.join(RACINE, r), t)
    os.makedirs(os.path.join(RACINE, "photos_profil"), exist_ok=True)

    print("Installation terminée :")
    print("  - index.html : feuille de style photo_profil.css et script 39_photo_profil.js ajoutés")
    print("  - app.py : blueprint photo_profil enregistré")
    for r in crees:
        print(f"  - créé : {r}")
    print("  - dossier des photos : photos_profil/")
    if not pil:
        print("  (Pillow n'est pas installé : les photos JPG, PNG et WEBP sont gardées telles quelles, recadrées à l'affichage. Optionnel : py -m pip install pillow)")
    print(f"\nSauvegarde : {rel(SAUVEGARDE)}/   (py installer_photo_profil.py --annuler pour tout défaire)")
    print("Relance Flask (le backend Python a changé), puis Ctrl+F5. Menu du compte : « Ajouter ma photo ».")
    return 0


if __name__ == "__main__":
    sys.exit(annuler() if "--annuler" in sys.argv else installer())
