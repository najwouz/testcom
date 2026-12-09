# -*- coding: utf-8 -*-
"""
installer_revue_txt.py : l'avancement de la revue périodique (Conformité) est lu dans Data/revue_periodique.txt
au lieu de la feuille « Avancement revue » du classeur « Conformité et risque de crédit ».

Mêmes colonnes, mêmes calculs, mêmes écrans : le fichier texte est présenté à COMPASS sous le nom de l'ancienne feuille.
Le fichier est relu automatiquement quand il change. S'il est absent ou illisible, la feuille Excel est utilisée.
Séparateur (tabulation, point-virgule, barre, virgule) et encodage (UTF-8 ou Windows) détectés automatiquement.

À placer à la racine du projet (à côté de app.py), puis :
    py installer_revue_txt.py            -> installe
    py installer_revue_txt.py --annuler  -> remet le projet exactement comme avant

  1. crée     dashboards/revue_txt.py
  2. modifie  data_service.py (le fichier où DataService est assemblé) : 5 lignes ajoutées à la fin
  3. sauvegarde le fichier modifié dans _sauvegarde_revue_txt/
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
SAUVEGARDE = os.path.join(RACINE, "_sauvegarde_revue_txt")
MANIFESTE = os.path.join(SAUVEGARDE, "manifeste.json")
EMPREINTE = "91a4f03a7420660372afb44c86a1b91f7dcd04632a935e21bc8baa4cf8623c88"
DEBUT = "# >>> revue_periodique.txt (installer_revue_txt.py)"
FIN = "# <<< revue_periodique.txt"
_MODULE = """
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
"""


def rel(p):
    return os.path.relpath(p, RACINE).replace("\\", "/")


def lire(p):
    with open(p, "rb") as f:
        b = f.read()
    for enc in ("utf-8-sig", "utf-8", "cp1252"):
        try:
            return b.decode(enc), enc
        except UnicodeDecodeError:
            pass
    return b.decode("latin-1"), "latin-1"


def ecrire(p, texte, enc="utf-8"):
    with open(p, "w", encoding=("utf-8" if enc == "utf-8-sig" else enc), newline="") as f:
        f.write(texte)


def module():
    m = zlib.decompress(base64.b64decode("".join(_MODULE.split()))).decode("utf-8")
    if hashlib.sha256(m.encode("utf-8")).hexdigest() != EMPREINTE:
        raise SystemExit("❌ Ce script a été modifié ou abîmé (ouverture dans un éditeur ?). Redemandez le fichier d'origine.")
    return m


def trouver_data_service():
    cands = [os.path.join(RACINE, "data_service.py")]
    for d in (RACINE, os.path.join(RACINE, "services"), os.path.join(RACINE, "dashboards")):
        if os.path.isdir(d):
            cands += sorted(os.path.join(d, n) for n in os.listdir(d) if n.endswith(".py"))
    for p in cands:
        if not os.path.isfile(p) or os.path.basename(p).startswith("installer_"):
            continue
        t, _ = lire(p)
        if re.search(r"^class\s+DataService\b", t, re.M) or re.search(r"^DataService\s*=", t, re.M) \
                or (os.path.basename(p) == "data_service.py" and "DataService" in t):
            return p
    return None


def bloc(nl):
    return nl.join(["", "", DEBUT,
                    "try:",
                    "    from dashboards.revue_txt import brancher as _brancher_revue_txt",
                    "    _brancher_revue_txt(DataService)",
                    "except Exception as _e_revue:",
                    "    print(\"⚠️  revue_periodique.txt non branché :\", _e_revue)",
                    FIN, ""])


def retirer_bloc(t):
    return re.sub(r"(\r?\n)*" + re.escape(DEBUT) + r".*?" + re.escape(FIN) + r"[ \t]*(\r?\n)?", "\n", t, flags=re.S)


def annuler():
    if not os.path.isfile(MANIFESTE):
        print("Rien à annuler : aucune installation trouvée (_sauvegarde_revue_txt/manifeste.json absent).")
        return 0
    with open(MANIFESTE, encoding="utf-8") as f:
        man = json.load(f)
    for r in man.get("modifies", []):
        src, dst = os.path.join(SAUVEGARDE, r), os.path.join(RACINE, r)
        if os.path.isfile(src):
            shutil.copy2(src, dst)
            print("   - restauré :", r)
    for r in man.get("crees", []):
        p = os.path.join(RACINE, r)
        if os.path.isfile(p):
            os.remove(p)
            print("   - supprimé :", r)
    shutil.rmtree(SAUVEGARDE, ignore_errors=True)
    print("\nAnnulation terminée : l'avancement de la revue est de nouveau lu dans la feuille Excel. Relance Flask.")
    return 0


def installer():
    mod = module()
    ds = trouver_data_service()
    if not ds:
        print("❌ Fichier où DataService est assemblé introuvable (data_service.py). Rien n'a été modifié.")
        return 1
    dossier = os.path.join(RACINE, "dashboards")
    if not os.path.isdir(dossier):
        print("❌ Dossier dashboards/ introuvable : place ce script à la racine du projet (à côté de app.py).")
        return 1
    texte, enc = lire(ds)
    nl = "\r\n" if "\r\n" in texte else "\n"
    deja = DEBUT in texte
    cible = os.path.join(dossier, "revue_txt.py")

    if not os.path.isfile(MANIFESTE):
        os.makedirs(SAUVEGARDE, exist_ok=True)
        os.makedirs(os.path.dirname(os.path.join(SAUVEGARDE, rel(ds))), exist_ok=True)
        shutil.copy2(ds, os.path.join(SAUVEGARDE, rel(ds)))
        with open(MANIFESTE, "w", encoding="utf-8") as f:
            json.dump({"modifies": [rel(ds)], "crees": [rel(cible)]}, f, ensure_ascii=False, indent=1)

    nouveau = retirer_bloc(texte).rstrip("\r\n") + nl + bloc(nl) if deja else texte.rstrip("\r\n") + nl + bloc(nl)
    try:
        compile(nouveau, ds, "exec")
    except SyntaxError as e:
        print("❌ Vérification échouée sur %s (%s). Rien n'a été modifié." % (rel(ds), e))
        return 1
    with open(cible, "w", encoding="utf-8", newline="\n") as f:
        f.write(mod)
    ecrire(ds, nouveau, enc)

    print("Installation terminée :")
    print("   - créé    : %s" % rel(cible))
    print("   - modifié : %s (%s)" % (rel(ds), "bloc mis à jour" if deja else "5 lignes ajoutées à la fin"))

    # essai de lecture immédiat
    sys.path.insert(0, RACINE)
    try:
        import importlib
        rt = importlib.import_module("dashboards.revue_txt")
        chemin = rt.trouver_fichier()
        if chemin:
            print("\nFichier trouvé : %s" % chemin)
            df = rt.lire_revue_txt()
            if df is not None:
                print("Colonnes : %s" % ", ".join(map(str, df.columns)))
        else:
            print("\n⚠️  revue_periodique.txt introuvable dans Data/ : tant qu'il manque, la feuille Excel reste utilisée.")
    except Exception as e:
        print("\n(essai de lecture impossible ici : %s)" % str(e)[:120])

    print("\nSauvegarde : %s/   (py installer_revue_txt.py --annuler pour tout défaire)" % rel(SAUVEGARDE))
    print("Relance Flask puis Ctrl+F5 dans le navigateur. Pour la version légère : py generer_compass_leger.py")
    return 0


if __name__ == "__main__":
    sys.exit(annuler() if "--annuler" in sys.argv else installer())
