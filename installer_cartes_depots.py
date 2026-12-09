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
EMPREINTE = "bd50506dbec96df42969ea7ac6d71b93c9ba5ca0c19bad37172d93026acba263"
_JS = """
eNqVWN1u20YWvvdTnLrZkIolSo5Tt7FsFYmltEVip4i9F4skW4zIkTwJRbKcoWIjNdB32BfYq8V6
97bAXuxd/CZ9kv3ODClREl1kDdjmzJw5/7/TfUB7j34KRW6k/imSWWp08E7TAbktiiTpq8Rc3P5T
Sxre3mS3vxlN92mUTMVUzmSClShokuYzYQDNK5Pj3+1NmItEk/8sDQtNo9Gr33/9RyvYIqIXOH5U
EfCHp6/aNMTvcX57I5IQe1qoROr6jkxIp8VkkvOyhe/EkJhMVHhxe+OOze2/jGR2Y8+RblPE9GMI
YK5iyYQ//ZveZ6ojZU6f/gsZM6GNigGhwtvfEtmmWI1lHN/etGkuYlnklOUqCVWGBfkyCdMi1zRR
CdPJbm9ylUay1aasUMyDO56lV2AnLGYFI2Ky569ekjSsEYjM2hoX0VSawCoCAimZQNxKIbd/x14i
AQY1Gii4lEOA3SnYCIUTugUBwCyri7Vh0uKdpZ/LWRYrqZlyJnJWQCjisIjpQoyVKWTcZm74YpIW
c4eipJ3LMM0U02TpdakFeAHMTz8XXgl8IZIpgAJ60N3yJ0USGpUm5LfoI4h6hWaV5yo0Xh/rOXg4
fvLqfHRGR/SauaKPlB2QFyW5Z1WObzgBvlWYJhKr7KLzQYCU8ei6Xb9Ru7AGn6np9KozFsn7tTuh
XtxZd7BVDBAq6oSpSvQGhkkDihWPXOc9T1Qy7YQqD2M+gxah3gMyeSHpGqjf9rfwd6G5e76KoDyo
3xQ5nAsRw5EVwElGsQ2yp1c/RAzUx3Xc7D5gX97bp28ef037j/eesz/7z0+eDFvUGcAFEyNgRPAY
qfxCzDT1KSnimLSiuYLzwnA1+rHK5XPfXBpnQSI1If8Luy5Z4st9e8TmNLDkGSycTO2lIJdZLELp
d1+/0W+KXk/03hQPew8nb7vTNnleDeD9va5a3fLaUJAXeK1+jTL98gsTOToi7/df/+bVlh3vDp4S
8AR31/JZnArjmxJfCav0qTj1kxZ96/RwAPgHtNvr9fpU+4Fea9EQeWmupvCUMtXYWMQ+69lp8HrF
jBz/xp/XlTi3XFuSkMGtiiSSyCEyWkhihVyKIiDKiTAXgRhroGuTxsacDqkH9qEBcO+V4AvaE/8S
Ca/mRJeBSV+kiHxZWsqb5J1nHDUfaaYSNStmz3JhLw8hpNEHFLVpJi4bT+jaul4llqDBEe3KxwsJ
NO2ABUFd3m3Tbgtrj04ir79+Z7/xzj6CxJ1/Axl7kLBCsYlhrxHDXpt67spzb8X0JRAf9zdMZvLU
zyqDse4jqPqenzGiTpQmhakckw91htOI7t+nKPi5kPnVmYxlaNLc93QmkhUf1tnnOarOAiMvzTFC
lkN+IyxqOCsnbkBcbnzkjA3fbrMvcuo+AM+BrX9BmMZpzl7oIb/1G5w3QdIukAn8uj7myFisEW+u
5IeOaxBW5GQAIAWEi5oSpmO7Bqkl4hXHX+Ac+b4jJ5m35H8iYi1tKrShx5VN5jYCXVXUNI7T0DYh
G8XRXyt4mp0XZVglc6XVOOYCaWOU6PWCdJuzuf16G6BlGYFgrX7ZJLzlMgHLbmla6XEShHGqUZB9
L8hTDuGocxlXmnDwzCzA3TU4if0IYGsYtszjFTirjsE5YPk/sAutXyhtAhFF0GXUcSoABQfgjBgp
Df+4AhUvQb3xqqBEeG4t07NCB8aeWtWRMJfCyJIFGELNK8YtqCN+KmZ8ydPSqqODIxSvOpji4Fgz
sz1ZhYJ98u/PT14w8CFokUV/tI3iHMFyHVsptweHqjrILghVM1bTC8N1E0ddhV9cHXi0U2qsEZWl
uD3YpQ6d/eX0/PvR2YiGox9fnp/RfTHL+jQ6/e7Jd6OT0en5WYlw6W4wSzFDE5caYe3Pqb1EfEny
ErYQ3N3WWkpOSyA1Oj1++edXZxUlFNyH2EV72+aPAe1xgxUGlfs9yXNxFWSgk5qrTFaOFyA3xz7C
ZzWVPMGmF6wYgYIVeT1UhKXTjpc+a50qiIQRGt1lGJ0WsyrUKr9bO2YT7XrLw1omwtG4MTN1//pG
P/DfRDst/O/gt1tnZ9ampFaFfBAZy5wr706V0jvEbls64IrjTnPbjX+W5zrYRp9cpJ4VyBUnR3y5
7VWYuu+6njWYiayWIsKltqvaXfdLywd8FoCBa/q4YrtE0HEbrnpbTWyTinAn6vCNMLBFZ7vm8mtO
X44uqxDNMC7GNhnZZGE1DB0j9nJ52hCJG0QhATuKXOfsDt7QSVtIUMKndYlDLp81dEWiGN2n/9Do
2Y+HXT5tZOMOCiiCTbrlxL9NNqSOtkfN09z2AL3YZ5ACZiQszmOjk2M6HDeSm4UluvHg/0CJUhx3
3Ii4PeDZsRk7WpcF9nW8jHlNpVpmrNBSmfeHMjaij84JhII7KEQM84cSeJub3mbirhKvi/fgHWYs
3/PqgZ+hhiuU/iPayIfrybDefJTXON/wPYxucO+nEglW+jZVtivMqKIbEC7m6yCulko0JU0YK3g+
mKhcm+MLFUdNmEva7kI1s1GVUTYbj1pWmYl3WNa7inTM7X8iP9BJ4SrVyzFozZFVV0bv6uoitXLj
wz7IXU/V/Tibui/b3Tb1QXrJjmNBxrYLcn6hF+idEWTcYh6D1HHl8/vCR7wRQDfcz7ipt82PBjxU
yHyIAlRt6mIMTclqKQxGlXGBVF7Nygta9XpRy74MtdnLOk3UulhIDwncmFvJ4XTS4kZtbate9mrd
P1TZhAQKXkfCW3cgiWLTgMRZZQ1NuXkHIkbD0wugy917tm1cy3er97k7tUMqTu6+tc7+8tYsrOtj
6CaDpqxRRakcriGy8lcj8bfleH9APu8P3IC7s6xPjizOSnTo2jJsuSG9+Smmjfka71U3eNvTtmug
qHpwI7TvfDQR8zQXGBGqDs0272myyV75VlAvogxxeGRHVMvzUTlXWlnrk9aRQ1mT1QrKm/j+svfV
4/39x1bUL59+3XvU269PmvK8Ubcw+OpDCce9PF/TsXtO4P1VfvBoULWDVapbv2oC1M4/ejlofh/Y
RVzaQv6nMs1v0EYr5ybSzWiN5EzkOdJZ/eGkPo6uNrFWPVrzrAfd4+GN+UZH+wNkyMH9xoNkE0qe
SXd2SjQD2sfTAZ7qRL5AoiqXu27TV73q6cAhWnSnaE6jqzMkZekepzDQR1AYXHcBgmluNMcHp0KJ
5tL3hi9PSn2/ALiMoNdKA5aKLT9LnfS3rlv893/5NS5q
"""
_CSS = """
eNqtVdtS2zAQfc9XbGHaSWgUYse5kExnalLzAX3tdDqKLTsqtuSR5CaU4X/Ke/8gP9aVjYkNKVCm
eUiQdPbs7tkLpycQUmWY/haxXBo9CLWG+d0dRAz0lTDr3S/N4NPuNt/9NhreQSASmrCMCTx1tblK
GUJ1bXUhw0JDEHzuwclpZxBGJFE8Rcw1RFznKb2aA95Ei/KbGJbhnWEklGmRCT0HxXJGTdfrQ8ZF
RrfdYR+cWPV6aEHzOTiTfLuAjKqEC7KSxshsDq5nL286HzMWcQpdtCMbHpk14t3ZMN/20H8rmKe9
uwe83xzmn3gl/Qv5katiaoAHlzknjCm0oilPBOFoh9gQJWYWXoIN2xpLHKdsizwLG2Adw7AGFYJX
ICkM2TCerM0cxkN8lzkNuUHxB9MFWC5iFBU6lgrlE1KwBaTMoD+iLVIkDVYb1D2r5j8Z+nes4JiW
VHM4ni5n/mx5XxUjsU5lmTZrjKdkZNbLRtG8Tfoemg6a9m5V0f3zCgG1Q8d3AxcTaeU5tXmWNz+o
4hR/RZExxcM5GLoqUqrsha5ZNcvvXWKyVcB7mcY1jgrBaHGnPNFrxcVlQxwlRYSPd5UYl424rpUv
TyupItRV0YgX2pbj7WI/C5Z0cbju3wtteHyFzYNnYR42hHVMuDB757YT986r0yHnKxpeJkoWIkIp
4zj+v+FgtcWDZikjeVyrm87aZOmXiBpKzBpXyocjLbOVYkdfW21RV/3M92f++KV2zX4JJsEy8J+3
bGjaEskJXOy4p+2vgRCkyLk2mPPxaOSNvNJl5/QEltV21BwXArNLNrZts0qpCAGHtg8ahxGi3W2C
ldrdguCQcs0U/tkNZZYxSPc7tt6ux9WZVNublNua4bIelPf9Z96rb0JTpuzO6EA75YvyA28wYqkM
TtPCIspuwormW9Ay5RFKOwpmwfQgjqQsNi8B27GikdzYMbRonH1QyYp2Hfw3MD7rg4cLeTD0ei3L
m78neLdRCcdmPZDbyPPGnt8ku+8U/ywYnQetp2Z8dlO+KohBrXM7kvPp0BtODkbyuABPtt9zzfBa
y2faxHGdc+ehXmXx6zzcCU6C/y+K/gE/H+J+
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
