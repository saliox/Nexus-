"""Pages complètes de chaque dossier, lisibles sans JavaScript, partageables et indexables. Flux Atom des nouveautés et plan du site.
L'adresse suit le nom du dépôt : un renommage n'oblige à rien modifier."""
import json, os, re
from datetime import date
from html import escape
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
DEPOT = os.environ.get('GITHUB_REPOSITORY', 'saliox/Nexus-')
BASE = f"https://{DEPOT.split('/')[0].lower()}.github.io/{DEPOT.split('/')[1]}/"
MOIS = 'janvier février mars avril mai juin juillet août septembre octobre novembre décembre'.split()
e = lambda s: escape(str(s), quote=True)


def jour(d):
    p = (d or '').split('-')
    if len(p) < 2: return p[0]
    m = MOIS[int(p[1]) - 1]
    return f'{m} {p[0]}' if len(p) == 2 else f"{'1er' if p[2] == '01' else int(p[2])} {m} {p[0]}"


def euros(v):
    for d, u in ((1e9, 'milliard'), (1e6, 'million')):
        if v >= d: x = v / d; return f"{x:.{2 if x < 10 else 1 if x < 100 else 0}f}".rstrip('0').rstrip('.').replace('.', ',') + f" {u}{'s' if x >= 2 else ''} d’euros" if x < 100 else f"{x:.0f} {u}s d’euros"
    return f'{v:,.0f} €'.replace(',', ' ')


def coquille(titre, description, adresse, corps, h='../', extra=''):
    return f'''<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(titre)} | Nexus</title><meta name="description" content="{e(description)}"><link rel="canonical" href="{BASE}{adresse}"><meta property="og:type" content="article"><meta property="og:site_name" content="Nexus"><meta property="og:title" content="{e(titre)}"><meta property="og:description" content="{e(description)}"><meta property="og:url" content="{BASE}{adresse}"><meta property="og:image" content="{BASE}app/icone-512.png"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self'; img-src 'self'; font-src 'self'; form-action 'none'; base-uri 'none'"><meta name="referrer" content="no-referrer">{extra}<link rel="alternate" type="application/atom+xml" title="Nouveautés de Nexus" href="{h}atom.xml"><link rel="icon" href="{h}app/icone.svg"><link rel="stylesheet" href="{h}app/style.css"></head><body><header class="haut"><a class="logo" href="{h}">Nexus</a><span class="indep">Site citoyen indépendant</span></header><main>
{corps}
</main></body></html>
'''


def dossier(nom, d):
    ap = lambda s: ''.join(f' <a class="ap" href="#s{n}" aria-label="Source {n}">{n}</a>' for n in s or [])
    bloc = lambda b: f"<p>{e(b['t'])}{ap(b.get('s'))}</p>"
    montants = any(a.get('montant') for a in d['acteurs'])
    lien = lambda a: f"../#/fiche/{e(a['id'])}"
    lignes = ''.join(f"<tr><td data-l=\"Acteur\"><a href=\"{lien(a)}\">{e(a['nom'])}</a></td><td data-l=\"Rôle\">{e(a['role'])}</td><td data-l=\"Étape\">{e(a['etape'])}</td>" + (f"<td class=\"num\" data-l=\"Montant\">{euros(a['montant']) if a.get('montant') else 'Non documenté'}</td>" if montants else '') + '</tr>' for a in d['acteurs'])
    reponses = ''.join(f"<p><b>{e(r['de'])}</b> : {e(r['t'])}{ap(r.get('s'))}</p>" for r in d.get('reponses', [])) or '<p>Aucune réponse relevée dans les documents consultés.</p>'
    return f'''<article class="fiche"><span class="onglet">{e(d['domaine'])}</span><h1>{e(d['titre'])}</h1>
<dl class="etat"><div><dt>Procédure</dt><dd>{e(d['procedure'])}</dd></div><div><dt>Preuve</dt><dd>{e(d['preuve'])}</dd></div><div><dt>Consulté</dt><dd>{jour(d['verifie_le'])}</dd></div></dl>
{''.join(map(bloc, d['resume']))}
<p class="actions"><a class="bouton" href="../#/fiche/dossier-{e(nom)}">Ouvrir dans le réseau</a></p>
<h2>Chronologie</h2><ol class="chrono">{''.join(f"<li><b>{jour(c['d'])}</b>{e(c['t'])}{ap(c.get('s'))}</li>" for c in d['chronologie'])}</ol>
{'<h2>Ce que disent les documents</h2>' + ''.join(map(bloc, d['faits'])) if d.get('faits') else ''}
<h2>Qui est concerné, et à quel titre</h2><div class="cadre" tabindex="0" role="region" aria-label="Tableau"><table class="empile"><thead><tr><th>Acteur</th><th>Rôle</th><th>Étape le concernant</th>{'<th class="num">Montant</th>' if montants else ''}</tr></thead><tbody>{lignes}</tbody></table></div>
<h2>Réponses des intéressés</h2>{reponses}
<h2>Ce qu’on ne sait pas</h2><ul>{''.join(f'<li>{e(l)}</li>' for l in d['limites'])}</ul>
<h2>Sources</h2><ol class="sources">{''.join(f"""<li id="s{s['n']}" value="{s['n']}"><a href="{e(s['url'])}" rel="noopener">{e(s['titre'])}</a>. {e(s['editeur'])}{', ' + jour(s['date']) if s.get('date') else ''}. {'Source primaire' if s.get('primaire') else 'Source secondaire'}{', ' + e(s['lecture']) if s.get('lecture') else ''}. Consultée le {jour(s['consulte_le'])}.</li>""" for s in d['sources'])}</ol>
{'<h2>Corrections</h2><ul>' + ''.join(f"<li>{jour(c['d'])} : {e(c['t'])}</li>" for c in d['corrections']) + '</ul>' if d.get('corrections') else ''}
<p class="note">Un lien montre un fait documenté. Il ne prouve ni complicité ni faute. <a href="../pages/mentions.html">Droit de réponse</a></p></article>'''


def publier(sortie=RACINE):
    L = [(p.stem, json.loads(p.read_text(encoding='utf-8'))) for p in sorted((RACINE / 'redaction' / 'dossiers').glob('*.json'))]
    L.sort(key=lambda x: (x[1]['date'], x[0]), reverse=True)
    D = sortie / 'dossiers'; D.mkdir(exist_ok=True); garder = {f'{n}.html' for n, _ in L} | {'index.html'}
    for p in D.glob('*.html'):
        if p.name not in garder: p.unlink()  # un dossier retiré disparaît aussi de sa page
    for n, d in L:
        resume = re.sub(r'\s+', ' ', d['resume'][0]['t'])
        (D / f'{n}.html').write_text(coquille(d['titre'], resume[:300], f'dossiers/{n}.html', dossier(n, d), extra=f"<meta property=\"article:modified_time\" content=\"{d['verifie_le']}\">"), encoding='utf-8')
    liste = ''.join(f"<li><h2><a href=\"{n}.html\">{e(d['titre'])}</a></h2><p>{e(d['accroche'])}</p><p class=\"note\">{e(d['domaine'])}. {e(d['procedure'])}. Sources consultées le {jour(d['verifie_le'])}.</p></li>" for n, d in L)
    (D / 'index.html').write_text(coquille('Affaires et dossiers', f'{len(L)} dossiers rédigés à partir de documents publics, avec leurs sources et le stade exact de chaque procédure.', 'dossiers/', f'<h1>Affaires et dossiers</h1><p class="intro">{len(L)} dossiers, du plus récent au plus ancien. L’étape de la procédure et la date de vérification sont toujours indiquées.</p><ul class="liste">{liste}</ul>'), encoding='utf-8')
    recents = sorted(L, key=lambda x: (x[1]['verifie_le'], x[1]['date'], x[0]), reverse=True)[:30]
    maj = max((d['verifie_le'] for _, d in L), default=date.today().isoformat())
    (sortie / 'atom.xml').write_text('<?xml version="1.0" encoding="utf-8"?>\n' + f'<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="fr"><title>Nexus : dossiers publiés et revus</title><id>{BASE}</id><link href="{BASE}"/><link rel="self" href="{BASE}atom.xml"/><updated>{maj}T00:00:00Z</updated><author><name>Nexus</name></author>' + ''.join(
        f"<entry><title>{e(d['titre'])}</title><id>{BASE}dossiers/{n}.html</id><link href=\"{BASE}dossiers/{n}.html\"/><updated>{d['verifie_le']}T00:00:00Z</updated><summary>{e(d['accroche'])} {e(d['procedure'])}.</summary></entry>" for n, d in recents) + '</feed>\n', encoding='utf-8')
    pages = ['', 'dossiers/', *(f'dossiers/{n}.html' for n, _ in L), 'pages/methode.html', 'pages/corrections.html', 'pages/mentions.html']
    (sortie / 'sitemap.xml').write_text('<?xml version="1.0" encoding="utf-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>{BASE}{p}</loc></url>' for p in pages) + '</urlset>\n', encoding='utf-8')
    return len(L)


if __name__ == '__main__': print(publier(), 'dossiers publiés en pages complètes')
