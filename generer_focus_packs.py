# -*- coding: utf-8 -*-
r"""
generer_focus_packs.py : page HTML autonome « Focus hebdo packs », séparée de COMPASS.

Elle lit la feuille Packs avec les MÊMES règles que le Focus forfaits de COMPASS (data_service._packs_prepare) :
  production = vue Global, placements sur EER = vue EER, placements sur stock = vue Stock.
La page s'ouvre dans Chrome / Edge sans serveur : filtres Délégation > DRPP > UC > Agence, semaine, onglets Global / CLIPRI / CLIPRO,
chiffres clés, graphe hebdomadaire, tableau semaine par semaine, et bouton « Télécharger en Excel » (3 feuilles, couleurs Saham).

À placer à la racine du projet COMPASS (à côté de app.py), puis :
    py generer_focus_packs.py                       -> toute la banque
    py generer_focus_packs.py --drpp AGADIR         -> une page par DRPP demandée (nom exact ou partie du nom)
    py generer_focus_packs.py --dr SUD              -> une page par délégation demandée
    py generer_focus_packs.py --sortie "C:\chemin"  -> dossier de sortie (défaut : Focus_packs\ à côté du script)
Attention : la page contient les chiffres de tout son périmètre ; ne la diffuser qu'aux personnes qui y ont droit.
"""
import argparse
import base64
import datetime
import gzip
import json
import os
import re
import sys
import time
import unicodedata
import zlib

BASE = os.path.dirname(os.path.abspath(__file__))
HIER = ["Libellé Délégation Régionale", "Libellé DRPP", "Libelle UC (Gest)", "Libelle Agence"]
COLS_MARCHE = ["Libelle Marché Principal", "Libelle Marché", "Marché"]
GABARIT = """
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
Dh6a6Qj/BEf4wa9+8MOO/0b/k/0l/hJAXbxaPdO2xx3RYhUKSCQSCSCRyEw8ppKnt4vKpJSp6LEK+T8OJ8OLiBHRCv3BeNEYnyVK
CG92nu+Wq+/9q2lnMr84zSdbMA7qxGqw4dP3GxhSCoSZ18j9rVGsPenXmmpCB9mvPtxHszf9FJxwL1LJyutN14wYj2pCUd+To8W5
ksFx694DZLHwznU0c9/tFuMXDxV4Nt1fzGb71/EdSETYItQeh+rNYpC5qmbNh3S4AH3OtAJL4oeb+3zPrEVxylnAeZUZh0pzPnoa
7lTgg3Pb70ELaII+OLt+q7+bOLF5NF8XpcsbU0vOtNwe7Cu1Vv0d+7lRJt4pRc5xtDjo3hbh9h/FqXlnGI8UZqeNTK7T2y/Opue3
t48t8Mo4WmzcRPvlyCm0uM1cKTcojM/T2cvu7Th2pban09m5/hhTLvbLs/oYB4GLcTV2XWvXInsLJVnp91uxAaTWvVHWbN2q10+j
m5bSa3WnTzC7fkg83Q6ms7OrQupmMinf5BHiJr+j3LUm+6Wn1zbstMPZZLRgjB+HN80k1GWR+jRt4tipMiyX4veXw8r06b5QVyPG
9fi6UoNJZ6O0/16ZxSvqY+fUHIYRs6GWqT8W6m/h+/P9t9LNUzw7KL/F+k+DweJpYM5vsq2nR8RiiClvxUmj+fq+eI0mUo1OVUlc
FE4Xd939tyeMqWnx/KwZexx0TxuxWmyRz75Gpm9wqMmmM+XL8n4RWubm/A2rb6RrauPCOFMcjypvzf79XSGsvxd2BjfT21PsR5Tb
Xu2q+lALT6t7iUovru3vJ25n8fZt9eapPdmJVntwk7/a7+UGxfgwmr4q7U0f36/qT1evcEG4a70v9u7LN/sPqeLsAgd7V+nRW6mQ
e9Uuz5XIRa48icdfG+bs9eo195TtdVQTFl9nRjI9jGX1YblWTSI4w1utlmj0s29Pw3xzUKw1UpeTc4hsp4V0N60ORnqmGy489O/g
Oz00q7B/UhvXyuCu2T+91PpJdOjVtNAe3PU1NV6qJF+b89frt1ouqWXm7838dTZdjxWSpcv84/5slmjAH+S8W9Jjo9o7jNwXzdLi
Na8b/VoTNlDGcJhtz8+TMI/GSVb+taGad5lbvXsH/2htUbiEK1Yx8R6dYadwn+7XF+fJ+5r+MLw5r13h7Aib48nlNU6jtBkcoYfq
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
39+6Uuk=
"""


def k(v):
    t = unicodedata.normalize("NFKD", str(v)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", t.lower())


def classe_marche(v):
    """0 = CLIPRI (particuliers), 1 = CLIPRO (professionnels), 2 = autre marché (compté dans Global seulement)."""
    x = k(v)
    if x == "pro" or "clipro" in x or ("professionnel" in x and "liberal" not in x):
        return 1
    if "clipri" in x or "particulier" in x or "prive" in x:
        return 0
    return 2


def log(m):
    print(m, flush=True)


def lire(ds, vue, filtre):
    df = ds._packs_prepare(vue, filtre.get("dr"), filtre.get("drpp"), None, None, None)
    if df is None or df.empty:
        return None
    manque = [c for c in HIER if c not in df.columns]
    if manque:
        raise ValueError(f"feuille Packs préparée sans les colonnes {manque} (colonnes : {list(df.columns)[:25]})")
    cm = next((c for c in COLS_MARCHE if c in df.columns), None)
    if cm is None:
        log(f"⚠️  vue {vue} : colonne marché introuvable, onglets CLIPRI / CLIPRO vides")
    d = df[df["_sem"].notna()].copy()
    no = d["_newold"].astype(str).str.lower()
    actif = bool((no != "").any())
    d["_g"] = 0
    if actif:
        d.loc[no.str.contains("ancienne", na=False), "_g"] = 1
        d.loc[~no.str.contains("ancienne", na=False) & ~no.str.contains("nouvelle", na=False), "_g"] = 2
    d["_f"] = d["_famille"].astype(str).str.strip().str.upper()
    d["_m"] = d[cm].map(classe_marche) if cm else 2
    d["_s"] = d["_sem"].astype(int)
    for c in HIER:
        d[c] = d[c].fillna("").astype(str).str.strip()
    return d.groupby(HIER + ["_m", "_g", "_f", "_s"], dropna=False)["_mesure"].sum().reset_index()


def construire(ds, filtre):
    try:
        sem = int(ds.get_semaine_courante(None))
    except TypeError:
        sem = int(ds.get_semaine_courante())
    agences, idx_ag, fams, idx_f, vues = [], {}, [], {}, {}
    debut = None
    for v, nom in (("g", "global"), ("e", "eer"), ("s", "stock")):
        t0 = time.time()
        d = lire(ds, nom, filtre)
        flat = []
        if d is not None:
            for r in d.itertuples(index=False, name=None):
                a = tuple(r[:4])
                if a not in idx_ag:
                    idx_ag[a] = len(agences)
                    agences.append(list(a))
                f = r[6]
                if f not in idx_f:
                    idx_f[f] = len(fams)
                    fams.append(f)
                val = round(float(r[8]), 3)
                if not val or r[7] > sem:
                    continue
                flat += [idx_ag[a], int(r[4]), int(r[5]), idx_f[f], int(r[7]), val]
                if v == "g" and r[5] == 0 and val > 0:
                    debut = r[7] if debut is None else min(debut, r[7])
        vues[v] = flat
        log(f"   vue {nom:6s} : {len(flat) // 6} lignes agrégées ({time.time() - t0:.0f} s)")
    return {"sem": sem, "debut": int(debut or 1), "agences": agences, "fams": fams, "v": vues,
            "date": datetime.date.today().strftime("%d/%m/%Y")}


def ecrire(data, chemin):
    brut = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    z = base64.b64encode(gzip.compress(brut, 9)).decode("ascii")
    page = zlib.decompress(base64.b64decode("".join(GABARIT.split()))).decode("utf-8").replace("__DONNEES__", z)
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    return os.path.getsize(chemin)


def nom_fichier(t):
    t = unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9]+", "_", t).strip("_") or "BANQUE"


def main():
    ap = argparse.ArgumentParser(description="Page HTML autonome Focus hebdo packs")
    ap.add_argument("--dr", nargs="+", help="une page par délégation (nom exact ou partie du nom)")
    ap.add_argument("--drpp", nargs="+", help="une page par DRPP (nom exact ou partie du nom)")
    ap.add_argument("--sortie", default=os.path.join(BASE, "Focus_packs"), help="dossier de sortie")
    a = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    os.chdir(BASE)
    if BASE not in sys.path:
        sys.path.insert(0, BASE)
    os.environ.setdefault("COMPASS_PRECHAUFFAGE_GEST", "0")
    log("Chargement des données COMPASS…")
    t0 = time.time()
    from data_service import DataService
    ds = DataService()
    if not hasattr(ds, "_packs_prepare"):
        log("❌ data_service ne contient pas le Focus forfaits (_packs_prepare) : lance ce script depuis le dossier de COMPASS.")
        sys.exit(1)
    org = ds.organisation_lookup.reset_index()
    cibles = []
    for niveau, demandes, col in (("dr", a.dr, HIER[0]), ("drpp", a.drpp, HIER[1])):
        for dmd in demandes or []:
            vals = sorted(v for v in org[col].dropna().astype(str).unique() if k(dmd) == k(v)) or \
                   sorted(v for v in org[col].dropna().astype(str).unique() if k(dmd) in k(v))
            if not vals:
                log(f"⚠️  « {dmd} » : aucune {niveau.upper()} correspondante")
            cibles += [(niveau, v) for v in vals]
    if not cibles:
        cibles = [(None, None)]
    for niveau, valeur in cibles:
        libelle = valeur or "BANQUE"
        log(f"\n{libelle} : calcul…")
        data = construire(ds, {niveau: valeur} if niveau else {})
        if not data["agences"]:
            log("   aucune donnée : page non créée")
            continue
        chemin = os.path.join(a.sortie, f"Focus_hebdo_packs_{nom_fichier(libelle)}_S{data['sem']}.html")
        taille = ecrire(data, chemin)
        log(f"   ✓ {chemin}  ({taille / 1048576:.1f} Mo, {len(data['agences'])} agences)")
    log(f"\nTerminé en {time.time() - t0:.0f} s. Ouvre la page avec Chrome ou Edge.")


if __name__ == "__main__":
    main()
