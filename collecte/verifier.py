"""Contrôles avant publication. Un seul échec bloque la mise en ligne."""
import json, re, sys
from pathlib import Path
from urllib.parse import urlsplit
R = Path(__file__).resolve().parents[1]
D = R / 'donnees'
pb = []
def exige(c, m):
    if not c: pb.append(m)
index = json.loads((D / 'index.json').read_text(encoding='utf-8'))
lignes = index['lignes'] + json.loads((D / 'index-organisations.json').read_text(encoding='utf-8'))['lignes']
ids = {l[0] for l in lignes}
exige(len(ids) == len(lignes), 'Identifiants en double dans l’index')
n, orphelines = 0, 0
for p in sorted((D / 'fiches').glob('*.json')):
    t = p.read_text(encoding='utf-8')
    for m in re.finditer(r'[\w.+-]+@[\w-]+\.[a-z]{2,}', t): pb.append(f'Courriel dans {p.name} : {m[0]}')
    for m in re.finditer(r'(?<![\d-])0[1-9](?:[ .]\d\d){4}(?!\d)', t): pb.append(f'Téléphone dans {p.name} : {m[0]}')
    for id, f in json.loads(t).items():
        n += 1
        exige(f.get('n') and f.get('s'), f'Fiche sans nom ou résumé : {id}')
        for l in f.get('liens', []): exige(urlsplit(l[1]).scheme in ('https', 'http') and ' ' not in l[1].strip(), f'Lien invalide : {id} {l[1][:80]}')
        for r in f.get('r', []): orphelines += r[2] not in ids
exige(n == len(ids), f'{n} fiches pour {len(ids)} lignes d’index')
exige(not orphelines, f'{orphelines} relations orphelines')
etapes = {'enquête', 'information judiciaire', 'témoin assisté', 'mise en examen', 'renvoi devant un tribunal', 'condamnation non définitive', 'condamnation définitive', 'relaxe', 'non-lieu', 'classement sans suite', 'prescription',
          'convention judiciaire d’intérêt public', 'sanction administrative', 'sanction administrative contestée', 'sanction administrative définitive', 'sanction annulée', 'irrégularité constatée', 'suite inconnue', 'aucune procédure', 'partie plaignante', 'autorité'}
for p in sorted((D / 'fiches').glob('*.json')):
    for id, f in json.loads(p.read_text(encoding='utf-8')).items():
        # chaque information vient d'un registre nommé ou d'un lien : une fiche sans relation ni lien ni source est refusée
        exige(f.get('liens') or f.get('r') or f.get('gros') or f.get('comptes') or f.get('dossier') or f.get('mandats') or f.get('pres'), f'Fiche sans aucune source : {id}')
for p in sorted((R / 'redaction' / 'dossiers').glob('*.json')):
    d = json.loads(p.read_text(encoding='utf-8')); S = {s['n'] for s in d['sources']}
    for k in ('titre', 'domaine', 'date', 'accroche', 'resume', 'procedure', 'chronologie', 'acteurs', 'sources', 'limites', 'verifie_le'): exige(d.get(k), f'{p.name} : champ {k} manquant')
    for bloc in d['resume'] + d['chronologie'] + d.get('faits', []) + d.get('reponses', []):
        exige(bloc.get('s') and set(bloc['s']) <= S, f"{p.name} : affirmation sans source : {bloc['t'][:60]}")
    for a in d['acteurs']:
        exige(a['etape'] in etapes, f"{p.name} : étape inconnue {a['etape']}")
        exige(a.get('type') != 'personne' or d.get('accord_editeur'), f"{p.name} : {a['nom']} est une personne physique, accord de l’éditeur requis")
    for s in d['sources']: exige(s['url'].startswith('https://') and s.get('consulte_le'), f"{p.name} : source {s['n']} incomplète")
print(f'{n} fiches contrôlées, {len(pb)} problème(s)')
for x in pb[:40]: print(' -', x)
sys.exit(bool(pb))
