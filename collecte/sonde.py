"""Relevé d'échantillons (outil de développement, lancé à la main)."""
import json, re, urllib.parse
from pathlib import Path
from commun import telecharger, texte
R = {}
def essai(nom, f):
    try: R[nom] = f()
    except Exception as e: R[nom] = f'ECHEC {type(e).__name__} {e}'[:300]
J = lambda u: json.loads(texte(telecharger(u)))
essai('t1', lambda: texte(telecharger('https://static.data.gouv.fr/resources/resultats-du-premier-tour-de-lelection-presidentielle-2022-par-commune-et-par-departement/20220413-153306/01-resultats-france-entiere.csv'))[:3000])
def jeu(q, n=8):
    D = J('https://www.data.gouv.fr/api/1/datasets/?page_size=%d&q=%s' % (n, urllib.parse.quote(q)))['data']
    return [[d['id'], d['title'][:110], (d.get('organization') or {}).get('name'), [[r['title'][:60], r['format'], r['url'], r.get('filesize')] for r in d['resources'][:4]]] for d in D]
for q in ('presidentielle 2022 second tour', 'presidentielle 2017 tour', 'CNCCFP campagne', 'comptes campagne presidentielle'): essai(q, lambda: jeu(q))
def org(): return [[d['id'], d['title'][:100], d['last_modified'][:10], [[r['title'][:60], r['format'], r['url'], r.get('filesize')] for r in d['resources'][:4]]] for d in J('https://www.data.gouv.fr/api/1/datasets/?organization=534fff63a3a7292c64a77d67&page_size=40')['data']]
essai('org', org)
A = 'https://recherche-entreprises.api.gouv.fr/search?'
def chef(siren):
    r = J(A + urllib.parse.urlencode({'q': siren}))['results']; x = r[0] if r else {}
    return [siren, x.get('nom_complet'), [[d.get('nom'), d.get('prenoms'), d.get('date_de_naissance'), d.get('annee_de_naissance'), d.get('qualite')] for d in x.get('dirigeants', []) if d.get('type_dirigeant') == 'personne physique']]
essai('chefs', lambda: [chef(s) for s in ('775670417', '055804124', '056801046', '794661470', '342376332', '562024422', '572015246', '400628079', '378648992', '712049618', '320366446', '542077755', '552094633', '390139545')])
def niel():
    r = J(A + urllib.parse.urlencode({'nom_personne': 'NIEL', 'prenoms_personne': 'XAVIER', 'type_personne': 'dirigeant', 'date_naissance_personne_min': '1967-08-01', 'date_naissance_personne_max': '1967-08-31', 'per_page': 25}))
    return [r['total_results'], [[x['siren'], x['nom_complet'], x['nature_juridique'], x['etat_administratif'], x['categorie_entreprise'], x.get('activite_principale'), x.get('date_creation'), [[d.get('qualite'), d.get('date_de_naissance'), d.get('prenoms')] for d in x['dirigeants'] if 'NIEL' in (d.get('nom') or '')]] for x in r['results'][:25]]]
essai('niel', niel)
Path('sonde.json').write_text(json.dumps(R, ensure_ascii=False, indent=1)[:90000], encoding='utf-8')
