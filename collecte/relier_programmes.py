"""Programmes de 2024 et votes de la 17e législature, côte à côte. Les mesures sont relues et résumées à la main dans redaction/programmes.json, avec la page.
Les votes viennent des scrutins publics. Aucun verdict n'est calculé : le lecteur compare."""
import json
from pathlib import Path

FICHIER = Path(__file__).resolve().parent.parent / 'redaction' / 'programmes.json'


def programmes(F, V, ecrire):
    X = V.get('17') or {}
    if not X.get('groupes') or not FICHIER.exists(): return
    D = json.loads(FICHIER.read_text(encoding='utf-8')); rang = {s[0]: i for i, s in enumerate(X['scrutins'])}
    de = {g: p['id'] for p in D['programmes'] for g in p['groupes']}; ordre = {p['id']: i for i, p in enumerate(D['programmes'])}; sujets = []
    for s in D['sujets']:
        votes = []
        for v in s['votes']:
            i = rang.get(v['num'])
            if i is None: print('scrutin absent :', v['num']); continue
            _, quand, _, ok, *n = X['scrutins'][i][:7]
            if quand != v['date']: raise ValueError(f"Scrutin {v['num']} du {quand}, attendu le {v['date']}")
            G = [[g[0], F[g[0]]['n'], *g[2:5], de.get(g[0])] for g in X['groupes'][i] if g[0] in F and F[g[0]]['n'] != 'Non inscrit']
            votes.append({'num': v['num'], 'rang': i, 'date': quand, 'ok': ok, 'n': n[:3], 'texte': v['texte'], 'de': v['de'], 'src': v.get('src'), 'G': sorted(G, key=lambda g: (ordre.get(g[5], 9), g[1]))})
        if votes: sujets.append({**{k: s[k] for k in ('id', 'titre', 'positions')}, 'votes': votes})
    ecrire('programmes.json', {'lu_le': D['lu_le'], 'programmes': D['programmes'], 'sujets': sujets})
    for id, f in F.items():
        if f['t'] in ('parti', 'institution') and f.get('gpv'):
            if L := {de[g[0]] for g in f['gpv'] if g[0] in de}: f['prg'] = sorted(L)[0]
    print('programmes et votes :', len(sujets), 'sujets,', sum(len(s['votes']) for s in sujets), 'votes')


def libertes(F, V, constit, ecrire):
    """Lois sur la surveillance et les libertés : explication relue à la main (redaction/libertes.json), vote de chaque groupe et décision du Conseil constitutionnel."""
    f = FICHIER.with_name('libertes.json')
    if not f.exists(): return
    D = json.loads(f.read_text(encoding='utf-8')); rang = {leg: {s[0]: i for i, s in enumerate(x['scrutins'])} for leg, x in V.items()}; lois = []
    for l in D['lois']:
        leg, num = l['vote'].split('-'); i = rang.get(leg, {}).get(int(num)); v = None
        if i is None: print('scrutin absent :', l['vote'])
        else:
            _, quand, _, ok, *n = V[leg]['scrutins'][i][:7]
            if l['vote_date'] and quand != l['vote_date']: raise ValueError(f"Scrutin {l['vote']} du {quand}, attendu le {l['vote_date']}")
            v = [l['vote'], quand, ok, n[:3], sorted(([g[0], F[g[0]]['n'], *g[2:5]] for g in (V[leg].get('groupes') or {i: []})[i] if g[0] in F and F[g[0]]['n'] != 'Non inscrit'), key=lambda g: g[1])]
        lois.append({**{k: l[k] for k in ('id', 'nom', 'titre', 'date', 'statut', 'permet', 'retire')}, 'vote': v, 'cc': constit.get(l['decision']) or l.get('decision_lue')})
    ecrire('libertes.json', {'lu_le': D['lu_le'], 'sources': D['sources'], 'lois': sorted(lois, key=lambda l: l['date'], reverse=True)}); print('lois expliquées :', len(lois), ', sans vote :', sum(not l['vote'] for l in lois), ', sans décision :', [l['id'] for l in lois if not l['cc']])
