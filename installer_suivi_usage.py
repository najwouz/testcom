# -*- coding: utf-8 -*-
"""
installer_suivi_usage.py : suivi de l'utilisation de COMPASS, réservé aux administrateurs.

  • Pour chaque utilisateur et chaque mois : nombre de connexions, temps passé, durée moyenne par connexion,
    jours d'utilisation, taux d'utilisation, dernière connexion ; export Excel.
  • Accès : menu de gauche, section « ADMINISTRATION » > « Suivi d'utilisation » (visible seulement pour
    les comptes dont le profil est « admin » dans users.json).
  • Règles :
      - Connexion : ouverture de COMPASS (ou connexion) après plus de 30 minutes sans activité ;
      - Temps passé : temps d'activité réelle, compté minute par minute tant que l'onglet COMPASS est affiché
        et que l'utilisateur a été actif (souris, clavier, défilement) dans les 5 dernières minutes ;
      - Taux d'utilisation = jours ouvrés où l'utilisateur a utilisé COMPASS ÷ jours ouvrés du mois
        (mois en cours : jours ouvrés écoulés). Très active ≥ 75 %, Régulière 40-75 %, Occasionnelle < 40 %, Inactive 0 %.
  • Données rangées dans suivi_usage/usage_AAAA-MM.json (racine du projet), un fichier par mois.
  • Le suivi commence à l'installation (pas d'historique avant). Rien n'est actif dans la version légère.

À placer à la racine du projet (à côté de app.py), puis :
    py installer_suivi_usage.py                        -> installe
    py installer_suivi_usage.py --admin LOGIN [--admin LOGIN2]  -> installe et donne le profil admin à ces comptes
    py installer_suivi_usage.py --annuler              -> retire les ajouts (les données de suivi sont conservées)

  1. crée     routes/suivi_usage.py, static/js/45_suivi_usage.js, static/css/suivi_usage.css
  2. modifie  templates/index.html (style + script), app.py (blueprint suivi_usage enregistré)
  3. sauvegarde les fichiers modifiés dans _sauvegarde_suivi_usage/ ; rien n'est écrit si une vérification échoue.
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
SAUVEGARDE = os.path.join(RACINE, "_sauvegarde_suivi_usage")
MANIFESTE = os.path.join(SAUVEGARDE, "manifeste.json")
EMPREINTE = "adc6cb32fef6de200343c56dc43e6569449876198ca92790cdca2d58bf371e6c"

_PAYLOAD = {
    "route": "eNq9Wtty3DYSfZ+vQNHlMpmMqJGdpLKzGW8UW0mUsqWULWezNTXFgklQQ4m38KJLtPqXPEb7B/usH9vTAEgCnJHip1VFFgkCjb6e7gbyhO18tsPCIkry0zlrm3jnaxqZOI7zrmgbUbM5q9vkImGRYOmztknSpOZNUuQ08Or47c/7798zt7q/q0V1cX/HeHvFeJQleVI3FW9EW9WsLNqKpRzb5HWbNnK5508mjP18/P6E7fIy2W1rfip26+Q05ykzfnZeMj0YPeNhA04a7CLyi+Iaf0suCZdYy9xGMZzi96sZq6esyE9T0bCLpE4+poLhseMfbDGiFntg4oeDE6aYkIwrVv6RFUm92MfPztu3xEXDQYO3LBMQQqRya5OcO5a6zZPfWoHpzYOb7Iqrsqiajb2y+/9kot9R5CxOwnUiKnZwFWLrR7eavLv/85R0APuEPA1bzCf6LITuUo/NwcwOe1XkubgiM8LquWB50V6IFEoK+w+ibvCWldC3YPd/wPo0p2raSli2L1rGy+r+z1oS6teT0Iz91vI8MhyHNJU/40xgURvSgsGokShb8FmmrWT+xYxBSjKpL1k+EVmJr7yuMXfOGvlqOgWcUKRTFrZZm+JVLZZ20o8NzxtwRI6sXaMTgmTlMWn5/k7yLbqJlsewj0V7CtJwuRo+DWZ3QbTEyC6LedKw6P4uTlIYKuK58sQvIUqVJ/d/VnjR8sgdXJIzkeZTzOCv1G/NpBqheCHZfUZaimFBT+uBQiyyQnHOzgpJ6P6/GyyrN7DYybrbTW4vKGxZBJ8m/3DTNo8SmIVdiDyqBJ7/LjlV4SvULDhjSMunIyr3dxhO6emsrcE0HIa3NCV6tm4TluQhxIUEr+EfsFPNKp6fygepKokxgQoK+W+gw8E/qyGgW/EwgRrAa1kVZ6LxpvC2PiykjcGdT7g1STIKKnJ+yMGr7j0puici2T0XdffUrCvBCQf7gSQTk7gqMrDYCHpj+gu9T/vRqZwZCSDbRM2PU16fd5O/S1tRVknekGtWFYwa8LKcSi6S+HrKKgFXq/G5Br8B+Q891jUsq+nxtll35NLiNMkDWpPUk8nHki2GHVzH0KMzZUGQ80wEAVDh8Gj/1cnhL4cnB8HR8YdfDt68OQheHR8dHfx6eHwEGoi2zwg25c8T7I9AjmCdmqwzxNjipcTbqgjXPLGil0JoO5JMDl7tvzsJ3u7/GpAPnhxgu7/N2AM/TyDtDpR5/8cUvgyhkFc40YPiJPLA+2VGwN/8Ge0KSOiAiv4SchpQgd3fHZ58eHcQnBx/ODl4H7w5eA8Gns8e2L2X3NhP5JU4JbyVGEveighP4OZiMgkQsxUwcDE4kP/uTRGeu94kIKcMoKrqFAQX7OaWPfzzhDna5x3KAZEOlEnAAxFWCXhZgLmGyEpIEZWQHyQgL9hy5s9Wk8kkEjELogLuIyrXm8sIjvC9qP2SN2v/rEhy13BEvyqKJqBPU2a5jwJwLMv4OcCgqt1oymDQugmK88VJ1Qo1oxLgAOVAt3e4FsA5mXP09nqGxcHA4pTFjgr5G1pzKyMeu/fkSHuVSS+JFRYlObM0rL4aO1pfl/SyUvog11QWcQy0rJ05THSrQA8fLVG6nTsppCZqt/SGXZvqenihn8sEcVuUIncR7yJXZdbCkWWW4zH4bWwvsJkjRfhpwSM39vppAiVA2chKoCTwtwl8gmR6ig9fgoI5CjLXnjrFVLXfFv2BsiZgGV8PaZspf3XjogrF4nue1mKwXF40bHDpAoUTjcipjGoFwlKf/nE9JLtNV1/OVuwbtiWovbH55SsI984CERu339uYv93Y0qQZfSvZ58zx8exMNk2LYUTOpfNpFpY2jdqsdLcoF6FAVAAvIuB1mCRaeT0FOF8lypSHQm1bDp96uXwgU8iryJBkuxYXpq575OhmamQXrkw4U5ZxwuIcJZRWHFLtazW5q9AJ8Vu7UZCV8ahwqJMcKV0Oom68C+/vIqpcfcrdY5O5w7Y+8DeWzDpP/7XzNHOAHObnTjERv17ske/0WZmGaox5myQMJ2iVExhos7TjYuWfAn6lOga1w6Nb6bet/Opo/QVKJY5nW1+HS7scz1uZ0XRU5Egsk28/EjijYHSdjRYJ3paJZl1E9WLpUBflrLzJt1ZtQOZUk7s00KJHk0lE1haKXxqDo0LlNwoeJA3Mog9qihxxPDOA5dAG3OqKxr1xinMAjvTdW1jpi9lMTh2MRSiiqyc/Ly5dRbwZuWQfZzrHDhtq7ZHFPsVh+3XSrRbsMafq51Lx+ujcnaeRMf0T3MdAXM3jjSOraIXOBq2lkxeZs7LMgJGAyhy0Cspgkoa5pipSMVokhwBPqQiJC1M8mrfU+1u80RCx1hdwxN+MqgNdGtGrwa0A2kjTIeY6w8BPukcBL1AubcSMWgNj0AcSRg28ZI/WqSMoXZosrtjnC7ZnTRjCTAT9TKmgR43Knv44f/rWUJVIe46/WbBxNbvBVK8myRKV5fDdPHIlBc+y8hgFSItbEJ1H0SgvdSnWKsFG8Ucl2m0P7KiUA3lu4NpVmfsgHHiGC3lssWCOXO90FKXrBNQAitoszzhiD4K4JPmVJ+H8irBcdmh1mSYguuNoRQyR3PVrflbkKKXRHgqXSHnLPYWOup+kdlLBh98UQHatg1iiFg3LVdOOco9bihjJ4Q6U/GvB4ezGgNzdgG1Fd5gw6T3C2Av55qUxZwMZFf4h4KkSn03tpQrn1uj78BkOFpvQSvv4l0KcS0lR+Xxp+1tuu31ErxuJz7R33pnPBKcgyWuqDOrOOaxSdqMH1TBnkRiLfHM+ZxfS+OdTPECL21a5ng/IzvCXJL1QHidP5oBassdQWenhqrfb7raTSx+bmR65PYnYZerQ0DxQhNduX7vVro302pdVKFAe2AwN5YVayzTlAfWrHAw4kISWq74iUnkZ/9WwgIhcagW7ZR77t2wNNdfjxDOuch6YNpQ3QwfQJUJiRlc4KmPYU6TFaI5m7kyyfKYNL1dssbOB3lM2k6ijv/QQSuMjTrRag2HPNnP31Ia0mx7XASrrCWB8KTEeHBm5246rYRviS9N9gFPazBANBxQ4wXENTiGATcGS6K/XN3S8sWAqcezN0NvjeGab+Lva6yQGUXuqfFAmXawacCSPC7boPfAhWyvP83EuACx2byyo0YXgXLni1P5G9cq8cxF6keakXR+rXkZEZKrpqejEY5HZqGdGFKyahV5G340SBo+jj0q/SrEkJpo79TLehayDCZRM6RG6JwuNZ22pPeajNsH8Bqk2xMHBpsQSKhDP9Cnv8mw1dvbbYdmtiSA+haN7Lq4XKc8+Rpylc+bupEslANpNeh7KFRy46cLTs1LGjUMQRgLjz7TTk/I0jHYO6KhNSXPyoUdk2eiiKy1RngCba/NYajgHUi3CgCE38fKr+d4LJWxMwqL7pRYeZ1FuJJ09RmSjpqoJ3119iERdN9qx2IcD6w/6ROmWjlqRBGoT7Kkn3daQPNAYYNNuBfVBVNUM2Jr5CC+c4LvI8HqWpcfMVojIwKjolCFLJn0U7CO3qBBVmpdBAO8gppKy65bMFL0JdVkHdUYh2/NhpNRfCHsOkBmrjZz6lxrZ7FGNyy2rRcX11/YOVU51R8dDG7Xq1iKX0jlFhvPusdtHR3WgL/oOsy8QRmbQWl06Y3eVZfkWJ95WejfDQQpOWQSydKhFWKuqOEousiKStTF9Y7u7OHWf4tciFzs361u2ZjfZfPY8unVIM2sF6viU3TJdhz+ifn23+GlWUHP/b2bQZWQJxeOEDP+V0cRoz0eG2bTcUFFFMR3PRf5r3vDvK1x2uMshaTkfhvqGUEmDGwLjkE6ckjhBhKoPKrWtBhx1fq4KXMWQXPuWJNIW6dBs922RMo/zRmcmg9RRkX1Ul6ZWekrt/tVYYF11uvrW0MMSVQ9YoM3IgbwHFmOJdkRrjTn9J1ndWfeJijcrG1rcbV5Auk89tUgnlmHy6+72k5lZMN3emat1t6reJXBFNOqkslopg1NySOi+Iyn8766hlsNj86QIriDvyP+JIgdJRc2mM1WYVywcOrAtr69SdTR7aeBnjGYyIEhM3cspto7ElTp8xXnlWohG3qQt4t6lSGp1X2Hg6yV576UvF9TLrZNXQ1cFIcMCF9Yp0J6E/R3Q7ux/9+r1wfc//HiIwHVfABn2vsLvF1NcWKlfet77Gs/P6d0bHTBe1j5otlkOqKL/U4Fca4mRlX+ZRNDPQu5mMOzH8I7fBS6AVMfh7D93DEXjXEicuzY49deUvXo5/KRpeLim6zGZXNHiFpc5tU1bFBfoq+juwucqra+c6WTrrVgGMZrrErZDTZomoSSwe5FHPtnyKkuhxow39U5B1/ciKnD9L+hYp6TLOGmJLFUWcbzJ/wDxngQT",
    "js": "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",
    "css": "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",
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


RETRAITS = {'index.html': ['^[ \\t]*<link rel="stylesheet" href="/static/css/suivi_usage\\.css[^"]*">[ \\t]*\\r?\\n',
                           '<script src="/static/js/45_suivi_usage\\.js[^"]*"></script>[ \\t]*\\r?\\n'],
            'app.py': ['\\r?\\n[ \\t]*from routes\\.suivi_usage import bp as bp_suivi_usage[ \\t]*(?=\\r?\\n|\\Z)',
                       '\\r?\\n[ \\t]*app\\.register_blueprint\\(bp_suivi_usage\\)[ \\t]*(?=\\r?\\n|\\Z)']}


def _retirer_ajouts(r, texte):
    for motif in RETRAITS.get(os.path.basename(r), []):
        texte = re.sub(motif, "", texte, flags=re.M)
    return texte


def annuler():
    """Retire uniquement ce que cet installeur a ajouté : les ajouts des AUTRES installeurs faits depuis sont conservés
    (avant, le fichier entier était remis dans son état d'avant l'installation, ce qui effaçait leurs ajouts)."""
    if not os.path.exists(MANIFESTE):
        print("Rien à annuler : aucune installation trouvée (_sauvegarde_suivi_usage/manifeste.json absent).")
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
    print('\nSuivi d\'utilisation retiré (les autres installeurs sont conservés ; les données restent dans suivi_usage/). Relance Flask puis Ctrl+F5.')
    return 0


def patcher_index(html):
    nl = fin_de_ligne(html)
    if "suivi_usage.css" in html or "45_suivi_usage.js" in html:
        raise ValueError("index.html contient déjà le suivi d'utilisation.")
    if "</head>" not in html or "</body>" not in html:
        raise ValueError("balise </head> ou </body> introuvable dans templates/index.html")
    html = html.replace("</head>", '    <link rel="stylesheet" href="/static/css/suivi_usage.css?v=1">' + nl + "</head>", 1)
    i = html.rfind("</body>")
    return html[:i] + '<script src="/static/js/45_suivi_usage.js?v=1"></script>' + nl + html[i:]


def patcher_app(py):
    if "bp_suivi_usage" in py:
        raise ValueError("le blueprint suivi_usage est déjà enregistré")
    nl = fin_de_ligne(py)
    i = re.search(r"^[ \t]*from[ \t]+routes\.bancassurance[ \t]+import[ \t]+bp[ \t]+as[ \t]+bp_bancassurance[ \t]*(?=\r?$)", py, re.M)
    r = re.search(r"^([ \t]*)app\.register_blueprint\(bp_bancassurance\)[ \t]*(?=\r?$)", py, re.M)
    if not i or not r:
        raise ValueError("lignes d'import / d'enregistrement de bp_bancassurance introuvables dans app.py")
    py = py[:r.end()] + nl + r.group(1) + "app.register_blueprint(bp_suivi_usage)" + py[r.end():]
    return py[:i.end()] + nl + "from routes.suivi_usage import bp as bp_suivi_usage" + py[i.end():]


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
        print("[ARRET] Ce fichier installer_suivi_usage.py n'est plus identique a l'original (il a ete modifie, recopie ou coupe).")
        print("Aucun fichier du projet n'a ete touche. Retelecharge-le depuis la conversation, place-le tel quel a la racine du projet,")
        print("sans l'ouvrir pour le modifier ni le copier-coller, puis relance : py installer_suivi_usage.py")
        return False
    return True


def definir_admins():
    """--admin LOGIN : donne le profil « admin » à ces comptes dans users.json (copie de sauvegarde avant), puis liste les admins."""
    p = os.path.join(RACINE, "users.json")
    if not os.path.isfile(p):
        print("  (users.json introuvable à la racine : profils non vérifiés)")
        return
    try:
        users = json.loads(lire(p))
    except Exception as e:
        print(f"  (users.json illisible : {e})")
        return
    demandes = [sys.argv[i + 1] for i, a in enumerate(sys.argv[:-1]) if a == "--admin"]
    if demandes:
        index = {k.upper(): k for k in users}
        changes = []
        for d in demandes:
            k = index.get(d.strip().upper())
            if k is None:
                print(f"  (--admin {d} : compte introuvable dans users.json)")
            elif users[k].get("role") != "admin":
                users[k]["role"] = "admin"
                changes.append(k)
        if changes:
            os.makedirs(SAUVEGARDE, exist_ok=True)
            shutil.copyfile(p, os.path.join(SAUVEGARDE, "users_avant_admin.json"))
            ecrire(p, json.dumps(users, ensure_ascii=False, indent=2))
            print("  - profil admin donné à : " + ", ".join(changes) + "  (à prendre en compte : se déconnecter puis se reconnecter)")
    admins = sorted(k for k, v in users.items() if v.get("role") == "admin" and v.get("actif", True))
    if admins:
        print("  - comptes qui verront le suivi (profil admin) : " + ", ".join(admins))
    else:
        print("  ATTENTION : aucun compte n'a le profil admin. Relance avec : py installer_suivi_usage.py --admin TON_LOGIN")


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
    crees = {"routes/suivi_usage.py": ROUTE, "static/js/45_suivi_usage.js": JS, "static/css/suivi_usage.css": CSS}
    try:
        nouveaux = {index: patcher_index(lire(index)), app_py: patcher_app(lire(app_py))}
        diagnostiquer(lire(app_py), nouveaux[app_py], app_py)
        compile(ROUTE, "routes/suivi_usage.py", "exec")
        for r in crees:
            if os.path.exists(os.path.join(RACINE, r)):
                raise ValueError(f"{r} existe déjà")
    except Exception as e:
        print(f"[ARRÊT] {e}\nAucun fichier n'a été modifié par cette installation.")
        if retire:
            print("ATTENTION : la version précédente a été retirée juste avant : le projet est revenu à son état d'ORIGINE.")
        return 1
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
    os.makedirs(os.path.join(RACINE, "suivi_usage"), exist_ok=True)

    print("Installation terminée :")
    print("  - index.html : feuille de style suivi_usage.css et script 45_suivi_usage.js ajoutés")
    print("  - app.py : blueprint suivi_usage enregistré")
    for r in crees:
        print(f"  - créé : {r}")
    print("  - dossier des données : suivi_usage/")
    definir_admins()
    print(f"\nSauvegarde : {rel(SAUVEGARDE)}/   (py installer_suivi_usage.py --annuler pour tout défaire)")
    print("Relance Flask (le backend Python a changé), puis Ctrl+F5.")
    print("Menu de gauche (comptes admin) : ADMINISTRATION > Suivi d'utilisation. Le suivi démarre maintenant.")
    return 0


if __name__ == "__main__":
    sys.exit(annuler() if "--annuler" in sys.argv else installer())
