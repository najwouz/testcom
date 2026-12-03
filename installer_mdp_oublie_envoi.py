# -*- coding: utf-8 -*-
r"""
installer_mdp_oublie_envoi.py : répare l'envoi du mail « Mot de passe oublié » de COMPASS.

À placer à la racine du projet (à côté de app.py), puis :
    py installer_mdp_oublie_envoi.py            -> remplace mdp_oublie.py (l'ancien est sauvegardé)
    py installer_mdp_oublie_envoi.py --annuler  -> remet l'ancien mdp_oublie.py

Ce qui change dans l'envoi du code :
  - le mail part de la boîte Pilotage Retail (celle du mail d'actualisation), sinon du compte par défaut d'Outlook ;
  - si pywin32 manque ou échoue dans Flask, l'envoi passe par PowerShell + Outlook (toujours présent sous Windows) ;
  - chaque demande est notée dans mdp_oublie_journal.csv : envoyé, échec (avec l'erreur), compte inconnu, sans adresse, limite ;
  - diagnostic : py mdp_oublie.py --verifier LOGIN | --tester ADRESSE | --journal
L'écran (lien « Mot de passe oublié ? », panneau en 2 étapes) et les routes ne changent pas.
"""
import base64
import hashlib
import json
import os
import shutil
import sys
import zlib

RACINE = os.path.dirname(os.path.abspath(__file__))
SAUVEGARDE = os.path.join(RACINE, "_sauvegarde_mdp_oublie_envoi")
MANIFESTE = os.path.join(SAUVEGARDE, "manifeste.json")
CIBLE = os.path.join(RACINE, "mdp_oublie.py")
EMPREINTE = "4eeb5eae862127b2802a5829144aa8f96a3361e4d54c0da8f10802bf5b901ccc"
_PAYLOAD = """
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
"""


def contenu():
    t = zlib.decompress(base64.b64decode("".join(_PAYLOAD.split()))).decode("utf-8")
    if hashlib.sha256(t.encode("utf-8")).hexdigest() != EMPREINTE:
        raise ValueError("ce script a été modifié ou abîmé : redemande le fichier d'origine")
    return t


def installer():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    if not os.path.exists(CIBLE):
        print("mdp_oublie.py introuvable : lance d'abord  py installer_mdp_oublie.py  (il ajoute « Mot de passe oublié ? »),")
        print("puis relance ce script. Rien n'a été modifié.")
        return 1
    try:
        neuf = contenu()
        compile(neuf, "mdp_oublie.py", "exec")
        with open(CIBLE, encoding="utf-8") as f:
            ancien = f.read()
        for besoin in ("def demander(", "def valider("):
            if besoin not in ancien:
                raise ValueError(f"mdp_oublie.py ne contient pas « {besoin} » : fichier différent de celui attendu")
    except Exception as e:
        print(f"[ARRÊT] {e}\nAucun fichier n'a été modifié.")
        return 1
    if ancien == neuf:
        print("Déjà installé : rien à faire.")
        return 0
    if not os.path.exists(MANIFESTE):                       # on ne garde que la toute première version (celle d'avant)
        os.makedirs(SAUVEGARDE, exist_ok=True)
        shutil.copyfile(CIBLE, os.path.join(SAUVEGARDE, "mdp_oublie.py"))
        with open(MANIFESTE, "w", encoding="utf-8") as f:
            json.dump({"modifies": ["mdp_oublie.py"]}, f, indent=2)
    with open(CIBLE, "w", encoding="utf-8", newline="\n") as f:
        f.write(neuf)
    print("Installation terminée : mdp_oublie.py remplacé (ancienne version dans _sauvegarde_mdp_oublie_envoi/).")
    print("\n1. Relance Flask.")
    print("2. Teste l'envoi tout de suite, sans passer par l'écran :")
    print("      py mdp_oublie.py --tester ton.adresse@sahambank.com")
    print("3. Vérifie le compte qui ne reçoit rien :")
    print("      py mdp_oublie.py --verifier SON_LOGIN")
    print("4. Après une demande depuis l'écran de connexion :")
    print("      py mdp_oublie.py --journal")
    return 0


def annuler():
    if not os.path.exists(MANIFESTE):
        print("Rien à annuler.")
        return 0
    shutil.copyfile(os.path.join(SAUVEGARDE, "mdp_oublie.py"), CIBLE)
    shutil.rmtree(SAUVEGARDE, ignore_errors=True)
    print("Ancien mdp_oublie.py remis. Relance Flask.")
    return 0


if __name__ == "__main__":
    sys.exit(annuler() if "--annuler" in sys.argv else installer())
