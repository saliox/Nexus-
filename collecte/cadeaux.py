"""Voyages, cadeaux et invitations déclarés par les parlementaires, avec le nom de celui qui paie. Registres officiels des deux assemblées, tous pays et tous partis."""
import re, subprocess, tempfile, time
from collections import defaultdict
from html import unescape

from commun import Recolte, iso, propre, sans_contact, slug, telecharger, texte

AN, SENAT = 'https://www.assemblee-nationale.fr/dyn/donsetvoyages/', 'https://www.senat.fr/fileadmin/cru-1797329324/Connaitre_le_Senat/Fiches_techniques/Deontologie/Liste_cadeaux_avantages_invitations.pdf'
SOURCE = {'titre': 'Voyages, dons et invitations déclarés par les députés et les sénateurs', 'editeur': 'Déontologue de l’Assemblée nationale et Comité de déontologie du Sénat', 'licence': 'Document public', 'url': AN + 'voyages', 'frequence': 'quotidienne'}
net = lambda h: propre(unescape(unescape(re.sub(r'<[^>]+>', ' ', h))).replace('\r', ' ').replace('\ufffd', ' ').replace('￫', ' '))
MOIS = r'(?:janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre)'


def tableau_an(html, genre):
    """[député, date, type, description, lieu, dates, payeur, valeur, adresse]"""
    out = []
    for q in re.findall(r'(?s)<tr>(.*?)</tr>', html):
        c = re.findall(r'(?s)<td[^>]*>(.*?)</td>', q); m = re.search(r'/deputes/(PA\d+)', q)
        if len(c) < 6 or not m: continue
        T = [net(x) for x in c]; adresse = AN + genre
        if genre == 'dons': out.append(['an-' + m[1], iso(T[1]), 'Cadeau ou invitation', T[2], '', '', T[4], T[3], adresse])
        else:
            d = re.search(rf'du (\d{{1,2}} {MOIS} \d{{4}})', T[3]); out.append(['an-' + m[1], iso(d[1]) if d else iso(T[1]), 'Voyage', T[6], T[2], T[3], T[5], '', adresse])
    return out


def assemblee():
    out = []
    for genre in ('voyages', 'dons'):
        for k in range(1, 400):
            L = tableau_an(texte(telecharger(f'{AN}{genre}?page={k}&limit=5', essais=2, delai=60)), genre)
            if not L or (out and L[0] in out): break
            out += L; time.sleep(.35)
    return out


CENTRES = {'date': 43, 'type': 99, 'nom': 168, 'objet': 318, 'lieu': 478, 'dates': 581, 'payeur': 687, 'valeur': 782}
ENTETE = {'Date de réception (*)', 'Type', 'Membre du Sénat', 'Description / Objet', 'Pays (Ville)', 'Dates et durée', 'Organisme extérieur', 'Valeur monétaire (**)'}

def tableau_senat(tsv):
    """Le tableau est un PDF : chaque bloc de texte est rangé dans la colonne et la ligne dont le centre est le plus proche."""
    B = defaultdict(list)
    for l in tsv.split('\n')[1:]:
        c = l.split('\t')
        if len(c) == 12 and c[0] == '5' and c[11].strip(): B[int(c[1]), int(c[2]), int(c[3])].append((float(c[7]), float(c[6]), float(c[8]), float(c[9]), c[11]))
    P = defaultdict(list)
    for (p, *_), M in B.items():
        lignes = defaultdict(list)
        for y, x, w, h, t in M: lignes[round(y)].append((x, w, h, t))
        G = []  # une ligne qui traverse deux colonnes est coupée au grand espace
        for y, L in sorted(lignes.items()):
            L.sort(); s = [L[0]]
            for m in L[1:]:
                if m[0] - s[-1][0] - s[-1][1] > 9: G.append((y, s)); s = []
                s.append(m)
            G.append((y, s))
        P[p].append(G)
    out = []
    for p, blocs in sorted(P.items()):
        A = sorted(y + L[0][2] / 2 for b in blocs for y, L in b if len(L) == 1 and re.fullmatch(r'\d{2}/\d{2}/\d{4}', L[0][3]) and L[0][0] < 70)
        if not A: continue
        R = {a: defaultdict(list) for a in A}
        def ranger(L, y):
            x0, x1 = min(q[0] for q in L), max(q[0] + q[1] for q in L); col = min(CENTRES, key=lambda k: abs(CENTRES[k] - (x0 + x1) / 2))
            if col in ('nom', 'objet'): col = 'nom' if (x0 + x1) / 2 < 222 else 'objet'
            R[min(A, key=lambda a: abs(a - y))][col].append(' '.join(q[3] for q in L))
        for b in blocs:
            if propre(' '.join(q[3] for _, L in b for q in L)) in ENTETE: continue
            y0, y1 = b[0][0], b[-1][0] + b[-1][1][0][2]
            if y1 < A[0] - 26: continue  # titre et en-tête
            seul = sum(y0 <= a <= y1 for a in A) < 2 and len({y for y, _ in b}) == len(b)
            for y, L in b: ranger(L, (y0 + y1) / 2 if seul else y + L[0][2] / 2)
        for a in A:
            v = lambda k: propre(' '.join(R[a][k])); n = re.sub(r'\(.*?\)', '', v('nom')).split()
            nom, prenom = ' '.join(m for m in n if m == m.upper() and len(m) > 1), ' '.join(m for m in n if m != m.upper())
            if nom and prenom and v('payeur'): out.append([f'{prenom} {nom}', iso(v('date')), 'Voyage' if 'placement' in v('type') else 'Cadeau ou invitation', v('objet'), v('lieu'), v('dates'), v('payeur'), v('valeur'), SENAT])
    return out


def senat():
    with tempfile.NamedTemporaryFile(suffix='.pdf') as f:
        f.write(telecharger(SENAT)); f.flush()
        return tableau_senat(subprocess.run(['pdftotext', '-tsv', f.name, '-'], capture_output=True, text=True, timeout=180).stdout)


def collecter():
    r, A, S = Recolte(), assemblee(), senat()
    if len(A) < 100 or len(S) < 100: raise ValueError(f'Volume anormal : {len(A)} déclarations de députés, {len(S)} de sénateurs')
    r.annexes['cadeaux'] = [[x[0], x[1], x[2], sans_contact(x[3])[:360], x[4][:90], x[5][:60], sans_contact(x[6])[:140], x[7][:40], x[8]] for x in A + S]
    r.notes.append(f'{len(A)} déclarations de députés (17e législature) et {len(S)} de sénateurs. Un parlementaire déclare lui-même ce qu’il a reçu : l’absence de déclaration ne prouve pas l’absence de cadeau.')
    return r
