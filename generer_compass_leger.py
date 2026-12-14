# -*- coding: utf-8 -*-
"""
generer_compass_leger.py (v3.29 : reprend toutes les nouveautés installées dans COMPASS : stories des nouveautés et des TRO (icône en bas à droite), rapport de performance avec classements UC / agence, carte TRO forfait CLIPRO, bouton « Zoom forfaits » ; les téléchargements de données détaillées et la photo de profil restent réservés à COMPASS en ligne ; fichier banque : --national ; v3.28 : date « Au … » des écrans hebdo identique à COMPASS, téléchargement Focus hebdo packs seulement (pas Focus EER ni QS), attrition EER par vue, TRO anciens forfaits CLIPRO, staffing des agences sur la carte réseau, Focus EER Global / agence / digital, TRO forfaits CLIPRI / CLIPRO, EER Digital, synthèse Bancassurance) — COMPASS léger : le MÊME COMPASS (même interface, mêmes écrans) en un fichier HTML autonome par DRPP.

À placer à la racine du projet (à côté de app.py, index.html et exporter_html.py), puis :

    py generer_compass_leger.py --lister           -> liste les DR / DRPP et s'arrête
    py generer_compass_leger.py --test             -> une seule DRPP (la 1ère), pour vérifier
    py generer_compass_leger.py                    -> un fichier par DRPP (toutes)
    py generer_compass_leger.py --drpp "NOM DRPP"  -> uniquement cette DRPP (répétable)
    py generer_compass_leger.py --par dr           -> un fichier par Délégation Régionale
    py generer_compass_leger.py --national         -> un seul fichier avec tout le périmètre
    py generer_compass_leger.py --sortie "D:\\COMPASS_leger"
    py generer_compass_leger.py --deposer-drpp     -> dépose en plus chaque fichier dans le dossier de sa DRPP (par défaut : non)

Le fichier reprend index.html (interface réelle de COMPASS : thème, logo, menu, filtres, graphiques) et remplace
l'API Flask par un petit moteur de calcul embarqué : il ne contient que les données agrégées de la DRPP.
Écrans conservés : Accueil, Dépôts & Engagements, Objectifs commerciaux, Focus Forfaits. Aucun serveur, aucun mot de passe.
Ce script ne modifie AUCUN fichier du projet.
"""
import argparse
import datetime
import hashlib
import json
import math
import os
import re
import sys
import time
import unicodedata

BASE = os.path.dirname(os.path.abspath(__file__))

SHIM = r'''(function () {
  'use strict';
  var erreursPage = [];
  window.addEventListener('error', function (e) {
    erreursPage.push((e.message || 'erreur') + ' [' + String(e.filename || '').split('/').pop() + ':' + (e.lineno || '?') + ':' + (e.colno || '?') + ']');
    try { console.warn('COMPASS léger - erreur de script : ' + erreursPage[erreursPage.length - 1]); } catch (x) {}
  });
  window.addEventListener('unhandledrejection', function (e) { try { console.warn('COMPASS léger - promesse rejetée :', e.reason); } catch (x) {} });
  function ok(code) { try { new Function(code); return null; } catch (x) { return x; } }
  function incomplet(x) { return x instanceof SyntaxError && /end of input|Unterminated|Unexpected end/i.test(x.message); }
  function diagSyntaxe() {
    var res = [], sc = document.scripts;
    for (var i = 0; i < sc.length; i++) {
      var el = sc[i], c = el.textContent;
      if (el.src || /json|template|module/i.test(el.type || '') || el.id === 'compass-leger-shim' || c.length < 30) continue;
      var x = ok(c);
      if (!(x instanceof SyntaxError)) continue;
      var L = c.split('\n'), lo = 1, hi = L.length;
      while (lo < hi) {
        var mid = (lo + hi) >> 1, e2 = ok(L.slice(0, mid).join('\n'));
        if (e2 instanceof SyntaxError && !incomplet(e2)) hi = mid; else lo = mid + 1;
      }
      var ligne = L[lo - 1] || '';
      res.push('\n--- script #' + i + ' (' + L.length + ' lignes) : ' + x.message + '\n    début : ' + c.trim().slice(0, 70).replace(/\s+/g, ' ') +
        '\n    ligne ' + lo + ' du script : ' + ligne.slice(0, 220));
    }
    window.__diagSyntaxe = res.length ? res.join('') : '\n(aucun script en ligne fautif trouvé)';
  }

  var D = JSON.parse(document.getElementById('compass-leger-donnees').textContent);
  var M = D.meta;
  var SN = (D.snap && D.snap.e) ? D.snap : null;
  var ORG = ['dr', 'drpp', 'uc', 'agence'], IGN = { _: 1, t: 1, ts: 1, nocache: 1, cache: 1, v: 1 };
  function cleSnap(d) {
    d = Object.assign({}, d);
    for (var n = 3; n >= 0; n--) if (d[ORG[n]] !== undefined) { for (var j = 0; j < n; j++) delete d[ORG[j]]; break; }
    return JSON.stringify(Object.keys(d).sort().map(function (k) { return [k, d[k]]; }));
  }
  function niveauOrg(d) { for (var n = 3; n >= 0; n--) if (d[ORG[n]] !== undefined) return ORG[n]; return null; }
  /* réponses pré-calculées par COMPASS pour chaque filtre (organisation x marché x mois x semaine) */
  function chercher(chemin, d0) {
    var E = SN.e[chemin]; if (!E) return null;
    var d = {}; Object.keys(d0).forEach(function (k) { if (!IGN[k]) d[k] = d0[k]; });
    if (!niveauOrg(d) && SN.d.niveau) d[SN.d.niveau] = SN.d.valeur;
    var essais = [d], ind = (SN.i && SN.i[chemin]) || [];
    if (SN.d.mois) { var a = Object.assign({}, d); a.mois = SN.d.mois; essais.push(a); }
    if (SN.d.semaine) { var s = Object.assign({}, d); s.semaine = SN.d.semaine; essais.push(s); }
    if (SN.d.mois && SN.d.semaine) { var ms = Object.assign({}, d); ms.mois = SN.d.mois; ms.semaine = SN.d.semaine; essais.push(ms); }
    if (ind.length) essais.slice().forEach(function (x) { var y = Object.assign({}, x); ind.forEach(function (k) { delete y[k]; }); essais.push(y); });
    for (var i = 0; i < essais.length; i++) { var r = E[cleSnap(essais[i])]; if (r !== undefined) return r; }
    return null;
  }
  var K12 = (M.anneeN1) + '-12', KN1 = (M.anneeN1) + '-6', KN = (M.anneeN) + '-6';

  function nfc(s) { return String(s == null ? '' : s).normalize('NFC').trim(); }
  function r1(x) { return Math.round(x * 10) / 10; }
  function cap(s) { s = String(s); return s.charAt(0).toUpperCase() + s.slice(1).toLowerCase(); }

  /* ---------- contexte de filtre d'une requête ---------- */
  function ctx(q) {
    var mask = new Uint8Array(D.ag.length);
    D.ag.forEach(function (a, i) {
      mask[i] = ((!q.dr || nfc(a[0]) === nfc(q.dr)) && (!q.drpp || nfc(a[1]) === nfc(q.drpp)) &&
        (!q.uc || nfc(a[2]) === nfc(q.uc)) && (!q.agence || nfc(a[3]) === nfc(q.agence))) ? 1 : 0;
    });
    var mk = '', k = -1;
    if (q.marche === '__FLAG_TPE__') mk = 'tp';
    else if (q.marche === '__FLAG_PL__') mk = 'pl';
    else if (q.marche) {
      mk = 'x';
      for (var i = 0; i < D.mk.length; i++) if (nfc(D.mk[i]) === nfc(q.marche)) { k = i; break; }
      if (k < 0) mk = 'none';
    }
    return { mask: mask, mk: mk, k: k };
  }
  function each(c, d, fn) {
    var n = d.ag.length;
    for (var i = 0; i < n; i++) {
      if (!c.mask[d.ag[i]]) continue;
      if (c.mk === 'none') continue;
      if (c.mk === 'tp') { if (d.hs && d.tp[i] !== 1) continue; }
      else if (c.mk === 'pl') { if (d.hp) { if (d.pl[i] !== 1) continue; } else if (d.hm && !(d.mk[i] >= 0 && D.mkpl[d.mk[i]])) continue; }
      else if (c.mk === 'x') { if (d.hm && d.mk[i] !== c.k) continue; }
      fn(i);
    }
  }
  function add(o, k, v) { o[k] = (o[k] || 0) + v; }
  function moisNum(q) {
    if (q.mois) { var n = M.moisNum[nfc(q.mois)]; if (n) return n; var f = parseInt(q.mois, 10); if (f >= 1 && f <= 12) return f; }
    return M.mois;
  }
  function semaineQ(q) {
    var s = parseInt(q.semaine, 10);
    return (s > 0) ? s : M.semaine;
  }

  /* ---------- Dépôts & Engagements ---------- */
  function encours(q) {
    var c = ctx(q), m = moisNum(q), e12 = {}, c12 = {}, n1 = {}, cn1 = {}, n = {}, cn = {}, bud = {}, pres = {};
    function mark(k, i) { pres[k] = pres[k] || {}; pres[k][i] = 1; }
    each(c, D.dep12, function (i) { var r = D.dep12.rub[i]; add(e12, r, D.dep12.efp[i]); add(c12, r, D.dep12.emc[i]); });
    each(c, D.depn1, function (i) { if (D.depn1.mois[i] !== m) return; var r = D.depn1.rub[i]; add(n1, r, D.depn1.efp[i]); add(cn1, r, D.depn1.emc[i]); });
    each(c, D.depn, function (i) { if (D.depn.mois[i] !== m) return; var r = D.depn.rub[i]; add(n, r, D.depn.efp[i]); add(cn, r, D.depn.emc[i]); });
    each(c, D.budd, function (i) { add(bud, D.budd.rub[i], D.budd.bud[i]); });
    var deps = [], engs = [];
    D.rub.forEach(function (R, k) {
      if (!(k in e12 || k in n1 || k in n)) return;
      var efp12 = e12[k] || 0, efpn = n[k] || 0, emcn = cn[k] || 0, emc12 = c12[k] || 0;
      var ba = bud[k] || 0;
      var bp = efp12 + (ba - efp12) * m / 12;
      var o = {};
      o['Rubrique'] = R.n;
      o['EMC_' + K12] = emc12; o['EFP_' + K12] = efp12;
      o['EMC_' + KN1] = cn1[k] || 0; o['EFP_' + KN1] = n1[k] || 0;
      o['EMC_' + KN] = emcn; o['EFP_' + KN] = efpn;
      o['EVOL_EFP_%'] = efp12 ? r1((efpn - efp12) / efp12 * 100) : 0;
      o['EVOL_EMC_%'] = emc12 ? r1((emcn - emc12) / emc12 * 100) : 0;
      o['TYPE RUBRIQUE'] = R.t;
      o['BUDGET_ANNUEL'] = ba; o['BUDGET_PRORATE'] = bp;
      o['TRO'] = bp ? r1(efpn / bp * 100) : 0;
      o['DELTA_BUD'] = (efpn - bp) * (R.i ? -1 : 1);
      (R.c === 'D' ? deps : engs).push(o);
    });
    function totaux(list) {
      var out = {};
      list.forEach(function (o) {
        var t = o['TYPE RUBRIQUE'], g = out[t] || (out[t] = { EMC: 0, EFP: 0, BUDGET_PRORATE: 0, DELTA_BUD: 0 });
        g.EMC += o['EMC_' + KN]; g.EFP += o['EFP_' + KN]; g.BUDGET_PRORATE += o.BUDGET_PRORATE; g.DELTA_BUD += o.DELTA_BUD;
      });
      Object.keys(out).forEach(function (t) {
        var g = out[t]; g.TRO = g.BUDGET_PRORATE ? r1(g.EFP / g.BUDGET_PRORATE * 100) : 0; g.RESTE_TRO = r1(100 - g.TRO);
      });
      return out;
    }
    return { depots: deps, engagements: engs, totaux_depots: totaux(deps), totaux_engagements: totaux(engs) };
  }

  function tendancesHebdo(q) {
    var c = ctx(q), base = {}, bud = {}, w = {};
    each(c, D.dep12, function (i) { add(base, D.rub[D.dep12.rub[i]].t || 'Autres', D.dep12.efp[i]); });
    each(c, D.budd, function (i) { add(bud, D.rub[D.budd.rub[i]].t || 'Autres', D.budd.bud[i]); });
    each(c, D.deps, function (i) {
      var t = D.typ[D.deps.typ[i]].t || 'Autres'; w[t] = w[t] || {}; add(w[t], D.deps.sem[i], D.deps.efp[i]);
    });
    var res = {};
    Object.keys(w).forEach(function (t) {
      var sems = Object.keys(w[t]).map(Number).sort(function (a, b) { return a - b; });
      var b0 = base[t] || 0, ba = bud[t] || 0;
      res[t] = { semaines: sems, encours: sems.map(function (s) { return w[t][s]; }), budget: sems.map(function (s) { return b0 + (ba - b0) * s / 52; }) };
    });
    return res;
  }

  /* ---------- Objectifs commerciaux ---------- */
  var IND = M.indicateurs, MEN = M.mensuels;
  function ocp(q) {
    var c = ctx(q), sem = semaineQ(q), P = D.prod;
    var cn = {}, cn1 = {}, hb = {}, bn = {}, bn1 = {}, cmN = {}, cmN1 = {}, leas = [];
    var m_sem = Math.min(12, Math.max(1, Math.ceil(sem * 12 / 52)));
    each(c, D.reaN, function (i) {
      var p = P[D.reaN.prod[i]], s = D.reaN.sem[i], v = D.reaN.v[i];
      if (s > 0 && s <= sem) add(cn, p, v);
      if (s === sem) add(hb, p, v);
      if (MEN.indexOf(p) >= 0) { var mo = D.reaN.mois[i]; if (mo > 0 && mo <= m_sem) leas.push(mo); }
    });
    var moisRef = leas.length ? Math.max.apply(null, leas) : m_sem;
    each(c, D.reaN, function (i) { var p = P[D.reaN.prod[i]]; if (MEN.indexOf(p) >= 0) { var mo = D.reaN.mois[i]; if (mo > 0 && mo <= moisRef) add(cmN, p, D.reaN.v[i]); } });
    each(c, D.reaN1, function (i) {
      var p = P[D.reaN1.prod[i]], s = D.reaN1.sem[i], v = D.reaN1.v[i];
      if (s > 0 && s <= sem) add(cn1, p, v);
      if (MEN.indexOf(p) >= 0) { var mo = D.reaN1.mois[i]; if (mo > 0 && mo <= moisRef) add(cmN1, p, v); }
    });
    each(c, D.budN, function (i) { add(bn, P[D.budN.prod[i]], D.budN.v[i]); });
    each(c, D.budN1, function (i) { add(bn1, P[D.budN1.prod[i]], D.budN1.v[i]); });
    var lignes = [];
    IND.forEach(function (ind) {
      var men = MEN.indexOf(ind) >= 0;
      var rn = (men ? cmN : cn)[ind] || 0, rn1 = (men ? cmN1 : cn1)[ind] || 0, h = hb[ind] || 0, b = bn[ind] || 0, b1 = bn1[ind] || 0;
      var den = men ? 12 : 52, per = men ? moisRef : sem, bp = b * per / den, bp1 = b1 * per / den;
      var rest = 52 - sem, trend = (!men) ? (rest > 0 ? (b - rn) / rest : 0) : null;
      var L = {
        indicateur: ind, objectif_annuel: b, realisations_cumulees: rn, realisations_cumulees_n1: rn1,
        trend_hebdo: trend, tro: bp ? r1(rn / bp * 100) : 0, tro_n1: bp1 ? r1(rn1 / bp1 * 100) : 0,
        ecart_cumule: rn - bp, ecart_hebdo: men ? null : h - trend, evolution: rn1 ? r1((rn - rn1) / rn1 * 100) : 0
      };
      if (men) { L.mensuel = true; L.mois_ref = moisRef; }
      lignes.push(L);
    });
    return { semaine: sem, mois_mensuel: moisRef, indicateurs: lignes };
  }
  function ocpTendance(q) {
    var c = ctx(q), sem = semaineQ(q), ind = String(q.indicateur || 'EER').toUpperCase(), w = {}, bud = 0;
    each(c, D.reaN, function (i) { if (D.prod[D.reaN.prod[i]] !== ind) return; var s = D.reaN.sem[i]; if (s > 0) add(w, s, D.reaN.v[i]); });
    each(c, D.budN, function (i) { if (D.prod[D.budN.prod[i]] === ind) bud += D.budN.v[i]; });
    var sems = [], real = [], trend = [], cum = 0;
    for (var s = 1; s <= sem; s++) { sems.push(s); var v = w[s] || 0; real.push(v); cum += v; trend.push(s < 52 ? (bud - cum) / (52 - s) : 0); }
    return { indicateur: ind, semaines: sems, realisations: real, trend: trend };
  }

  /* ---------- Focus Forfaits ---------- */
  function pkv(d, i, vue) { var b = d.b[i], c = d.c[i]; return vue === 'eer' ? c : (vue === 'stock' ? b - c : b); }
  function pkPrep(q) {
    var c = ctx(q), d = D.pk, rows = [];
    each(c, d, function (i) { rows.push(i); });
    return { c: c, rows: rows, d: d };
  }
  function packs(q) {
    var vue = String(q.vue || 'global').toLowerCase(), sem = semaineQ(q), P = pkPrep(q), d = P.d, vg = (vue !== 'eer' && vue !== 'stock');
    if (!P.rows.length) {
      return { vue: vue, semaine: sem, budget_disponible: true, forfaits_global: 0, produits: [], poids: [],
        anciens: { total: 0, produits: [], tendance: {}, repartition: { nouvelle: 0, ancienne: 0 } } };
    }
    var hasSem = P.rows.some(function (i) { return d.sem[i] > 0; });
    var cum = P.rows.filter(function (i) { return !hasSem || (d.sem[i] > 0 && d.sem[i] <= sem); });
    var active = cum.some(function (i) { return d.no[i] !== 3; });
    var nouv = cum.filter(function (i) { return active ? d.no[i] === 1 : true; });
    var tg = 0, par = {};
    nouv.forEach(function (i) { var v = pkv(d, i, vue); tg += v; add(par, D.fam[d.fam[i]], v); });
    var bud = {};
    each(P.c, D.budN, function (i) { add(bud, D.prod[D.budN.prod[i]], D.budN.v[i]); });
    var produits = [], poids = [];
    M.nouveaux.forEach(function (n) {
      var real = par[n] || 0, b = vg ? (bud[n] || 0) : 0, bp = b * sem / 52, rest = 52 - sem;
      produits.push({ produit: cap(n), realisations: real, objectif_annuel: b, tro: bp ? r1(real / bp * 100) : null, objectif_hebdo: (vg && rest > 0) ? (b - real) / rest : null });
      poids.push({ produit: cap(n), poids: tg ? r1(real / tg * 100) : 0 });
    });
    var anc = cum.filter(function (i) { return d.no[i] === 2; }), old = {}, totOld = 0;
    anc.forEach(function (i) { var v = pkv(d, i, vue); totOld += v; add(old, D.fam[d.fam[i]], v); });
    var lst = Object.keys(old).map(function (k) { return { produit: k, valeur: old[k] }; }).filter(function (o) { return o.valeur; })
      .sort(function (a, b) { return b.valeur - a.valeur; });
    var order = Object.keys(old).sort(function (a, b) { return old[b] - old[a]; }).slice(0, 7), tend = {};
    order.forEach(function (p) {
      var w = {}, any = false;
      anc.forEach(function (i) { if (D.fam[d.fam[i]] === p && d.sem[i] > 0) { any = true; add(w, d.sem[i], pkv(d, i, vue)); } });
      if (!any) return;
      var xs = [], vs = [];
      for (var s = 1; s <= sem; s++) { xs.push(s); vs.push(w[s] || 0); }
      tend[p] = { semaines: xs, valeurs: vs };
    });
    var totNew = 0;
    cum.forEach(function (i) { if (d.no[i] !== 2) totNew += pkv(d, i, vue); });
    return { vue: vue, semaine: sem, budget_disponible: vg, forfaits_global: tg, produits: produits, poids: poids,
      anciens: { total: totOld, produits: lst, tendance: tend, repartition: { nouvelle: totNew, ancienne: totOld } } };
  }
  function packsTendance(q) {
    /* niveau du fichier entier (sans UC ni agence) : réponse exacte calculée par COMPASS à la génération */
    if (D.ptref && !q.uc && !q.agence && (!q.dr || !D.ptref.dr || nfc(q.dr) === nfc(D.ptref.dr)) && (!q.drpp || !D.ptref.drpp || nfc(q.drpp) === nfc(D.ptref.drpp)) && !q.semaine) {
      var ex = D.ptref.r[String(q.produit || 'START').toUpperCase() + '|' + String(q.vue || 'global').toLowerCase() + '|' + (q.marche || '')];
      if (ex) return ex;
    }
    var vue = String(q.vue || 'global').toLowerCase(), sem = semaineQ(q), nom = String(q.produit || 'START').toUpperCase(), P = pkPrep(q), d = P.d;
    var vg = (vue !== 'eer' && vue !== 'stock');
    var w = {}, any = false;
    P.rows.forEach(function (i) { if (D.fam[d.fam[i]] === nom && d.sem[i] > 0) { any = true; add(w, d.sem[i], pkv(d, i, vue)); } });
    if (!P.rows.length || !any && !P.rows.some(function (i) { return d.sem[i] > 0; })) return { produit: nom, semaines: [], realisations: [], trend: [] };
    var bud = 0;
    if (vg) each(P.c, D.budN, function (i) { if (D.prod[D.budN.prod[i]] === nom) bud += D.budN.v[i]; });
    var sems = [], real = [], trend = [], cum = 0;
    for (var s = 1; s <= sem; s++) { sems.push(s); var v = w[s] || 0; real.push(v); cum += v; if (vg) trend.push(s < 52 ? (bud - cum) / (52 - s) : 0); }
    return { produit: cap(nom), budget_disponible: vg, semaines: sems, realisations: real, trend: trend };
  }

  /* ---------- filtres ---------- */
  function uniq(a) { var o = {}, r = []; a.forEach(function (x) { if (!o[x]) { o[x] = 1; r.push(x); } }); return r.sort(function (x, y) { return x.localeCompare(y, 'fr'); }); }
  function filtres() {
    return { dr: uniq(D.ag.map(function (a) { return a[0]; })), drpp: uniq(D.ag.map(function (a) { return a[1]; })),
      uc: uniq(D.ag.map(function (a) { return a[2]; })), agence: uniq(D.ag.map(function (a) { return a[3]; })),
      marche: D.mk.slice(), mois: M.moisLabels.slice(), semaine: M.semainesListe.slice(),
      mois_defaut: periode().mois_libelle, mois_defaut_num: M.mois, semaine_defaut: M.semaine };
  }
  function orgFiltres(q) {
    var A = D.ag.filter(function (a) { return (!q.dr || nfc(a[0]) === nfc(q.dr)) && (!q.drpp || nfc(a[1]) === nfc(q.drpp)) && (!q.uc || nfc(a[2]) === nfc(q.uc)); });
    var A2 = A.filter(function (a) { return !q.uc || nfc(a[2]) === nfc(q.uc); });
    return { drpp: uniq(A.map(function (a) { return a[1]; })), uc: uniq(A.map(function (a) { return a[2]; })), agence: uniq(A2.map(function (a) { return a[3]; })) };
  }

  function periode() {
    var lib = null;
    Object.keys(M.moisNum).forEach(function (k) { if (M.moisNum[k] === M.mois) lib = k; });
    return { mois: M.mois, mois_libelle: lib, semaine: M.semaine };
  }

  /* synthèse des objectifs commerciaux : calculée à la génération pour tout le périmètre du fichier (Globale / CLIPRI / CLIPRO) */
  function synthese(q) {
    var T = D.synthese || {}, r = T[q.marche || ''] || T[''];
    if (!r) throw new Error('Synthèse non incluse dans ce fichier.');
    return r;
  }

  /* synthèse bancassurance : calculée à la génération pour tout le périmètre du fichier */
  function syntheseBA() {
    if (!D.syntheseBA) throw new Error('Synthèse Bancassurance non incluse dans ce fichier (régénère la version légère).');
    return D.syntheseBA;
  }

  /* ---------- fetch ---------- */
  var USER = { login: 'leger', nom_complet: M.perimetre, role: 'lecteur', actif: true };
  var ROUTES = {
    '/api/encours-depots': encours, '/api/tendances-hebdo': tendancesHebdo,
    '/api/perf-commerciale': ocp, '/api/tendance-commerciale': ocpTendance,
    '/api/packs': packs, '/api/packs-tendance': packsTendance,
    '/api/filters': filtres, '/api/org-filters': orgFiltres, '/api/periode-courante': periode,
    '/api/synthese-objectifs': synthese,
    '/api/synthese-bancassurance': syntheseBA
  };
  /* ---------- gestionnaires : réponses calculées à la génération (gestionnaire x marché), décompressées à la première demande ---------- */
  var GEST = null;
  function gestDonnees() {
    if (GEST) return GEST;
    GEST = new Promise(function (ok, ko) {
      try {
        if (!D.gest) { ok({ o: [], r: {}, b: [] }); return; }
        if (typeof DecompressionStream !== 'function') throw new Error("Les gestionnaires demandent un navigateur récent (Chrome ou Edge à jour).");
        var bin = atob(D.gest), u = new Uint8Array(bin.length);
        for (var i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i);
        new Response(new Blob([u]).stream().pipeThrough(new DecompressionStream('gzip'))).text().then(function (t) { ok(JSON.parse(t)); }, ko);
      } catch (e) { ko(e); }
    });
    return GEST;
  }
  function gestRepondre(chemin, q) {
    return gestDonnees().then(function (G) {
      if (chemin === '/api/gest/options') {
        var egal = function (a, b) { return !a || nfc(a) === nfc(b); };
        return rep({ gestionnaires: G.o.filter(function (o) { return egal(q.dr, o.dr) && egal(q.drpp, o.drpp) && egal(q.uc, o.uc) && egal(q.agence, o.agence); })
          .map(function (o) { return { code: o.code, nom: o.nom, agence: o.agence }; }) });
      }
      var seg = chemin.replace('/api/gest/compat/', '');
      var x = seg === 'tendance-commerciale' ? String(q.indicateur || 'EER').toUpperCase()
        : (seg === 'packs' || seg === 'packs-anciens-tro') ? String(q.vue || 'global').toLowerCase()
        : seg === 'packs-tendance' ? String(q.produit || 'START').toUpperCase() + ':' + String(q.vue || 'global').toLowerCase() : '';
      var i = G.r[seg + '|' + (q.gest || '') + '|' + (q.marche || '') + '|' + x];
      if (i === undefined) return rep({ error: "Ce gestionnaire n'est pas inclus dans ce fichier pour cette sélection." }, 404);
      return new Response(G.b[i], { status: 200, headers: { 'Content-Type': 'application/json' } });
    }, function (e) { return rep({ error: String(e && e.message || e) }, 500); });
  }

  function rep(obj, statut) { return new Response(JSON.stringify(obj), { status: statut || 200, headers: { 'Content-Type': 'application/json' } }); }
  function repondre(chemin, qs, methode) {
    if (chemin === '/api/me' || chemin === '/api/login') return rep({ user: USER });
    if (chemin === '/api/logout') return rep({ ok: true });
    if (methode !== 'GET') return rep({ ok: true });
    var q = {}; new URLSearchParams(qs).forEach(function (v, k) { v = nfc(v); if (v !== '') q[nfc(k)] = v; });
    if (chemin.indexOf('/api/gest/') === 0) return gestRepondre(chemin, q);
    var mv = /^\/api\/voie-(digital|agence)(\/.*)$/.exec(chemin);
    if (mv) {                                                    /* Focus EER « en digital » / « en agence » : calculés pour le périmètre du fichier */
      var dg = ((mv[1] === 'digital' ? D.eerDigital : D.eerAgence) || {})[mv[2]];
      return dg ? rep(dg) : rep({ error: "Vue EER " + mv[1] + " non incluse dans ce fichier (régénère la version légère)." }, 404);
    }
    if (chemin === '/api/eer-digital' && D.eerDigital && D.eerDigital['/api/eer-digital']) return rep(D.eerDigital['/api/eer-digital']);
    if (chemin === '/api/staffing/export') {                   /* Staffing en Excel : classeur du périmètre du fichier */
      if (!D.staffXlsx) return rep({ error: "Staffing non inclus dans ce fichier (régénère la version légère)." }, 404);
      var sb = atob(D.staffXlsx), so = new Uint8Array(sb.length);
      for (var si = 0; si < sb.length; si++) so[si] = sb.charCodeAt(si);
      return new Response(so, { status: 200, headers: { 'Content-Type': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        'Content-Disposition': 'attachment; filename="Staffing_' + String((D.meta && (D.meta.perimetre || D.meta.nom)) || 'COMPASS').replace(/[^A-Za-z0-9_-]+/g, '_') + '.xlsx"' } });
    }
    if (chemin === '/api/staffing-agence') {                   /* Carte réseau : staffing de l'agence (DIM_GEST) */
      var ka = String(q.agence || '').trim().replace(/\.0$/, ''), ka2 = ka.replace(/^0+/, '') || ka;
      var st = (D.staff || {})[ka2] || (D.staff || {})[ka];
      return rep(st || (D.staff ? { disponible: true, effectif: 0, en_instance: 0, profils: [] } : { disponible: false, motif: 'non inclus dans ce fichier (régénère la version légère)' }));
    }
    if (chemin === '/api/pnb') {
      var cp = document.getElementById('carte-pnb'), sansAg = !!q.agence;
      if (cp) { cp.style.opacity = sansAg ? '.45' : ''; cp.style.filter = sansAg ? 'grayscale(1)' : ''; }
      if (sansAg) return rep({ disponible: false, raison: ' ' });
    }
    var f = ROUTES[chemin];
    if (!f) {
      var r = SN ? chercher(chemin, q) : null;
      if (r) return new Response(SN.b[r[1]], { status: r[0], headers: { 'Content-Type': 'application/json' } });
      return rep({ error: 'Non disponible dans la version légère de COMPASS.' }, 404);
    }
    try { return rep(f(q)); } catch (e) { return rep({ error: String(e && e.message || e) }, 500); }
  }
  var _fetch = window.fetch;
  window.fetch = function (input) {
    var u = typeof input === 'string' ? input : (input && input.url) || String(input), i = u.indexOf('/api/');
    if (i < 0) return _fetch.apply(this, arguments);
    var qi = u.indexOf('?'), chemin = u.slice(i, qi < 0 ? undefined : qi), qs = qi < 0 ? '' : u.slice(qi + 1).split('#')[0];
    var init = arguments[1] || {}, methode = String(init.method || (input && input.method) || 'GET').toUpperCase();
    return Promise.resolve(repondre(chemin, qs, methode));
  };

  /* ---------- menu : on ne garde que les 4 vues de la version légère ---------- */
  var OK = { home: 1, depots: 1, objectifs: 1, forfaits: 1 };
  function masquerVariation() {
    var z = document.querySelectorAll('a, button, .nav-btn, li');
    for (var i = 0; i < z.length; i++) {
      var e = z[i], t = (e.textContent || '').replace(/\s+/g, ' ').trim().toLowerCase();
      var h = (e.getAttribute('href') || '') + ' ' + (e.getAttribute('onclick') || '');
      if ((t.indexOf('variation des d') === 0 && t.length < 40) || /variation/i.test(h)) e.style.display = 'none';
    }
  }
  /* garde-fou : un écran resté sur « Chargement… » ou un graphique vide s'explique par un script de la page qui n'a pas démarré */
  function garde(v) {
    try {
      var zone = document.getElementById('int-contenu');
      if (v === 'intensite' && zone && /Chargement/.test(zone.textContent)) {
        if (typeof window.loadIntensite === 'function') { window.loadIntensite(true); }
        else zone.innerHTML = '<div class="int-vide">Intensité relationnelle : le script de cet écran n\'a pas démarré' + (erreursPage.length ? ' (' + erreursPage[0] + ')' : '') + '.</div>';
      }
      var ch = document.getElementById('chart-tendance-com');
      if (ch && !ch.innerHTML.trim() && typeof window.dessinerCourbe !== 'function')
        ch.innerHTML = '<div style="padding:18px;font-size:12px;opacity:.7">Graphique indisponible : le script de tracé n\'a pas démarré' + (erreursPage.length ? ' (' + erreursPage[0] + ')' : '') + '.</div>';
    } catch (x) {}
  }
  /* « NPS » s'affiche « Note satisf. client » partout dans la page (y compris dans les fenêtres de la carte) */
  var RE_NPS = /\bNPS\b/g, NOM_NPS = 'Note satisf. client';
  function renommerNPS(racine) {
    try {
      if (!racine) return;
      if (racine.nodeType === 3) { if (RE_NPS.test(racine.nodeValue)) { RE_NPS.lastIndex = 0; racine.nodeValue = racine.nodeValue.replace(RE_NPS, NOM_NPS); } RE_NPS.lastIndex = 0; return; }
      if (racine.nodeType !== 1) return;
      var tg = racine.tagName;
      if (tg === 'SCRIPT' || tg === 'STYLE' || tg === 'TEXTAREA') return;
      var w = document.createTreeWalker(racine, NodeFilter.SHOW_TEXT, null, false), n, lot = [];
      while ((n = w.nextNode())) { if (/\bNPS\b/.test(n.nodeValue) && n.parentNode && !/^(SCRIPT|STYLE|TEXTAREA)$/.test(n.parentNode.tagName)) lot.push(n); }
      lot.forEach(function (t) { t.nodeValue = t.nodeValue.replace(RE_NPS, NOM_NPS); });
      RE_NPS.lastIndex = 0;
    } catch (x) {}
  }
  function surveillerNPS() {
    renommerNPS(document.body);
    try {
      new MutationObserver(function (muts) {
        for (var i = 0; i < muts.length; i++) {
          var mu = muts[i];
          if (mu.type === 'characterData') { renommerNPS(mu.target); masquerAvertissements(mu.target.parentNode); }
          else for (var j = 0; j < mu.addedNodes.length; j++) { renommerNPS(mu.addedNodes[j]); masquerAvertissements(mu.addedNodes[j]); }
        }
      }).observe(document.body, { childList: true, subtree: true, characterData: true });
    } catch (x) {}
  }
  /* « Au jj/mm/aaaa » sous le badge de semaine (en-tête) */
  var RE_BADGE = /^(semaine\s*\d+\s*\d{4}|(janvier|f[ée]vrier|mars|avril|mai|juin|juillet|ao[uû]t|septembre|octobre|novembre|d[ée]cembre)\s*\d{4})$/i;
  /* date « Au jj/mm » de la semaine affichée dans le badge (chaque écran peut avoir sa semaine : ex. Intensité S46) */
  function dateDuBadge(txt) {
    var m = /semaine\s*(\d+)\s*(\d{4})/i.exec(txt || '');
    if (m && typeof M.decalSem === 'number') {
      var w = +m[1], y = +m[2], j4 = new Date(Date.UTC(y, 0, 4)), dow = (j4.getUTCDay() + 6) % 7;
      var d = new Date(j4.getTime() + ((w - 1) * 7 - dow + 6 + M.decalSem) * 864e5);
      return ('0' + d.getUTCDate()).slice(-2) + '/' + ('0' + (d.getUTCMonth() + 1)).slice(-2);
    }
    return String(M.dateSemaine || M.dateDonnees).slice(0, 5);
  }
  function poserDate() {
    try {
      var z = document.querySelectorAll('span,div,small,b'), badge = null;
      for (var i = 0; i < z.length && !badge; i++) {
        var e = z[i];
        if (e.id === 'leger-date') continue;
        var propre = '';
        for (var k = 0; k < e.childNodes.length; k++) if (e.childNodes[k].nodeType === 3) propre += e.childNodes[k].textContent;
        propre = propre.trim();
        var autres = 0;
        for (var j = 0; j < e.children.length; j++) if (e.children[j].id !== 'leger-date') autres++;
        if (autres === 0 && propre && RE_BADGE.test(propre)) badge = { el: e, txt: propre };
      }
      var ex = document.getElementById('leger-date');
      if (!badge) { if (ex && ex.parentNode) ex.parentNode.removeChild(ex); return; }
      var hebdo = /^semaine/i.test(badge.txt);
      if (!hebdo) { if (ex && ex.parentNode) ex.parentNode.removeChild(ex); return; }
      var texte = ' \u00b7 Au ' + dateDuBadge(badge.txt);
      if (ex && ex.parentNode === badge.el) { if (ex.textContent !== texte) ex.textContent = texte; return; }
      if (ex && ex.parentNode) ex.parentNode.removeChild(ex);
      var d = document.createElement('span');
      d.id = 'leger-date';
      d.textContent = texte;
      d.style.cssText = 'white-space:nowrap;font-weight:500;text-transform:none;letter-spacing:0;opacity:.85';
      badge.el.appendChild(d);
    } catch (x) {}
  }
  /* messages d'avertissement techniques : masqués (les utilisateurs n'ont pas à les voir) */
  var RE_AVERT = /voir le terminal|v[ée]rifie (les )?feuilles|toutes les valeurs sont [àa] 0|colonnes? introuvables?|non disponible dans la version l[ée]g[èe]re|ligne \[[A-Z]{1,4}\]/i;
  var RE_ERR = /^\s*Erreur (de chargement|d.affichage)/i;
  function masquerAvertissements(racine) {
    try {
      if (!racine || racine.nodeType !== 1) return;
      var txt = racine.textContent || '';
      if (!RE_AVERT.test(txt) && !/Erreur (de chargement|d.affichage)/i.test(txt)) return;
      var z = racine.querySelectorAll('div,p,span,small,li,td'), lot = [racine];
      for (var i = 0; i < z.length; i++) lot.push(z[i]);
      lot.forEach(function (e) {
        var t = e.textContent || '';
        if (t.length > 600 || e.id === 'leger-date' || e.dataset.lAvert) return;
        var fils = false;
        for (var k = 0; k < e.children.length && !fils; k++) { var tc = e.children[k].textContent || ''; if (RE_AVERT.test(tc) || RE_ERR.test(tc)) fils = true; }
        if (fils) return;
        if (RE_AVERT.test(t)) { e.dataset.lAvert = '1'; e.style.display = 'none'; }
        else if (RE_ERR.test(t) && e.children.length === 0) { e.dataset.lAvert = '1'; e.textContent = 'Données non disponibles pour ce périmètre.'; }
      });
    } catch (x) {}
  }
  function griserMultiperf() {
    masquerVariation();
    var z = document.querySelectorAll('[data-target="multiperf"], [onclick*="switchView(\'multiperf\')"]');
    for (var i = 0; i < z.length; i++) {
      var e = z[i];
      if (e.getAttribute('data-grise')) continue;
      e.setAttribute('data-grise', '1');
      e.style.opacity = '.35'; e.style.pointerEvents = 'none'; e.style.filter = 'grayscale(1)'; e.style.cursor = 'not-allowed';
      e.title = 'Multiperf : indisponible dans la version légère (calcul réalisé par le serveur COMPASS)';
      e.setAttribute('aria-disabled', 'true');
    }
  }
  function epurer() {
    griserMultiperf();
    if (SN) return;
    var b = document.querySelectorAll('.nav-btn[data-target]');
    for (var i = 0; i < b.length; i++) if (!OK[b[i].getAttribute('data-target')]) b[i].style.display = 'none';
    var z = document.querySelectorAll('[onclick*="switchView("]');
    for (var j = 0; j < z.length; j++) {
      var m = /switchView\('([^']+)'\)/.exec(z[j].getAttribute('onclick') || '');
      if (m && !OK[m[1]] && !z[j].classList.contains('nav-btn')) z[j].style.display = 'none';
    }
  }
  function installer() {
    epurer();
    var sv = window.switchView;
    if (typeof sv === 'function' && !sv.__leger) {
      window.switchView = function (v) {
        if (!SN && !OK[v]) v = 'home';
        if (v === 'multiperf') v = 'home';
        setTimeout(function () {
          try {
            if (v === 'intensite' && typeof window.loadIntensite === 'function') window.loadIntensite(false);
          } catch (x) {}
        }, 120);
        setTimeout(function () { garde(v); }, 2500);
        return sv.apply(this, arguments.length ? [v].concat([].slice.call(arguments, 1)) : [v]);
      };
      window.switchView.__leger = 1;
    }
    poserDate();
    setInterval(function () { epurer(); poserDate(); masquerAvertissements(document.body); }, 1500);
  }
  window.addEventListener('load', installer);

  /* ---------- Carte du réseau : OpenStreetMap refuse les pages ouvertes en fichier local (403) ---------- */
  var RE_OSM = /^https?:\/\/(?:[abc]\.)?tile\.openstreetmap\.org\/(\d+)\/(\d+)\/(\d+)(?:@2x)?\.png/i;
  var RE_CARTO = /^https?:\/\/[a-d]?\.?basemaps\.cartocdn\.com\/.*?\/(\d+)\/(\d+)\/(\d+)(?:@2x)?\.png/i;
  function tuileAlt(u) {
    var m = RE_OSM.exec(u || '') || RE_CARTO.exec(u || '');
    if (!m) return u;
    var sombre = document.documentElement.getAttribute('data-theme') === 'sombre';
    return 'https://server.arcgisonline.com/ArcGIS/rest/services/' + (sombre ? 'Canvas/World_Dark_Gray_Base' : 'World_Street_Map') + '/MapServer/tile/' + m[1] + '/' + m[3] + '/' + m[2];
  }
  function reecrireImg(img) {
    try {
      var u = img.getAttribute && img.getAttribute('src');
      if (u && (RE_OSM.test(u) || RE_CARTO.test(u))) img.setAttribute('src', tuileAlt(u));
    } catch (e) {}
  }
  function corrigerCarte() {
    try {
      if (window.L && L.TileLayer && L.TileLayer.prototype && !L.TileLayer.prototype.__leger) {
        var g = L.TileLayer.prototype.getTileUrl;
        L.TileLayer.prototype.getTileUrl = function (c) { return tuileAlt(g.call(this, c)); };
        L.TileLayer.prototype.__leger = 1;
      }
    } catch (e) {}
  }
  corrigerCarte();
  try {
    new MutationObserver(function (muts) {
      for (var i = 0; i < muts.length; i++) {
        var mu = muts[i];
        if (mu.type === 'attributes') reecrireImg(mu.target);
        else for (var j = 0; j < mu.addedNodes.length; j++) {
          var n = mu.addedNodes[j];
          if (n.nodeType !== 1) continue;
          if (n.tagName === 'IMG') reecrireImg(n);
          else if (n.querySelectorAll) { var im = n.querySelectorAll('img'); for (var k = 0; k < im.length; k++) reecrireImg(im[k]); }
        }
      }
      corrigerCarte();
    }).observe(document.documentElement, { childList: true, subtree: true, attributes: true, attributeFilter: ['src'] });
  } catch (e) {}
  document.addEventListener('DOMContentLoaded', corrigerCarte);
  document.addEventListener('DOMContentLoaded', surveillerNPS);
  window.addEventListener('load', corrigerCarte);
})();
'''
SHIM_SHA256 = "c92ad5998aade534cc37017958794bd48f6cb2050fcfb8ba5c478f3cdb2d7cd6"

COL_AG = "Code Agence -  (Gest)"
C_MARCHE = ["Libelle Marché Principal", "Libelle Marché", "Libelle Marche", "Marché", "Marche"]
C_SOUSM = ["Libelle Sous Marché", "Libelle Sous Marche", "Libelle sous marché", "Sous Marché"]
C_CODE_AG = [COL_AG, "code agence", "Code agence", "agence d'accueil", "Code Agence"]
C_RUB = ["rubrique budgetaire", "rubrique budgetaite", "Rubrique budgétaire", "Rubrique budgetaire"]
C_MOIS = ["Mois - M", "Mois v2", "Mois", "mois", "Numero mois", "Numéro mois"]
C_SEM = ["Numero semaine", "Numéro semaine", "Semaine", "semaine"]
C_PROD = ["Produit", "produit"]

INDICATEURS = ["EER", "PPI", "PPO", "CMLT", "INTELAK", "LEASING"]
MENSUELS = ["LEASING"]
NOUVEAUX = ["START", "DYNAMIC", "SIGNATURE"]
INVERSES = {"ENG CONTENTIEUX", "IMPAYES"}
ORDRE_RUBRIQUES = [
    "CCH", "DH CONVERTIBLES", "CCD", "DIVERS DEPOTS", "CSC", "DAT",
    "CREDIT RESIDENCE", "CREDITS A LA CONSOMMATION", "CREDITS A MLT",
    "Découvert CCH", "CREDITS TRESORERIE CT", "ENG CONTENTIEUX",
    "ENGAGEMENTS EN SOUFFRANCE Non Compromis", "IMPAYES",
]


# ----------------------------------------------------------------------------
# Outils
# ----------------------------------------------------------------------------
def norm(v):
    s = str(v).strip().upper()
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
    return re.sub(r"[^A-Z0-9]", "", s)


def log(msg):
    print(msg, flush=True)


def trouver_col(df, candidats):
    if df is None:
        return None
    for c in candidats:
        if c in df.columns:
            return c
    bas = {str(c).strip().lower(): c for c in df.columns}
    for c in candidats:
        if c.strip().lower() in bas:
            return bas[c.strip().lower()]
    return None


def trouver_feuille(feuilles, *motifs, contient=False):
    """Retrouve une feuille malgré les variations de casse / accents / espaces."""
    cles = {k: norm(k) for k in feuilles}
    for m in motifs:
        nm = norm(m)
        for k, n in cles.items():
            if n == nm:
                return k
    if contient:
        for m in motifs:
            nm = norm(m)
            for k, n in cles.items():
                if nm in n:
                    return k
    return None


def num(serie):
    import pandas as pd
    if serie.dtype.kind in "if":
        return serie.fillna(0).astype(float)
    return pd.to_numeric(
        serie.astype(str).str.replace(r"[\s\u00a0]", "", regex=True).str.replace(",", ".", regex=False),
        errors="coerce").fillna(0.0)


def js_securise(txt):
    return txt.replace("</", "<\\/").replace("<!--", "<\\!--").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


# ----------------------------------------------------------------------------
# Préparation d'une feuille : colonnes normalisées + agrégation unique
# ----------------------------------------------------------------------------
class Prep:
    """Une feuille agrégée au grain (agence, marché, TPE, dimensions...) pour toutes les agences."""

    def __init__(self, nom, df, dims, mesures):
        self.nom = nom
        self.df = df          # colonnes: _ag, _mk, _tp, <dims>, <mesures>
        self.dims = dims
        self.mesures = mesures
        self.hm = False
        self.hs = False


def preparer(ds, source, motifs, contient=False, dims=None, mesures=None, nom=""):
    """
    source   : 'perf_strat' | 'budget' | 'perf_com'
    dims     : {nom_sortie: ("col"/liste candidats, type)}  type in str|sem|mois|rub|typ
    mesures  : {nom_sortie: callable(df)->Series}  ou  nom de colonne
    """
    import pandas as pd
    feuilles = getattr(ds, source)
    cle = trouver_feuille(feuilles, *motifs, contient=contient)
    if cle is None:
        log("   ⚠️  Feuille introuvable (%s) parmi %s" % ("/".join(motifs), list(feuilles.keys())))
        return None
    df = feuilles[cle].copy()
    # code agence canonique, puis hiérarchie (identique à COMPASS)
    if COL_AG not in df.columns:
        c = trouver_col(df, C_CODE_AG)
        if c is None:
            log("   ⚠️  %s : colonne code agence introuvable (%s)" % (cle, list(df.columns)))
            return None
        df = df.rename(columns={c: COL_AG})
    df = ds.add_hierarchy(df)
    out = pd.DataFrame(index=df.index)
    out["_ag"] = df[COL_AG].astype(str).str.strip()

    cm = trouver_col(df, C_MARCHE)
    out["_mk"] = df[cm].astype(str).str.strip() if cm else ""
    cs = trouver_col(df, C_SOUSM)
    if cs:
        from core import _CLES_FLAG_TPE
        cles_sm = df[cs].map(norm)
        est_tpe = cles_sm.isin(_CLES_FLAG_TPE)
        if not est_tpe.any() and cles_sm.str.startswith("TPE").any():
            log("   ℹ️  %s : libellés TPE différents de ceux de COMPASS, repérés par « TPE… » (%s)" % (cle, sorted(set(df[cs][cles_sm.str.startswith("TPE")].astype(str)))[:4]))
            est_tpe = cles_sm.str.startswith("TPE")
        out["_tp"] = est_tpe.astype(int)
    else:
        out["_tp"] = 0

    # flags PL / TPE au niveau de la ligne : le libellé peut être dans n'importe quelle colonne texte
    from core import _CLE_FLAG_PL, _CLES_FLAG_TPE

    def repere(test, nom_flag):
        res = pd.Series(False, index=df.index)
        trouvees = []
        for c in df.columns:
            if df[c].dtype != object:
                continue
            u = df[c].dropna().unique()
            if len(u) > 20000:
                continue
            bons = set(x for x in u if test(norm(x)))
            if bons:
                res = res | df[c].isin(bons)
                trouvees.append("%s=%s" % (c, sorted(str(x) for x in bons)[:3]))
        if trouvees:
            log("   ℹ️  %s : %s repéré sur %d lignes -> %s" % (cle, nom_flag, int(res.sum()), "; ".join(trouvees)))
        return res

    if cs:
        lib = sorted(set(str(x) for x in df[cs].dropna().unique()))
        log("   ℹ️  %s : libellés de « %s » (%d) : %s" % (cle, cs, len(lib), lib[:25]))

    def est_libelle_pl(n):
        return (n == _CLE_FLAG_PL or "LIBERAL" in n or "PROFLIB" in n
                or n in ("PL", "PLIB", "PROFLIB", "PROFLIBERALES", "PROFLIBERALE") or n.startswith("PL") and len(n) <= 6)

    # colonne dédiée « Marché TPE et PL » : source prioritaire des deux flags
    col_tp_pl = [c for c in df.columns if "TPE" in norm(c) and norm(c).endswith("PL") or ("TPE" in norm(c) and "PL" in norm(c).replace("TPE", ""))]
    if col_tp_pl:
        c0 = col_tp_pl[0]
        vals = df[c0].map(norm)
        lib = sorted(set(str(x) for x in df[c0].dropna().unique()))
        log("   ℹ️  %s : colonne « %s » trouvée, valeurs (%d) : %s" % (cle, c0, len(lib), lib[:25]))
        neg = vals.str.startswith(("HORS", "AUTRE", "NON", "NAN", "NA")) | (vals == "")
        est_pl = (vals.str.contains("PL", na=False) | vals.str.contains("LIBERAL", na=False)) & ~neg
        est_tp2 = vals.str.contains("TPE", na=False) & ~neg
        log("   ℹ️  %s : PL = %d lignes, TPE = %d lignes (colonne « %s »)" % (cle, int(est_pl.sum()), int(est_tp2.sum()), c0))
    else:
        est_pl = repere(est_libelle_pl, "PL")
        est_tp2 = repere(lambda n: n in _CLES_FLAG_TPE or n.startswith("TPE"), "TPE")
    out["_pl"] = est_pl.astype(int)
    out["_tp"] = (out["_tp"].astype(bool) | est_tp2).astype(int)
    if cs is None and est_tp2.any():
        cs = "__lignes__"

    for nom_d, (cands, typ) in (dims or {}).items():
        if isinstance(cands, str):
            cands = [cands]
        c = trouver_col(df, cands)
        if c is None:
            log("   ⚠️  %s : colonne %s introuvable (%s)" % (cle, cands, list(df.columns)))
            out[nom_d] = "" if typ in ("str", "rub", "typ", "up") else (3 if typ == "newold" else 0)
            continue
        s = df[c]
        if typ in ("str", "rub"):
            out[nom_d] = s.astype(str).str.strip()
        elif typ == "up":
            out[nom_d] = s.astype(str).str.strip().str.upper()
        elif typ == "sem":
            out[nom_d] = pd.to_numeric(s, errors="coerce").fillna(0).astype(int)
        elif typ == "mois":
            u = {v: ds._mois_en_nombre(v) for v in s.dropna().unique()}
            out[nom_d] = s.map(u).fillna(0).astype(int)
        elif typ == "newold":
            t = (s.astype(str).str.strip().str.lower().str.normalize("NFKD")
                 .str.encode("ascii", "ignore").str.decode("ascii"))
            out[nom_d] = t.map(lambda x: 2 if "ancienne" in x else (1 if "nouvelle" in x else 0))
        else:
            out[nom_d] = s
    for nom_m, src in (mesures or {}).items():
        if callable(src):
            out[nom_m] = src(df)
        else:
            c = trouver_col(df, [src] if isinstance(src, str) else src)
            if c is None:
                log("   ⚠️  %s : mesure %s introuvable (%s)" % (cle, src, list(df.columns)))
                out[nom_m] = 0.0
            else:
                out[nom_m] = num(df[c])

    cles = ["_ag", "_mk", "_tp", "_pl"] + [d for d in (dims or {})]
    g = out.groupby(cles, dropna=False, sort=False)[list((mesures or {}).keys())].sum().reset_index()
    g = g[(g[list((mesures or {}).keys())] != 0).any(axis=1)]
    # hiérarchie pour filtrer par périmètre
    org = ds.organisation_lookup
    g = g.join(org[["Libellé Délégation Régionale", "Libellé DRPP", "Libelle UC (Gest)", "Libelle Agence"]], on="_ag")
    p = Prep(nom or cle, g, dims or {}, mesures or {})
    p.hm = bool(cm)
    p.hs = bool(cs)
    p.cle = cle
    log("   • %-22s %8d lignes agrégées" % (cle, len(g)))
    return p


# ----------------------------------------------------------------------------
# Chargement de toutes les sources
# ----------------------------------------------------------------------------
def charger_sources(ds):
    import pandas as pd
    log("Agrégation des feuilles Excel…")
    S = {}
    emc, efp = "Encours Moyen Cumulé (en MAD)", "Encours FP (en MAD)"
    S["dep12"] = preparer(ds, "perf_strat", ["Dépôts 12 n-1", "Dépôts 12 N-1"], dims={"rub": (C_RUB, "rub")},
                          mesures={"emc": emc, "efp": efp}, nom="Dépôts 12 N-1")
    S["depn1"] = preparer(ds, "perf_strat", ["Dépôts M 2025", "Dépôts M N-1"], contient=False,
                          dims={"rub": (C_RUB, "rub"), "mois": (C_MOIS, "mois")},
                          mesures={"emc": emc, "efp": efp}, nom="Dépôts M N-1")
    S["depn"] = preparer(ds, "perf_strat", ["Dépôts M N"], dims={"rub": (C_RUB, "rub"), "mois": (C_MOIS, "mois")},
                         mesures={"emc": emc, "efp": efp}, nom="Dépôts M N")
    S["deps"] = preparer(ds, "perf_strat", ["Dépôts s"], dims={"rub": (C_RUB, "rub"), "sem": (["semaine", "Semaine", "Numero semaine"], "sem")},
                         mesures={"efp": efp}, nom="Dépôts S")

    # budget dépôts : première feuille contenant "dépôt" (comme dashboard_encours.py)
    cle_b = next((k for k in ds.budget if "dépôt" in str(k).lower() or "depot" in str(k).lower()), None)
    if cle_b is not None:
        df0 = ds.budget[cle_b]
        cb = next((c for c in ["Budget 2026", "Budget N"] if c in df0.columns), None)
        if cb is None:
            cb = next((c for c in df0.columns if "budget" in str(c).lower() and pd.api.types.is_numeric_dtype(df0[c])), None)
        S["budd"] = preparer(ds, "budget", [cle_b], dims={"rub": (["Rubrique budgétaire", "Rubrique budgetaire", "rubrique budgetaire"], "rub")},
                             mesures={"bud": cb or "Budget 2026"}, nom="Budget dépôts")
    else:
        log("   ⚠️  Feuille budget dépôts introuvable")
        S["budd"] = None

    S["reaN"] = preparer(ds, "perf_com", ["réalisation N"], dims={"prod": (C_PROD, "up"), "sem": (C_SEM, "sem"), "mois": (C_MOIS, "mois")},
                         mesures={"v": "REALISATION"}, nom="Réalisation N")
    S["reaN1"] = preparer(ds, "perf_com", ["réalisation N-1"], dims={"prod": (C_PROD, "up"), "sem": (C_SEM, "sem"), "mois": (C_MOIS, "mois")},
                          mesures={"v": "REALISATION N-1"}, nom="Réalisation N-1")
    S["budN"] = preparer(ds, "budget", ["BUDGET OCP N"], dims={"prod": (C_PROD, "up")}, mesures={"v": "BUDGET"}, nom="Budget OCP N")
    S["budN1"] = preparer(ds, "budget", ["Budget OCP N-1"], dims={"prod": (C_PROD, "up")}, mesures={"v": "BUDGET N-1"}, nom="Budget OCP N-1")

    S["pk"] = preparer(ds, "perf_com", ["packs"], contient=True,
                       dims={"fam": (["famille"], "up"), "no": (["new/old"], "newold"), "sem": (["Semaine", "semaine"], "sem")},
                       mesures={"b": "Production Brute - en Nombre", "c": "Production Clients - En Nombre"}, nom="Packs")
    return S


# ----------------------------------------------------------------------------
# Construction d'un fichier pour un périmètre
# ----------------------------------------------------------------------------
def construire(ds, S, niveau, valeur, annee):
    import pandas as pd
    org = ds.organisation_lookup.reset_index()
    col_niv = {"dr": "Libellé Délégation Régionale", "drpp": "Libellé DRPP", None: None}[niveau]
    cible = (lambda df: df[col_niv] == valeur) if niveau else (lambda df: df.index == df.index)

    # sous-ensembles
    sub = {}
    for k, p in S.items():
        if p is None:
            continue
        d = p.df
        sub[k] = d[cible(d)] if niveau else d

    # agences présentes
    codes = set()
    for d in sub.values():
        codes |= set(d["_ag"].unique())
    o = org[org[COL_AG].isin(codes)].drop_duplicates(COL_AG)
    o = o.sort_values(["Libellé Délégation Régionale", "Libellé DRPP", "Libelle UC (Gest)", "Libelle Agence"])
    ag_idx = {c: i for i, c in enumerate(o[COL_AG])}
    AG = [[r["Libellé Délégation Régionale"], r["Libellé DRPP"], r["Libelle UC (Gest)"], r["Libelle Agence"]] for _, r in o.iterrows()]
    if not AG:
        return None

    # marchés
    labels = set()
    for k, d in sub.items():
        if S[k].hm:
            labels |= set(x for x in d["_mk"].unique() if x and x != "nan")
    MK = sorted(labels, key=lambda x: x.lower())
    mk_idx = {l: i for i, l in enumerate(MK)}
    from core import _CLE_FLAG_PL
    MKPL = [1 if norm(l) == _CLE_FLAG_PL else 0 for l in MK]
    if not any(MKPL):
        MKPL = [1 if "LIBERAL" in norm(l) else 0 for l in MK]
        if any(MKPL):
            log("   ℹ️  Libellé PL différent de COMPASS, repéré par « libéral » : %s" % [l for l, p in zip(MK, MKPL) if p])
    log("   Marchés trouvés (%d) : %s | flag PL reconnu : %s" % (len(MK), ", ".join(MK[:8]) + (" …" if len(MK) > 8 else ""), "oui" if any(MKPL) else "NON"))
    has_tp = any(S[k].hs and (sub[k]["_tp"] == 1).any() for k in sub)
    has_plrow = any((sub[k]["_pl"] == 1).any() for k in sub)
    log("   Flag PL (lignes) : %s" % ("oui" if has_plrow else "NON"))

    # rubriques / types
    lk = ds.rubrique_lookup.copy()
    lk.index = lk.index.astype(str).str.strip()
    rub_noms = []
    for k in ("dep12", "depn1", "depn", "deps", "budd"):
        if k in sub:
            for r in sub[k]["rub"].unique():
                if r not in rub_noms:
                    rub_noms.append(r)
    rang = {n.strip().upper(): i for i, n in enumerate(ORDRE_RUBRIQUES)}

    def typ_de(r):
        if r in lk.index:
            t = lk.loc[r, "TYPE RUBRIQUE"]
            if hasattr(t, "iloc"):
                t = t.iloc[0]
            return "" if pd.isna(t) else str(t)
        return ""

    def cat_de(t):
        tl = t.lower()
        if "dépot" in tl or "depot" in tl:
            return "D"
        return "E"          # créances + non classé -> engagements (comme COMPASS)

    rub_noms.sort(key=lambda n: (rang.get(n.strip().upper(), 999), n))
    RUB = [{"n": n, "t": typ_de(n), "c": cat_de(typ_de(n)), "i": 1 if n.strip().upper() in INVERSES else 0} for n in rub_noms]
    rub_idx = {n: i for i, n in enumerate(rub_noms)}
    # types (pour les tendances hebdo Dépôts S)
    typ_noms = []
    for r in RUB:
        if r["t"] not in typ_noms:
            typ_noms.append(r["t"])
    TYP = [{"t": t, "c": cat_de(t)} for t in typ_noms]
    typ_idx = {t: i for i, t in enumerate(typ_noms)}
    # Dépôts S : rubrique inconnue -> type "Autres" comme dans COMPASS (engagements)
    # produits / familles
    prods = []
    for k in ("reaN", "reaN1", "budN", "budN1"):
        if k in sub:
            for p in sub[k]["prod"].unique():
                if p not in prods:
                    prods.append(p)
    for n in INDICATEURS + NOUVEAUX:
        if n not in prods:
            prods.append(n)
    prod_idx = {p: i for i, p in enumerate(prods)}
    fams = []
    if "pk" in sub:
        for f in sub["pk"]["fam"].unique():
            fams.append(f)
    fam_idx = {f: i for i, f in enumerate(fams)}

    def arrondi(serie, dec):
        return [round(float(x), dec) if dec else int(round(float(x))) for x in serie]

    def colonnes(k, mapping):
        """mapping: {nom_js: (col_df, 'ag'|'mk'|'int'|'rub'|'prod'|'fam'|'typ'|('f',dec))}"""
        if k not in sub:
            return {"ag": [], "mk": [], "tp": [], "pl": [], "hp": 0, "hm": 0, "hs": 0}
        p, d = S[k], sub[k]
        d = d[d["_ag"].isin(ag_idx)]
        res = {"ag": [ag_idx[c] for c in d["_ag"]],
               "mk": [mk_idx.get(x, -1) for x in d["_mk"]] if p.hm else [-1] * len(d),
               "tp": [int(x) for x in d["_tp"]],
               "pl": [int(x) for x in d["_pl"]],
               "hp": 1 if bool((d["_pl"] == 1).any()) else 0,
               "hm": 1 if p.hm else 0, "hs": 1 if p.hs else 0}
        for nom, (col, typ) in mapping.items():
            s = d[col]
            if typ == "rub":
                res[nom] = [rub_idx.get(x, -1) for x in s]
            elif typ == "prod":
                res[nom] = [prod_idx[x] for x in s]
            elif typ == "fam":
                res[nom] = [fam_idx[x] for x in s]
            elif typ == "int":
                res[nom] = [int(x) for x in s]
            elif typ == "typ":
                res[nom] = [typ_idx.get(typ_de(x), -1) for x in s]
            else:
                res[nom] = arrondi(s, typ[1])
        return res

    DATA = {"ag": AG, "mk": MK, "mkpl": MKPL, "rub": RUB, "typ": TYP, "prod": prods, "fam": fams}
    DATA["dep12"] = colonnes("dep12", {"rub": ("rub", "rub"), "emc": ("emc", ("f", 0)), "efp": ("efp", ("f", 0))})
    DATA["depn1"] = colonnes("depn1", {"rub": ("rub", "rub"), "mois": ("mois", "int"), "emc": ("emc", ("f", 0)), "efp": ("efp", ("f", 0))})
    DATA["depn"] = colonnes("depn", {"rub": ("rub", "rub"), "mois": ("mois", "int"), "emc": ("emc", ("f", 0)), "efp": ("efp", ("f", 0))})
    DATA["deps"] = colonnes("deps", {"typ": ("rub", "typ"), "sem": ("sem", "int"), "efp": ("efp", ("f", 0))})
    DATA["budd"] = colonnes("budd", {"rub": ("rub", "rub"), "bud": ("bud", ("f", 0))})
    DATA["reaN"] = colonnes("reaN", {"prod": ("prod", "prod"), "sem": ("sem", "int"), "mois": ("mois", "int"), "v": ("v", ("f", 2))})
    DATA["reaN1"] = colonnes("reaN1", {"prod": ("prod", "prod"), "sem": ("sem", "int"), "mois": ("mois", "int"), "v": ("v", ("f", 2))})
    DATA["budN"] = colonnes("budN", {"prod": ("prod", "prod"), "v": ("v", ("f", 2))})
    DATA["budN1"] = colonnes("budN1", {"prod": ("prod", "prod"), "v": ("v", ("f", 2))})
    DATA["pk"] = colonnes("pk", {"fam": ("fam", "fam"), "no": ("no", "int"), "sem": ("sem", "int"),
                                  "b": ("b", ("f", 2)), "c": ("c", ("f", 2))})
    # Dépôts S : une rubrique sans type retombe sur "Autres" (engagements)
    if any(t == -1 for t in DATA["deps"].get("typ", [])):
        if "" not in typ_idx:
            TYP.append({"t": "Autres", "c": "E"})
            typ_idx[""] = len(TYP) - 1
        DATA["deps"]["typ"] = [typ_idx[""] if t == -1 else t for t in DATA["deps"]["typ"]]

    # mois disponibles (M N), mois par défaut, semaine courante
    # même règle que COMPASS (dernier mois / dernière semaine ALIMENTÉS), calculée sur toutes les agences
    d_m = S["depn"].df
    mois_all = sorted(set(int(x) for x in d_m.loc[d_m["efp"] != 0, "mois"] if x and x > 0))
    mois_def = mois_all[-1] if mois_all else int(getattr(ds, "mois_courant_defaut", 6))
    mois_data = sorted(set(m for m in DATA["depn"].get("mois", []) if m > 0))
    mois_dispo = [m for m in mois_data if m <= mois_def] or [mois_def]
    if S.get("deps") is not None and (S["deps"].df["efp"] != 0).any():
        d_s = S["deps"].df
        sem_courante = int(d_s.loc[d_s["efp"] != 0, "sem"].max())
    else:
        sem_courante = int(ds.get_semaine_courante())
    log("   Période courante retenue : mois %s, semaine %s" % (mois_def, sem_courante))
    # mois -> dernière semaine alimentée (réalisation N)
    ms = {}
    for m, s in zip(DATA["reaN"].get("mois", []), DATA["reaN"].get("sem", [])):
        if m > 0 and s > 0:
            ms[m] = max(ms.get(m, 0), s)
    # sécurité : monotone
    for m in sorted(ms):
        ms[m] = min(ms[m], sem_courante)

    dr_val = valeur if niveau == "dr" else ""
    drpp_fixe = valeur if niveau == "drpp" else ""
    if niveau == "drpp":
        dr_val = next((a[0] for a in AG), "")
    def _pref(p, v):
        return str(v) if norm(v).startswith(norm(p)) else p + " " + str(v)
    nom_perim = {"dr": _pref("DR", valeur), "drpp": _pref("DRPP", valeur), None: "National"}[niveau]
    aujourd = datetime.date.today()
    DATA["meta"] = {
        "perimetre": nom_perim, "dr": dr_val if niveau else "", "drppFixe": drpp_fixe,
        "mois": mois_def, "moisDispo": mois_dispo, "semaine": sem_courante,
        "moisSem": {str(m): s for m, s in ms.items()},
        "anneeN": annee, "anneeN1": annee - 1,
        "indicateurs": INDICATEURS, "mensuels": MENSUELS, "nouveaux": NOUVEAUX,
        "flags": {"tp": bool(has_tp), "pl": bool(any(MKPL) or has_plrow)},
        "moisNum": {str(k).strip(): int(v) for k, v in ds.mois_label_to_num.items()},
        "moisLabels": [k for k, v in sorted(ds.mois_label_to_num.items(), key=lambda kv: int(kv[1]))],
        "semainesListe": [str(x) for x in range(1, sem_courante + 1)],
        "dateDonnees": aujourd.strftime("%d/%m/%Y"), "dateGeneration": datetime.datetime.now().strftime("%d/%m/%Y %H:%M"),
    }
    return DATA


MODELES = {"/api/encours-depots", "/api/tendances-hebdo", "/api/perf-commerciale", "/api/tendance-commerciale", "/api/packs",
           "/api/packs-tendance", "/api/filters", "/api/org-filters", "/api/periode-courante", "/api/me",
           "/api/PerfStrat", "/api/PerfCom", "/api/budget", "/api/deposits", "/api/date-semaine", "/api/multiperf"}


def trouver_sessions(ex, app, auth, login):
    """Ouvre une session COMPASS pour chaque compte utilisable (ou seulement celui demandé) et dit pourquoi un compte est écarté."""
    sessions = []
    if login:
        logins = [login]
    else:
        users = auth.charger_utilisateurs()
        logins = [k for k, u in users.items() if not (isinstance(u, dict) and u.get("actif", True) is False)]
    log("Ouverture des sessions COMPASS pour recopier les autres écrans (%d compte(s))…" % len(logins))
    for cle_u in logins:
        try:
            s = ex.Session(app, auth, cle_u).ouvrir()
        except Exception as e:
            log("   - %s : ignoré (%s)" % (cle_u, str(e)[:90]))
            continue
        niv = ex.niveau_rls(s.rls_type)
        log("   - %s : périmètre %s" % (cle_u, ("%s = %s" % (niv, s.rls_valeur)) if niv else "COMPLET (sans restriction)"))
        sessions.append(s)
        if not niv and not login:
            break                    # un compte complet suffit
    return sessions


def session_pour(ex, sessions, niveau, valeur, dr_de_drpp):
    """Session capable de lire ce périmètre : compte complet, ou compte dont le périmètre contient la DRPP / la DR."""
    for s in sessions:
        niv = ex.niveau_rls(s.rls_type)
        if niv is None:
            return s
    cible = ex.sans_accents(valeur) if valeur else None
    for s in sessions:
        niv = ex.niveau_rls(s.rls_type)
        v = ex.sans_accents(s.rls_valeur or "")
        if niv == "drpp" and niveau == "drpp" and v == cible:
            return s
        if niv == "dr" and ((niveau == "dr" and v == cible) or (niveau == "drpp" and v == ex.sans_accents(dr_de_drpp.get(valeur, "")))):
            return s
    return None


def maj_donnees():
    """Date (secondes) du fichier de données le plus récemment modifié ; sert à savoir si un calcul déjà fait est toujours valable."""
    try:
        import config
        d = os.path.dirname(os.path.abspath(config.DIMENSIONS_FILE))
        t = [os.path.getmtime(os.path.join(d, f)) for f in os.listdir(d)
             if f.lower().endswith((".xlsx", ".xlsm", ".xls", ".csv", ".parquet")) and not f.startswith("~$")]
        return max(t) if t else None
    except Exception:
        return None


def cache_reutilisable(dossier, motif, jour_defaut):
    """Dernier fichier de calcul déjà fait, tant que les données n'ont pas changé depuis (même s'il date d'un autre jour) ; sinon le fichier du jour."""
    import glob
    neuf = os.path.join(dossier, motif % jour_defaut)
    m = maj_donnees()
    if m is None:
        return neuf
    # le calcul est refait aussi quand le CODE de COMPASS a changé (installateur relancé, nouveau générateur)
    codes = [os.path.abspath(__file__)] + glob.glob(os.path.join(BASE, "*.py")) + glob.glob(os.path.join(BASE, "dashboards", "*.py")) \
        + glob.glob(os.path.join(BASE, "routes", "*.py"))
    m = max([m] + [os.path.getmtime(c) for c in codes if os.path.isfile(c)])
    for f in sorted(glob.glob(os.path.join(dossier, motif % "*")), key=os.path.getmtime, reverse=True):
        if f.endswith("_ind.json.gz"):
            continue
        if os.path.getmtime(f) > m and time.time() - os.path.getmtime(f) < 6 * 86400:
            return f
    return neuf


def instantane(ex, app, sess, niveau, valeur, exclure, meta, sans_agences, dossier):
    """Autres écrans de COMPASS : COMPASS calcule à l'avance ses réponses pour chaque filtre
    (organisation × marché × mois × semaine) ; la page les retrouve ensuite selon les filtres choisis."""
    # « Variation des dépôts » n'est pas dans la version légère ; les téléchargements (fichiers Excel, pas du JSON) ne se pré-calculent pas
    exclure = list(exclure) + ["variation", "/api/gest/", "synthese-objectifs", "synthese-bancassurance", "voie-digital", "voie-agence", "telecharg", "/export", "download"]
    eps = [e for e in ex.endpoints(app) if e not in MODELES and not any(x.lower() in e.lower() for x in exclure)]
    f = sess.json("/api/filters") or {}
    marches = [""] + ex.liste_noms(f.get("marche"))
    for flag in ("__FLAG_TPE__", "__FLAG_PL__"):
        if flag not in marches:
            marches.append(flag)
    sems = ex.liste_noms(f.get("semaine"))
    sem_def = ""
    for s in sems:
        if re.sub(r"\D", "", s) == str(meta["semaine"]):
            sem_def = s
    if not sem_def and sems:
        sem_def = max(sems, key=lambda x: float(re.sub(r"[^\d.]", "", x) or 0))
    semaines = ["", sem_def] if sem_def else [""]
    libelle_mois = next((k for k, v in meta["moisNum"].items() if v == meta["mois"]), "")
    mois_liste = ["", libelle_mois] if libelle_mois else [""]
    nds = ex.noeuds(sess, niveau, valeur, sans_agences)
    if niveau:
        nds = nds[1:]
    log("      %d sélections d'organisation × %d marchés × %d écrans : calcul par COMPASS (peut être long, Ctrl+C = pause, relancer = reprise)" % (
        len(nds), len(marches), len(eps)))
    nom_v = re.sub(r"[^A-Za-z0-9]+", "_", unicodedata.normalize("NFKD", str(valeur or "national")).encode("ascii", "ignore").decode())
    cache = cache_reutilisable(dossier, "_cache_leger_" + nom_v + "_%s.json.gz", datetime.date.today().strftime("%Y%m%d"))
    if os.path.exists(cache):
        log("      calcul déjà fait réutilisé (les données n'ont pas changé depuis) : %s" % os.path.basename(cache))
    # la tendance Bancassurance se demande indicateur par indicateur (onglets VL, VP, VS, WIQAYA, VSI)
    eps_ind = [e for e in eps if "tendance-bancassurance" in e]
    eps_std = [e for e in eps if e not in eps_ind]
    corps, table, erreurs, indep = ex.collecter(sess, eps_std, nds, marches, mois_liste, semaines, [{}], 10 ** 7, cache=cache)
    if eps_ind:
        c2, t2, e2, i2 = ex.collecter(sess, eps_ind, nds, marches, mois_liste, semaines,
                                      [{"indicateur": i} for i in ("VL", "VP", "VS", "WIQAYA", "VSI")], 10 ** 7,
                                      cache=cache.replace(".json.gz", "_ind.json.gz"))
        corps.update(c2)
        table.update(t2)
        indep.update(i2)
    e, b = {}, {}
    for ep, d in table.items():
        for k, (st, h) in d.items():
            if st == 200:
                e.setdefault(ep, {})[k] = [st, h]
                b[h] = corps[h]
    ko = sorted(set(eps) - set(e))
    if ko:
        log("      sans réponse (ignorés) : %s" % ", ".join(ko))
    return {"e": e, "b": b, "i": indep,
            "d": {"mois": libelle_mois, "semaine": sem_def, "niveau": niveau or "", "valeur": valeur or ""}}


RACINE_DRPP = r"\\srv-ress-doc\BU-Retail-DATA\PILOTAGE_DRPP"


def nom_court(libelle):
    """« DRPP AGADIR » -> « AGADIR » (nom propre du fichier)."""
    t = re.sub(r"^\s*DRPP[\s_\-]*", "", str(libelle), flags=re.I).strip()
    t = re.sub(r'[\\/:*?"<>|]+', " ", t.replace("_", " "))
    return re.sub(r"\s+", " ", t).strip().upper() or "PERIMETRE"


def dossier_drpp(racine, libelle, sem):
    """Dossier de la DRPP : <racine>/DRPP_<NOM>/PIL_HEBDO/COMPASS S<sem> (créé si besoin) ; None si la DRPP n'a pas de dossier."""
    try:
        cle = norm(nom_court(libelle))
        noms = sorted(e for e in os.listdir(racine) if os.path.isdir(os.path.join(racine, e)))
        drpp_dirs = [e for e in noms if e.upper().startswith("DRPP")]
        cle_e = {e: norm(re.sub(r"^DRPP[\s_\-]*", "", e, flags=re.I)) for e in drpp_dirs}
        trouve = next((e for e in drpp_dirs if cle_e[e] == cle), None)
        if trouve is None:   # tolérance : un nom contenu dans l'autre (ex. « CASA » / « CASA CENTRE »), seulement s'il est unique
            proches = [e for e in drpp_dirs if cle_e[e] and (cle_e[e] in cle or cle in cle_e[e])]
            if len(proches) == 1:
                trouve = proches[0]
        if trouve is None:
            return None, "DRPP « %s » : aucun dossier correspondant. Dossiers DRPP vus dans %s : %s" % (libelle, racine, ", ".join(drpp_dirs[:20]) or "aucun (racine : %s)" % ", ".join(noms[:10]))
        d = os.path.join(racine, trouve, "PIL_HEBDO", "COMPASS S%d" % sem)
        os.makedirs(d, exist_ok=True)
        return d, ""
    except Exception as e:
        return None, "dossier inaccessible (%s)" % e


_MOIS_EN = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}


def _dates_dans(txt, annee):
    """Toutes les dates lisibles dans un texte : 04/12/2026, 2026-12-04, « Fri, 04 Dec 2026 » (format Flask), 04/12."""
    out = []
    for j, m, y in re.findall(r"\b(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})\b", txt):
        out.append((int(y), int(m), int(j)))
    for y, m, j in re.findall(r"\b(\d{4})-(\d{2})-(\d{2})", txt):
        out.append((int(y), int(m), int(j)))
    for j, mo, y in re.findall(r"\b(\d{1,2}) ([A-Za-z]{3}) (\d{4})\b", txt):
        if mo.lower() in _MOIS_EN:
            out.append((int(y), _MOIS_EN[mo.lower()], int(j)))
    if not out:
        for j, m in re.findall(r"(?<![\d/])(\d{1,2})/(\d{1,2})(?![\d/])", txt):
            out.append((int(annee), int(m), int(j)))
    res = []
    for y, m, j in out:
        try:
            res.append(datetime.date(y, m, j))
        except ValueError:
            pass
    return res


def _date_de_la_reponse(d, sem, annee):
    """Date « au » dans la réponse de /api/date-semaine : si la réponse liste plusieurs semaines, on prend celle demandée ;
    on écarte les clés « début / du » ; parmi le reste, la date la plus tardive (fin de la semaine)."""
    def est_sem(x):
        try:
            return int(float(str(x).strip().lstrip("Ss"))) == int(sem)
        except (ValueError, TypeError):
            return False
    cible = d
    if isinstance(d, dict):
        cle_sem = next((k for k in d if est_sem(k)), None)          # { "48": {...}, "49": {...} }
        if cle_sem is not None:
            cible = d[cle_sem]
    if isinstance(d, list):
        for x in d:
            if isinstance(x, dict) and any(("sem" in str(k).lower()) and est_sem(v) for k, v in x.items()):
                cible = x
                break
    paires = []
    def parcourir(o, cle=""):
        if isinstance(o, dict):
            for k, v in o.items():
                parcourir(v, str(k))
        elif isinstance(o, list):
            for v in o:
                parcourir(v, cle)
        elif o is not None:
            paires.append((cle.lower(), str(o)))
    parcourir(cible)
    garder = [(k, v) for k, v in paires if not re.search(r"debut|début|^du$|_du$|start|lundi", k)] or paires
    dates = [x for _, v in garder for x in _dates_dans(v, annee)]
    return max(dates) if dates else None


def date_semaine(sess, sem, annee, forcee=None):
    """Date « au » de la semaine, la MÊME que celle affichée par COMPASS : lue dans /api/date-semaine (appelée comme le
    fait l'écran), sinon estimée (vendredi suivant la semaine ISO, comme COMPASS : S48 2026 -> 04/12)."""
    if forcee:
        log("      date de la semaine imposée : %s" % forcee)
        return forcee
    if sess is not None:
        for params in ({"semaine": sem}, {"semaine": sem, "annee": annee}, {}):
            try:
                d = sess.json("/api/date-semaine", params)
            except Exception:
                d = None
            if d is None:
                continue
            dt = _date_de_la_reponse(d, sem, annee)
            if dt is not None:
                log("      date de la semaine (COMPASS, S%s) : %s" % (sem, dt.strftime("%d/%m/%Y")))
                return dt.strftime("%d/%m/%Y")
            log("      /api/date-semaine %s : format non reconnu : %s" % (params, json.dumps(d, ensure_ascii=False, default=str)[:200]))
    try:
        dt = datetime.date.fromisocalendar(int(annee), int(sem), 7) + datetime.timedelta(days=5)
        log("      date de la semaine estimée (S%s) : %s  (pour l'imposer : --date-semaine JJ/MM/AAAA)" % (sem, dt.strftime("%d/%m/%Y")))
        return dt.strftime("%d/%m/%Y")
    except Exception:
        return ""


def nom_fichier_drpp(libelle, sem):
    return "COMPASS %s S%02d.html" % (nom_court(libelle), sem)


def nom_fichier(libelle, sem):
    s = unicodedata.normalize("NFKD", str(libelle)).encode("ascii", "ignore").decode()
    s = re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_") or "perimetre"
    return "COMPASS_leger_%s_S%02d.html" % (s, sem)


def charger_exporter():
    """Réutilise l'assemblage de page autonome déjà au point dans exporter_html.py (styles, polices, icônes, scripts en ligne)."""
    import importlib.util
    chemin = os.path.join(BASE, "exporter_html.py")
    if not os.path.isfile(chemin):
        print("❌ exporter_html.py est introuvable à la racine du projet.")
        sys.exit(1)
    spec = importlib.util.spec_from_file_location("exporter_html", chemin)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def rendre_modele():
    """index.html de COMPASS est un modèle Jinja ({% include 'vues/...' %}) : on l'assemble comme Flask le fait."""
    import jinja2
    dossiers = [d for d in (os.path.join(BASE, "templates"), BASE) if os.path.isdir(d)]
    nom = None
    for cand in (os.path.join("templates", "index.html"), "index.html"):
        if os.path.isfile(os.path.join(BASE, cand)):
            nom = cand.replace(os.sep, "/")
            break
    if nom is None:
        print("❌ index.html introuvable (ni templates/index.html, ni index.html à la racine).")
        sys.exit(1)
    log("Interface : %s" % nom)
    env = jinja2.Environment(loader=jinja2.FileSystemLoader(dossiers), undefined=jinja2.ChainableUndefined, autoescape=False)
    env.globals["url_for"] = lambda endpoint, **kw: "/%s/%s" % (endpoint, kw.get("filename", "")) if endpoint == "static" else "/"
    if nom.startswith("templates/"):
        nom = nom[len("templates/"):]
    html = env.get_template(nom).render(session={}, request=None, config={})
    if "{% include" in html or "{%" in html[:200000] and re.search(r"\{%\s*include", html):
        print("❌ Le modèle contient encore des {% include %} non résolus : arrêt.")
        sys.exit(1)
    return html


def replacer_scripts_differes(html):
    """Un <script src defer> (ou async) de COMPASS s'exécute une fois la page lue. Une fois son code recopié dans la page,
    l'attribut defer n'a plus d'effet : on le place donc en fin de page, dans le même ordre, pour qu'il retrouve ses éléments."""
    motif = re.compile(r"<script\b([^>]*)>\s*</script>", re.I)
    deplaces = []

    def sortir(m):
        attrs = m.group(1)
        src = re.search(r"\bsrc=[\"']([^\"']+)[\"']", attrs, re.I)
        if not src or not re.search(r"(?<![\w-])(defer|async)(?![\w-])", attrs, re.I) or re.search(r"type=[\"']module", attrs, re.I):
            return m.group(0)
        deplaces.append('<script src="%s"></script>' % src.group(1))
        return ""
    html = motif.sub(sortir, html)
    if deplaces:
        log("   %d script(s) « defer » replacé(s) en fin de page" % len(deplaces))
        i = html.lower().rfind("</body>")
        bloc = "\n".join(deplaces) + "\n"
        html = html[:i] + bloc + html[i:] if i >= 0 else html + bloc
    return html


def page_de_base(ex):
    """Page COMPASS autonome (sans données) : construite une seule fois, réutilisée pour chaque fichier."""
    html = rendre_modele()
    html = replacer_scripts_differes(html)
    avert = []
    log("Assemblage de l'interface COMPASS (styles, polices, icônes, scripts)…")
    page = ex.page_autonome(html, avert)
    for a in avert:
        log("   ⚠️  ressource non intégrée : %s" % a)
    page = controler_scripts(page)
    return page


def _backticks_impairs(code):
    """Nombre de ` non échappés hors commentaires // et /* */ (approximation suffisante pour repérer un gabarit mal fermé)."""
    n, i, L = 0, 0, len(code)
    while i < L:
        c = code[i]
        if c == "\\":
            i += 2
            continue
        if c == "/" and i + 1 < L and code[i + 1] == "/":
            j = code.find("\n", i)
            i = L if j < 0 else j
            continue
        if c == "/" and i + 1 < L and code[i + 1] == "*":
            j = code.find("*/", i + 2)
            i = L if j < 0 else j + 2
            continue
        if c == "`":
            n += 1
        i += 1
    return n


DOSSIER_DIAG = "."


def navigateur_installe():
    """Chrome ou Edge de l'ordinateur (pour contrôler la syntaxe des scripts sans Node.js)."""
    import shutil
    cands = [os.environ.get("COMPASS_NAVIGATEUR", "")]
    for var in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        base = os.environ.get(var, "")
        if base:
            cands += [os.path.join(base, "Google", "Chrome", "Application", "chrome.exe"),
                      os.path.join(base, "Microsoft", "Edge", "Application", "msedge.exe")]
    cands += [shutil.which(n) or "" for n in ("chrome", "msedge", "google-chrome", "chromium", "chromium-browser")]
    return next((c for c in cands if c and os.path.isfile(c)), None)


def erreurs_de_syntaxe(codes):
    """{indice: message} pour les scripts dont la syntaxe est invalide. Node.js si présent, sinon le navigateur de l'ordinateur."""
    import shutil, subprocess, tempfile
    res = {}
    node = shutil.which("node")
    if node:
        for i, code in enumerate(codes):
            with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as fh:
                fh.write(code)
                nom = fh.name
            try:
                r = subprocess.run([node, "--check", nom], capture_output=True, text=True)
                if r.returncode != 0:
                    res[i] = " | ".join((r.stderr.strip().splitlines() or ["?"])[:4])
            finally:
                os.unlink(nom)
        return res, "Node.js"
    nav = navigateur_installe()
    if not nav:
        for i, code in enumerate(codes):
            if _backticks_impairs(code) % 2:
                res[i] = "nombre impair de ` (gabarit de texte non fermé)"
        return res, "contrôle simplifié (ni Node.js ni Chrome/Edge trouvés)"
    with tempfile.TemporaryDirectory() as tmp:
        fich = os.path.join(tmp, "controle.html")
        donnees = json.dumps(codes, ensure_ascii=False).replace("</", "<\\/").replace("<!--", "<\\!--")
        with open(fich, "w", encoding="utf-8") as f:
            f.write('<!doctype html><meta charset="utf-8"><script id="d" type="application/json">%s</script><pre id="r">attente</pre>'
                    '<script>var c=JSON.parse(document.getElementById("d").textContent),o={};'
                    'c.forEach(function(s,i){try{new Function(s)}catch(e){o[i]=String(e.message)}});'
                    'document.getElementById("r").textContent="RESULTAT:"+JSON.stringify(o)+":FIN";</script>' % donnees)
        cmd = [nav, "--headless=new", "--disable-gpu", "--no-first-run", "--user-data-dir=" + os.path.join(tmp, "profil"),
               "--dump-dom", "file:///" + fich.replace("\\", "/").lstrip("/")]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=120, encoding="utf-8", errors="replace")
            m = re.search(r"RESULTAT:(\{.*?\}):FIN", r.stdout, re.S)
            if m:
                res = {int(k): v for k, v in json.loads(m.group(1)).items()}
                return res, "navigateur (%s)" % os.path.basename(nav)
        except Exception as e:
            log("   (contrôle par le navigateur impossible : %s)" % e)
    return res, "contrôle impossible"


def controler_scripts(page):
    """Vérifie la syntaxe de chaque <script> inline ; un script invalide est écarté (il ne ferait qu'afficher une erreur dans la console).
    Son code est enregistré dans le dossier de sortie (_script_invalide_N.js) pour pouvoir le corriger à la source."""
    motif = re.compile(r"<script(?![^>]*\bsrc=)([^>]*)>(.*?)</script>", re.S | re.I)
    blocs = [m for m in motif.finditer(page)
             if "application/json" not in m.group(1) and "text/template" not in m.group(1) and m.group(2).strip() and len(m.group(2)) < 20000000
             and "module" not in m.group(1)]
    codes = [m.group(2) for m in blocs]
    erreurs, methode = erreurs_de_syntaxe(codes)
    if not erreurs:
        log("   Scripts de la page : syntaxe OK (%d scripts, %s)" % (len(codes), methode))
        return page
    sortie, dernier = [], 0
    for i, m in enumerate(blocs):
        if i in erreurs:
            sortie.append(page[dernier:m.start()])
            sortie.append("<!-- script écarté : erreur de syntaxe -->")
            dernier = m.end()
    sortie.append(page[dernier:])
    for i, msg in sorted(erreurs.items()):
        code = codes[i]
        lignes = code.split("\n")
        nom = os.path.join(DOSSIER_DIAG, "_script_invalide_%d.js" % (i + 1))
        try:
            os.makedirs(DOSSIER_DIAG, exist_ok=True)
            with open(nom, "w", encoding="utf-8", newline="\n") as f:
                f.write(code)
        except OSError:
            nom = "(non enregistré)"
        log("   ⚠️  script écarté (%d caractères, %d lignes) : %s" % (len(code), len(lignes), msg))
        log("      début  : %s" % next((l.strip() for l in lignes if l.strip()), "")[:150])
        log("      code enregistré dans : %s" % nom)
    log("   (contrôle : %s)" % methode)
    return "".join(sortie)


def staffing_du_perimetre(ds, niveau, valeur):
    """Carte réseau : staffing (DIM_GEST) des agences du périmètre du fichier uniquement."""
    if not hasattr(ds, "get_staffing_toutes"):
        return None
    try:
        tout = ds.get_staffing_toutes()
        org = ds.organisation_lookup.reset_index()
        col_niv = {"dr": "Libellé Délégation Régionale", "drpp": "Libellé DRPP"}.get(niveau)
        if col_niv and col_niv in org.columns:
            org = org[org[col_niv] == valeur]
        codes = {ds._code_agence_cle(c) for c in org.iloc[:, 0]}
        out = {k: v for k, v in tout.items() if k in codes}
        log("      staffing des agences : %d agence(s)" % len(out))
        return out
    except Exception as e:
        log("      staffing des agences : ignoré (%s)" % str(e)[:120])
        return None


def staffing_excel_du_perimetre(ds, niveau, valeur):
    """Bouton « Excel » du staffing : classeur du périmètre du fichier, en base64."""
    if not hasattr(ds, "exporter_staffing"):
        return None
    import base64
    try:
        f = {niveau: valeur} if niveau in ("dr", "drpp") else {}
        return base64.b64encode(ds.exporter_staffing(**f).getvalue()).decode("ascii")
    except Exception as e:
        log("      staffing des agences : ignoré (%s)" % str(e)[:120])
        return None


def synthese_ba_du_perimetre(ds, niveau, valeur):
    """Synthèse Bancassurance (Total, DRPP, UC, agences) pour tout le périmètre du fichier."""
    if not hasattr(ds, "get_synthese_bancassurance"):
        return None
    filtre = {"dr": valeur} if niveau == "dr" else ({"drpp": valeur} if niveau == "drpp" else {})
    try:
        d = ds.get_synthese_bancassurance(**filtre)
    except Exception as e:
        log("      synthèse bancassurance : ignorée (%s)" % str(e)[:120])
        return None
    for l in d.get("lignes", []):
        for v in l["v"].values():
            for k, x in list(v.items()):
                if isinstance(x, float):
                    v[k] = round(x, 1) if k == "tro" else int(round(x))
    log("      synthèse bancassurance : %d lignes" % len(d.get("lignes", [])))
    return d


def synthese_du_perimetre(ds, niveau, valeur):
    """Synthèse des objectifs commerciaux (Globale / CLIPRI / CLIPRO) pour tout le périmètre du fichier : DRPP, UC, agences, gestionnaires.
    Calculée une fois ici ; la page la lit ensuite sans serveur et fabrique elle-même le fichier Excel à trois feuilles."""
    if not hasattr(ds, "get_synthese_objectifs"):
        log("      synthèse des objectifs : non incluse (installer_gestionnaire.py non installé)")
        return None
    filtre = {"dr": valeur} if niveau == "dr" else ({"drpp": valeur} if niveau == "drpp" else {})
    res = {}
    for marche in ("", "CLIPRI", "CLIPRO"):
        try:
            d = ds.get_synthese_objectifs(marche=marche or None, **filtre)
        except Exception as e:
            log("      synthèse des objectifs (%s) : ignorée (%s)" % (marche or "Globale", str(e)[:100]))
            continue
        for l in d.get("lignes", []):                           # arrondis : fichier plus léger
            for v in l["v"].values():
                for k, x in list(v.items()):
                    if isinstance(x, float):
                        v[k] = round(x, 1) if k == "tro" else int(round(x))
        res[marche] = d
    if res:
        log("      synthèse des objectifs : %d lignes (Globale)" % len(res.get("", {}).get("lignes", [])))
    return res or None


GEST_INDICATEURS = ["EER", "PPI", "PPO", "CMLT", "INTELAK", "LEASING"]
GEST_VUES = ["global", "eer", "stock"]
GEST_PRODUITS = ["START", "DYNAMIC", "SIGNATURE"]


def _arrondi(o):
    if isinstance(o, float):
        return round(o, 2)
    if isinstance(o, dict):
        return {k: _arrondi(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_arrondi(v) for v in o]
    return o


def gestionnaires_du_perimetre(ds, niveau, valeur, marches_noms, dossier=None):
    """Filtre « Gestionnaire » de la version légère : pour chaque gestionnaire du périmètre × chaque marché (Global, CLIPRI, CLIPRO, TPE, PL),
    on calcule à l'avance les réponses des trois dashboards concernés (Dépôts & Engagements, Objectifs commerciaux, Focus forfaits).
    La page les relit ensuite sans serveur. Les corps identiques sont stockés une seule fois, le tout est compressé (gzip + base64)."""
    import gzip, base64, unicodedata as ud
    if not hasattr(ds, "gest_options_detaillees"):
        log("      gestionnaires : non inclus (installer_gestionnaire.py non installé ou à mettre à jour)")
        return None
    kw = {niveau: valeur} if niveau in ("dr", "drpp") else {}
    try:
        opts = ds.gest_options_detaillees(**kw)
    except Exception as e:
        log("      gestionnaires : ignorés (%s)" % str(e)[:120])
        return None
    if not opts:
        return None
    nfc = lambda t: ud.normalize("NFC", str(t))
    fichier = None
    if dossier:
        nom_v = re.sub(r"[^A-Za-z0-9]+", "_", ud.normalize("NFKD", str(valeur or "national")).encode("ascii", "ignore").decode())
        fichier = cache_reutilisable(dossier, "_cache_gest_" + nom_v + "_%s.b64", datetime.date.today().strftime("%Y%m%d"))
        if os.path.exists(fichier):
            try:
                with open(fichier, "r", encoding="ascii") as fh:
                    z = fh.read()
                log("      gestionnaires : calcul déjà fait réutilisé (%s)" % os.path.basename(fichier))
                return z
            except Exception:
                pass
    marches = [""] + [m for m in marches_noms if m] + ["__FLAG_TPE__", "__FLAG_PL__"]
    t0 = time.time()
    log("      gestionnaires : %d gestionnaire(s) × %d marchés à pré-calculer…" % (len(opts), len(marches)))
    corps, index, cle_corps = [], {}, {}
    erreurs = {}

    def ranger(cle, fonction, **kw2):
        try:
            res = fonction(**kw2)
        except Exception as e:
            erreurs[str(e)[:90]] = erreurs.get(str(e)[:90], 0) + 1
            return
        txt = json.dumps(_arrondi(res), ensure_ascii=False, separators=(",", ":"), default=str)
        i = cle_corps.get(txt)
        if i is None:
            i = cle_corps[txt] = len(corps)
            corps.append(txt)
        index[cle] = i

    for n, o in enumerate(opts, 1):
        g = o["code"]
        for m in marches:
            mk = nfc(m)
            base = dict(marche=m or None, gest=g)
            ranger("encours-depots|%s|%s|" % (g, mk), ds.compat_encours_depots, **base)
            ranger("tendances-hebdo|%s|%s|" % (g, mk), ds.compat_tendances_hebdo, **base)
            ranger("tendances-mensuelles|%s|%s|" % (g, mk), ds.compat_tendances_mensuelles, **base)
            ranger("tendances-rubriques|%s|%s|" % (g, mk), ds.compat_tendances_rubriques, **base)
            ranger("tendances-engagements|%s|%s|" % (g, mk), ds.compat_tendances_engagements, **base)
            ranger("perf-commerciale|%s|%s|" % (g, mk), ds.compat_perf_commerciale, **base)
            if not m and hasattr(ds, "compat_intensite_relationnelle"):          # intensité relationnelle : pas de dimension marché
                ranger("intensite-relationnelle|%s||" % g, ds.compat_intensite_relationnelle, gest=g)
            for ind in GEST_INDICATEURS:
                ranger("tendance-commerciale|%s|%s|%s" % (g, mk, ind), ds.compat_tendance_commerciale, indicateur=ind, **base)
            for vue in GEST_VUES:
                ranger("packs|%s|%s|%s" % (g, mk, vue), ds.compat_packs, vue=vue, **base)
                if hasattr(ds, "get_packs_anciens_tro"):
                    ranger("packs-anciens-tro|%s|%s|%s" % (g, mk, vue), ds.get_packs_anciens_tro, vue=vue, **base)
                for pr in GEST_PRODUITS:
                    ranger("packs-tendance|%s|%s|%s:%s" % (g, mk, pr, vue), ds.compat_packs_tendance, produit=pr, vue=vue, **base)
        if n % 50 == 0:
            log("         %d / %d gestionnaires (%.0f s)" % (n, len(opts), time.time() - t0))
    if erreurs:
        log("      gestionnaires : réponses ignorées -> %s" % "; ".join("%s (×%d)" % kv for kv in list(erreurs.items())[:4]))
    paquet = json.dumps({"o": opts, "r": index, "b": corps}, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    z = base64.b64encode(gzip.compress(paquet, 9)).decode("ascii")
    log("      gestionnaires : %d gestionnaires, %d réponses (%d distinctes), %.1f Mo compressés, %.0f s" % (
        len(opts), len(index), len(corps), len(z) / 1048576.0, time.time() - t0))
    if fichier:
        try:
            with open(fichier, "w", encoding="ascii") as fh:
                fh.write(z)
        except Exception:
            pass
    return z



def tendances_packs_reference(ds, niveau, valeur, marches_noms):
    """Courbes « Tendance hebdomadaire » de Focus forfaits calculées par COMPASS lui-même pour tout le périmètre du fichier
    (3 produits × 3 vues × marchés) : la page les rend telles quelles, donc exactement les mêmes chiffres que l'application."""
    if not hasattr(ds, "get_packs_tendance"):
        return None
    filtre = {niveau: valeur} if niveau in ("dr", "drpp") else {}
    r = {}
    for m in [""] + [x for x in marches_noms if x] + ["__FLAG_TPE__", "__FLAG_PL__"]:
        for pr in GEST_PRODUITS:
            for vue in GEST_VUES:
                try:
                    res = ds.get_packs_tendance(produit=pr, vue=vue, marche=m or None, **filtre)
                except Exception as e:
                    log("      tendance forfaits (%s/%s/%s) : ignorée (%s)" % (pr, vue, m, str(e)[:80]))
                    continue
                r["%s|%s|%s" % (pr, vue, m)] = _arrondi(res)
    out = {"r": r}
    out.update(filtre)
    log("      tendances Focus forfaits : %d courbes exactes" % len(r))
    return out


def export_eer_du_perimetre(ds, niveau, valeur):
    """Bouton « Télécharger » du Focus forfaits : Focus hebdo packs (Global, CLIPRI, CLIPRO) déjà construit pour le périmètre
    du fichier. Version légère : PAS de téléchargement pour le Focus EER ni pour l'Efficacité opérationnelle / QS."""
    import gzip, base64, importlib
    mod = None
    for nom in ("dashboards.telechargement_eer", "telechargement_eer"):
        try:
            mod = importlib.import_module(nom)
            break
        except ImportError:
            continue
    if mod is None or not hasattr(mod, "rapport_focus_packs_leger"):
        return None
    try:
        t0 = time.time()
        P = {"feuilles": [], "manquantes": [], "hierarchie": getattr(mod, "COLONNE_NIVEAU", {}),
             "marche": getattr(mod, "COLONNES_MARCHE", []), "rapportPacks": mod.rapport_focus_packs_leger(ds, niveau, valeur)}
        brut = json.dumps(P, ensure_ascii=False, separators=(",", ":"), default=str).encode("utf-8")
        z = base64.b64encode(gzip.compress(brut, 9)).decode("ascii")
        log("      Focus hebdo packs (téléchargement Focus forfaits) : %.2f Mo compressés (%.0f s)" % (len(z) / 1048576.0, time.time() - t0))
        return z
    except Exception as e:
        log("      Focus hebdo packs : ignoré (%s)" % str(e)[:150])
        return None


def ecrire(base, data, dossier, libelle, nom=None):
    corps = js_securise(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    inj = ('<meta charset="utf-8">\n<style>#telech-eer,#telech-ouvertures{display:none!important}</style>\n'
           '<script id="compass-leger-donnees" type="application/json">%s</script>\n<script>\n%s\n</script>'
           % (corps, SHIM))       # version légère : pas de téléchargement Focus EER ni Efficacité opérationnelle / QS
    if re.search(r"<head[^>]*>", base, flags=re.I):
        page = re.sub(r"(<head[^>]*>)", lambda m: m.group(1) + "\n" + inj, base, count=1, flags=re.I)
    else:
        page = inj + base
    chemin = os.path.join(dossier, nom or nom_fichier(libelle, data["meta"]["semaine"]))
    with open(chemin, "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    return chemin, os.path.getsize(chemin)


# ----------------------------------------------------------------------------
def _remplacement_robuste():
    """os.replace tolérant : sur un partage réseau, l'antivirus ou la synchronisation verrouillent
    parfois le fichier (« Accès refusé »). On réessaie, puis on copie ; en dernier recours on abandonne
    seulement la sauvegarde du cache, sans interrompre le calcul."""
    import shutil
    vrai = os.replace

    def sur(src, dst, *a, **k):
        for essai in range(6):
            try:
                return vrai(src, dst, *a, **k)
            except PermissionError:
                time.sleep(0.5 * (essai + 1))
        try:
            shutil.copyfile(src, dst)
            try:
                os.remove(src)
            except OSError:
                pass
        except Exception as e:
            log("   ⚠️  Sauvegarde du cache impossible (%s) : le calcul continue, la reprise sera partielle." % e)
            try:
                os.remove(src)
            except OSError:
                pass
    os.replace = sur


def main():
    os.environ.setdefault("COMPASS_PRECHAUFFAGE_GEST", "0")          # pas de préchauffage de l'app pendant la génération
    _remplacement_robuste()
    ap = argparse.ArgumentParser(description="COMPASS léger : une page HTML autonome par DRPP")
    ap.add_argument("--lister", action="store_true", help="liste les DR / DRPP et s'arrête")
    ap.add_argument("--drpp", nargs="+", help="ne générer que ces DRPP (nom exact ou partie du nom)")
    ap.add_argument("--racine", default=RACINE_DRPP, help="racine des dossiers DRPP (un fichier par DRPP est déposé dans DRPP_<NOM>\\PIL_HEBDO\\COMPASS S<sem>)")
    ap.add_argument("--deposer-drpp", action="store_true", help="déposer aussi chaque fichier dans le dossier de sa DRPP (DRPP_<NOM>\\PIL_HEBDO\\COMPASS S<sem>) ; par défaut, tout reste dans --sortie (COMPASS_leger)")
    ap.add_argument("--local", action="store_true", help="(conservé pour compatibilité : c'est désormais le comportement par défaut)")
    ap.add_argument("--par", choices=["drpp", "dr"], default="drpp", help="un fichier par DRPP (défaut) ou par délégation régionale (--par dr)")
    ap.add_argument("--national", action="store_true", help="un seul fichier couvrant tout le périmètre")
    ap.add_argument("--sortie", default=os.path.join(BASE, "COMPASS_leger"), help="dossier de sortie")
    ap.add_argument("--test", action="store_true", help="ne génère que le premier périmètre")
    ap.add_argument("--sans-autres-ecrans", action="store_true", help="ne pas inclure les autres écrans de COMPASS (plus rapide, 4 écrans seulement)")
    ap.add_argument("--utilisateur", default="", help="login COMPASS sans restriction de périmètre (sinon détecté automatiquement)")
    ap.add_argument("--sans-agences", action="store_true", help="autres écrans : ne pas pré-calculer le filtre par agence (génération bien plus rapide, fichier plus léger)")
    ap.add_argument("--sans-gestionnaires", action="store_true", help="ne pas inclure le filtre Gestionnaire (fichier plus léger et génération plus rapide)")
    ap.add_argument("--exclure", nargs="*", default=[], help="mots à exclure des endpoints des autres écrans (ex. --exclure carte multiperf)")
    ap.add_argument("--annee", type=int, default=datetime.date.today().year, help="année N (défaut : année en cours)")
    ap.add_argument("--date-semaine", dest="date_semaine", default=None, metavar="JJ/MM/AAAA", help="impose la date « Au … » des écrans hebdo")
    a = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    if hashlib.sha256(SHIM.encode("utf-8")).hexdigest() != SHIM_SHA256:
        print("❌ Ce script a été modifié ou abîmé (ouverture dans un éditeur ?). Redemandez le fichier d'origine.")
        sys.exit(2)

    os.chdir(BASE)
    global DOSSIER_DIAG
    DOSSIER_DIAG = a.sortie
    if BASE not in sys.path:
        sys.path.insert(0, BASE)
    t0 = time.time()
    log("Chargement des données COMPASS (peut prendre 1 à 2 minutes)…")
    ex = charger_exporter()
    app = auth = None
    sessions = []
    if a.lister or a.sans_autres_ecrans:
        from data_service import DataService
        ds = DataService()
    else:
        app, auth = ex.charger_app()
        sessions = trouver_sessions(ex, app, auth, a.utilisateur)
        if not sessions:
            print("⚠️  Aucune session ouverte : les autres écrans ne seront PAS inclus (4 écrans seulement). Utilise --utilisateur LOGIN.")
        try:
            from partage import data_service as ds
        except Exception:
            from data_service import DataService
            ds = DataService()

    org = ds.organisation_lookup.reset_index()
    drs = sorted(org["Libellé Délégation Régionale"].dropna().unique())
    drpps = sorted(org["Libellé DRPP"].dropna().unique())
    if a.lister:
        for d in drs:
            print("DR   :", d)
        for d in drpps:
            print("DRPP :", d)
        return

    S = charger_sources(ds)
    # feuilles gestionnaire lues TOUT DE SUITE, tant que la mémoire est libre (plus tard, après le calcul des autres écrans,
    # la lecture des gros classeurs peut échouer : « memory allocation of … bytes failed »)
    if hasattr(ds, "gest_preparer_tout") and not a.sans_gestionnaires:
        t1 = time.time()
        log("Lecture des feuilles gestionnaire…")
        try:
            log("   %d feuille(s) gestionnaire prête(s) (%.0f s)" % (len(ds.gest_preparer_tout()), time.time() - t1))
        except Exception as e:
            log("   ⚠️  feuilles gestionnaire indisponibles : %s" % str(e)[:150])
    import gc
    gc.collect()
    dr_de_drpp = {r["Libellé DRPP"]: r["Libellé Délégation Régionale"] for _, r in org.drop_duplicates("Libellé DRPP").iterrows()}
    base = page_de_base(ex)
    if S["dep12"] is None or S["depn"] is None:
        print("❌ Feuilles de dépôts introuvables : arrêt.")
        sys.exit(1)

    if a.national:
        cibles = [(None, "National")]
    elif a.par == "dr":
        cibles = [("dr", d) for d in drs]
    else:
        cibles = [("drpp", d) for d in drpps]
    if a.drpp:
        mots = [norm(x) for x in a.drpp]
        cibles = [c for c in cibles if c[0] and any(m in norm(c[1]) for m in mots)]
        if not cibles:
            print("❌ Aucune DRPP/DR ne correspond à :", a.drpp, "— utilisez --lister")
            sys.exit(1)
    if a.test:
        cibles = cibles[:1]

    os.makedirs(a.sortie, exist_ok=True)
    log("\nGénération de %d fichier(s) dans %s" % (len(cibles), a.sortie))
    ok, vides = 0, []
    for niveau, valeur in cibles:
        data = construire(ds, S, niveau, valeur, a.annee)
        if data is None:
            vides.append(valeur)
            continue
        if sessions:
            sess = session_pour(ex, sessions, niveau, valeur, dr_de_drpp)
            if sess is None:
                log("  ⚠️  Aucun compte ne couvre %s : fichier avec 4 écrans seulement (utilise --utilisateur avec un compte national)." % valeur)
            else:
                log("  Autres écrans de COMPASS pour %s (compte %s)…" % (valeur, sess.login))
                data["snap"] = instantane(ex, app, sess, niveau, valeur, a.exclure, data["meta"], a.sans_agences, a.sortie)
                log("      %d écrans pré-calculés" % len(data["snap"]["e"]))
                filtre = ({niveau: valeur} if niveau in ("dr", "drpp") else {})
                for voie, cle in (("digital", "eerDigital"), ("agence", "eerAgence")):
                    dg = {}
                    for ch in ("/api/eer", "/api/eer-activation"):
                        try:
                            st, txt = sess.get("/api/voie-" + voie + ch, filtre)
                            if st == 200:
                                dg[ch] = json.loads(txt)
                        except Exception as e:
                            log("      Focus EER %s (%s) : ignoré (%s)" % (voie, ch, str(e)[:100]))
                    if voie == "digital":
                        try:
                            st, txt = sess.get("/api/eer-digital", filtre)
                            if st == 200:
                                dg["/api/eer-digital"] = json.loads(txt)
                        except Exception:
                            pass
                    if dg:
                        data[cle] = dg
                        log("      Focus EER %s : %d écran(s)" % (voie, len(dg)))
        gc.collect()
        data["synthese"] = synthese_du_perimetre(ds, niveau, valeur)
        data["syntheseBA"] = synthese_ba_du_perimetre(ds, niveau, valeur)
        data["staff"] = staffing_du_perimetre(ds, niveau, valeur)
        data["staffXlsx"] = staffing_excel_du_perimetre(ds, niveau, valeur)
        ex_eer = export_eer_du_perimetre(ds, niveau, valeur)
        if ex_eer:
            data["exportEER"] = ex_eer
        data["ptref"] = tendances_packs_reference(ds, niveau, valeur, [m for m in (data.get("mk") or []) if isinstance(m, str)])
        if not a.sans_gestionnaires:
            gz = gestionnaires_du_perimetre(ds, niveau, valeur, [m for m in (data.get("mk") or []) if isinstance(m, str)], a.sortie)
            if gz:
                data["gest"] = gz
        data["meta"]["dateSemaine"] = date_semaine(sess if sessions else None, data["meta"]["semaine"], a.annee, a.date_semaine)
        try:                                   # écart entre la date COMPASS et le dimanche ISO : sert aux autres semaines (ex. Intensité S46)
            j, mo, y = (int(x) for x in data["meta"]["dateSemaine"].split("/"))
            data["meta"]["decalSem"] = (datetime.date(y, mo, j) - datetime.date.fromisocalendar(int(a.annee), int(data["meta"]["semaine"]), 7)).days
        except Exception:
            data["meta"]["decalSem"] = 5
        dest, nom = a.sortie, None
        if niveau == "drpp" and a.deposer_drpp and not a.local:
            d, pb = dossier_drpp(a.racine, valeur, data["meta"]["semaine"])
            if d:
                dest, nom = d, nom_fichier_drpp(valeur, data["meta"]["semaine"])
            else:
                log("  ⚠️  %s : %s -> fichier déposé dans %s" % (valeur, pb, a.sortie))
        chemin, taille = ecrire(base, data, dest, valeur, nom)
        ok += 1
        log("  ✓ %s  %.1f Mo  (%d agences)\n      -> %s" % (os.path.basename(chemin), taille / 1048576.0, len(data["ag"]), os.path.dirname(chemin)))
    log("\nTerminé : %d fichier(s) en %.0f s." % (ok, time.time() - t0))
    if vides:
        log("Sans donnée (ignorées) : %s" % ", ".join(map(str, vides)))
    log("Dossier : %s" % a.sortie)


if __name__ == "__main__":
    main()
