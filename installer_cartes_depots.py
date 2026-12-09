# -*- coding: utf-8 -*-
"""
installer_cartes_depots.py : les cartes DNR, DR, Créances saines et Créances en souffrance de l'écran
Dépôts & Engagements passent au format des cartes des autres écrans (Focus EER…) et sont affichées en premier,
sous un bandeau « SYNTHESE DEPOTS & ENGAGEMENTS ».

Chaque carte : pastille icône, libellé, encours fin de période en grand, encours moyen cumulé, TRO (couleur habituelle)
et écart au budget (vert favorable / rouge défavorable ; pour les créances en souffrance un dépassement est défavorable),
Les anciennes cartes sont cachées (elles restent remplies par le calcul habituel) :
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
EMPREINTE = "93119048aec49733071ce679ca3c847530b86abb40888cabba5d149f70731e77"
_JS = """
eNqdWd1u20YWvs9TnDhpSMUSLcepm1i2i8RW2iKxU8TeBRZJthiRI3kSimQ5Q8WGa6DvsC+wV4vN
7m2Bvdi7+E36JPudGVIiJbpINoBjzsyZ8/83xxv3aevhT6HIjdQ/RTJLjQ7eadoht0WRJH2RmLPr
f2pJh9cfs+vfjKZ7NEwmYiKnMsFKFDRO86kwgOaVyfHr+mOYi0ST/ywNC03D4avff/1HJ7hFRC9w
/LAi4B8ev+rSIX4O8uuPIgmxp4VKpK7vyIR0WozHOS87+E4MifFYhWfXH92xuf6Xkcxu7DnSXYqY
fgwBzEUsmfCnf9P7TPWkzOnTfyFjJrRRMSBUeP1bIrsUq5GM4+uPXZqJWBY5ZblKQpVhQb5MwrTI
NY1VwnSy64+5SiPZ6VJWKObBHU/TC7ATFtOCETHZ01cvSRrWCERmbY2KaCJNYBUBgZRMIG6lkOu/
Yy+RAIMaDRRcyiHA7gRshMIJ3YEAYJbVxdowafHO0s/lNIuV1Ew5EzkrIBRxWMR0JkbKFDLuMjd8
MUmLmUNR0s5lmGaKabL0utQCvADmp58LrwQ+E8kEQAHd37jlj4skNCpNyO/QJYh6hWaV5yo03gDr
GXg4ePLqdHhCe/SauaJLynbIi5LcsyrHN5wA3ypME4lVdtb7IEDKeHTVrd+oXViCz9RkctEbieT9
0p1Qz+8sO1gTA4SKemGqEr2CYdyCouGRy7zniUomvVDlYcxn0CLUu0MmLyRdAfXbwS38P9fcXV9F
UB7Ub4oczoWI4cgK4CTD2AbZ04sfIgYa4DpubtxnX97apkePv6Htx1vP2Z/950dPDjvU24cLJkbA
iOAxUvmZmGoaUFLEMWlFMwXnheFq9GOVy+e+OTfOgkRqTP5tuy5Z4ssDe8TmNLDkCSycTOylIJdZ
LELpb7x+o98U/b7ovyke9B+M325MuuR5NYD3dzdUc8vrQkFe4HUGNcr0yy9MZG+PvN9//ZtXW/a8
G3hKwBPcXctncSqMb0p8JazSx+LYTzr0rdPDDuDv02a/3x9Q7R/0WouGyEtzNYGnlKnGxiL2Wc9O
g1cNM3L8G39WV+LMcm1JQga3KpJIIofIaC6JFXIhioAoR8KcBWKkga5LGhsz2qU+2IcGwL1Xgs9p
j/1zJLyaE50HJn2RIvJlaSlvnPeecdRc0lQlalpMn+XCXj6EkEbvUNSlqThvPaEr63qVWIL292hT
Pp5LoGkdLAja4N0ubXaw9ugo8gbLd7Zb72wjSNz5I8jYh4QVilUMW60YtrrUd1eeew3Tl0B8PFgx
mclTP6sMxrqPoOq7fsaIelGaFKZyTD7UGU4junePouDnQuYXJzKWoUlz39OZSBo+rLPPc1SdBUae
mwOELIf8SljUcFZO3IK43LjkjA3f7rIvcureAc+BrX9BmMZpzl7oIb8NWpw3QdIukAn8uj5myFis
EW+m5IeeaxAacjIAkALCRU0J07Ndg9QS8Yrj2zhHvu/JceYt+B+LWEubCm3ocWWTuY1AVxU1jeI0
tE3ISnH0lwqeZudFGVbJTGk1irlA2hglej0n3eVsbr/eBmhZhiBYq182Cd9ymYBltzSt9DgJwjjV
KMi+F+Qph3DUO48rTTh4Zhbg7hqcxH4EsDUMW+bxCpxVx+AcsPwb2IXWL5Q2gYgi6DLqORWAggNw
RoyUhn9cgIqXoN54VVAiPG8t0rNCB8aeWtWRMJfCyJIFGELNKsYtqCN+LKZ8ydPSqqOHIxSvOpji
4Fgysz1pQsE++fenRy8YeBe0yKLfW0NxjmC5nq2Ua/u7qjrIzghVM1aTM8N1E0cbCj+4uu/Reqmx
VlSW4tr+JvXo5C/Hp98PT4Z0OPzx5ekJ3RPTbEDD4++efDc8Gh6fnpQIF+4GsxRTNHGpEdb+nNpL
xOckz2ELwd1traXktARSw+ODl396dVJRQsF9gF20t13+2KctbrDCoHK/J3kuLoIMdFJzkcnK8QLk
5thH+DRTyRNsekHDCBQ05PVQERZOO1r4rHWqIBJGaHSXYXRcTKtQq/xu6ZhNtOktDmuZCEej1sy0
8dc3+r7/Jlrv4HcPPxt1dqZdSmpVyAeRkcy58q5XKb1H7LalAzYcd5LbbvyzPNfBtvrkPPU0IBtO
jvhy202Yuu+6njWYiqyWIsKFtqvaXfdLF/pAbj/WSEXYi1Cx1ykMbFFZq7n0klOXT5MmRDuMiyFG
64eB6y65NSgbTdcgdBy5Rpg5Ruzl8rQl0laIQgJ2BLnM2Q28oVO2kKCET2vyXS6PNXRFohjdp//Q
8NmPuxt82srGDRRQ5Np0y4l9jWzI7K0N219ra/votT6DFDAjIXGeGh4d0O6oldw0LNGN9r8AJUpt
3HNPwLV9fhu2Y0drMse+jJcxL6lUy4wVWirz3qGMjRigMwKh4AYKEcP8oQTe5/hGWZBrUrURc1Br
LWS81VRfpWqXIYJ3eJX5ntdZ5O5m5t7h1/FiTBHJmXvDYtPlUdrs2raiXOKjUDNk9+rxHPHbPLaj
BH/TJvQqlfPQokrk/1eubukzvixlc2LkRL2adwN5LkO/kaU79Qbj9pel/0Zz+gPS7fT15lv08rat
3qxDmcRWh7HKtTk4U3FUp4pD9D4mCRKE2ykKnn30bPGmFQESsAAbYBvdVAn3ZxEXEo1hfQka9WWt
APlA0AEeVB7v7iZ7WTIXXKKlBG/1TF5bfRaSRk3K0F4qdKV7q+Zftn29Ly6vcSnke5gqIDM/lXAG
6VvP6FaY0eCtQLhyVAdxbZ4V7vJmeD5YWKUNc0nbXajGCVQVu1VfrRW8qXiHZd0P0hG/TBP5gY4K
F4ovR6A1Q8FvTIWqq/Oqzz05p09uyKvG3KUj92UfXm0tul6w41iQsW3QXZbRc/TOCDLuMI9B6rjy
efR1ifEVdMOtthvIdHmexe9dmR8iOKpNXYygKVkthcErelTAZ6sxzpxWvZWpNQYMtfrMcpqoPbAg
PSRwE5hKDqeTDofM0lZLrFsk07ANCRS8jIS3bkASxaYFibPKEppy8wZEjIYf1oAud+/aF81SqW7e
54eTnZ/g5OZby+wvbk3Duj4O3aO1reBVUSoPlxBZ+atpzbfl5GmHfN7fd7OX9UVr5cjirESHopRh
y82P2qeEXYx+uNRg7KxtQ0tRNQsm5EI+GotZmgu8Xuc1h9+VabLKXjnGqvd/DLG7Z6cnlue9cuRh
Za0PAfYcypqsVlDexPed/tePt7cfW1HvPP2m/7C/XR+CyNNW3cLg/DARSeupq/7NIR8nBnm6ZAQ3
CuP9JsMYeAF383GJrbK8VelxGZsJ0Cr+0SCsfdy1iVi2fetXZXFcYQcF1A1YFnrJQlPN7YDW73fL
b7Qulg2upP1qnLMsylJLladJtOb+bsGP3fD9xM4cdtC4qxAvFxEp+x7iB8CcFTvbubMptrYeRK77
t/0+8zXvrL7iv2zkfq8HIhlSIHzyjnwgH41R5OfAAOugUVtlqacStKyu8yyZswrZ4asLPpaeOVYN
ln+nCMvaV42uv9bwNdNlJKciz1FP6kPV+qiq2eFY/9Sa50Bwfgzl2SRod9DNoACIeOWPFW0oWY/r
6yWafdqGajDGF/kciapi/qpLX/ersaJDNH+54uEaXZygKrr+x8OwL4L3wTBzEEx6hjN8cC2ScAbf
O3x5VDrvC4DLCE5aacBSsfV/oZPBrasO//8/1BFmjA==
"""
_CSS = """
eNqtVt2O4jYUvucpTnfUCqaYISH8TFClZmazD9Db1aoyiRPcSezINgvT1bzPzn3fgBfrcUIgYdOB
botEwPb5/c75Tnx3CxFVhunfY1ZIo0eR1uAf9iBmoJ+FWe+/agbv96/F/i+j4ScIRUpTljOBq742
zxlDUV1rfZDRRkMY/jaA27veKIpJqniGMl8g5rrI6LMPuBMvyycxLMc9w0gks00utA+KFYyavjeE
nIuc7vrjITiJGgxQgxY+OLNit4ScqpQLspLGyNwH17ObL71fcxZzCn3UI1semzXKu4txsRug/1Yw
b3t3O7y/dNufeaX5K+2jrcpSQ3j0VHDCmEItmvFUEI56KBshxMyKl8KG7Yw1nGRsh3aWNsA6hnEt
tBG8EpLCkC3j6dr4MB3juSxoxA2CP5ovwdoiRlGhE6kQPiEFW0LGDPoj2kqKtGHVBnW0qvmfDP07
FnBMSyofbuaPi2DxeKyKkVinskzbNcZTWmTWy1bRom30Z2g6aOq7VUVPxysUqB06gRu6mEgrz7nN
s9z5TBWn+Cs2OVM88sHQ1Sajym7o2qpmxdElJlsFfIJpWstRIRjdHJAneq24eGqAo6SI8fBQiWnZ
iOsa+XK1kipGXBWN+Ubbcvy4PHHBGl121/2PjTY8ecbmwbUw5w1hHRMuzMm57cST82rV5XxFo6dU
yY2IEcokSf7fcLDa4qxZyki+rdVLb23y7GNMDSVmjSPll3da5ivF3n1qtUVd9fsgWATTa/Wa/RLO
wscwuKzZwLQFkhO62HFv638BQtBEwbXBnG8mE2/ilS57d7fwWE1HzXEgMDtkE9s2q4yKCJC0Q9BI
Roj3rylWav8KgkPGNVP4tx/JPGeQnWZsPV1vqjWppjcppzXDYT0q94cXzqsnoRlTdmb0oJ3yh/ID
P2DEUhlk09JKlN2EFS12oGXGY4R2Ei7CeaccyVhirhG2tKKx3FoaWmnkPqh0RfsOvgam90PwcCCP
xt6gpfnyzwkeJirh2KwduU08b+oFTWPHTgnuw8lD2Dpqxmcn5XcFMapxbkfyMB9741lnJN8W4M32
u9QM36t5oU0c13lwzvEqi1/n4c6QCcG/QfSuvpdUrKBK8f1XxQiOKFHB00mL9tXjUlYxuZIlB0F/
LT/bd/RlnjTOCc/xrtSRZDeVZuFDGHRhaYl0vNCgwiUCTWoCuTMkD34n95ZAs6sJdJa7v2J4U2BD
uFqBJqa80RzfLOcQ/IdmPrrpaMdyUL/ZjuHkveee4fA3bTu5rg==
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
