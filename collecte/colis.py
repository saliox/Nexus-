"""Ouvre le colis produit par la collecte. Le travail qui l'a fait a lu des sites externes : on n'accepte que des fichiers de données, à leur place, d'une taille normale."""
import re, shutil, sys, tarfile
from pathlib import Path

PERMIS = re.compile(r'(?:donnees/(?:[\w-]+/){0,4}[\w.-]+\.json|dossiers/[\w.-]+\.html|atom\.xml|sitemap\.xml)')
FICHIERS, POIDS, UN = 40_000, 900_000_000, 25_000_000


def ouvrir(colis, sortie):
    sortie = Path(sortie); shutil.rmtree(sortie, ignore_errors=True); n = total = 0
    with tarfile.open(colis, 'r:gz') as t:
        for m in t:
            if m.isdir() and re.fullmatch(r'(?:donnees|dossiers)(?:/[\w-]+){0,5}/?', m.name): continue
            if not m.isreg() or '..' in m.name or not PERMIS.fullmatch(m.name): raise ValueError(f'Fichier refusé : {m.name[:120]}')
            n += 1; total += m.size
            if n > FICHIERS or total > POIDS or m.size > UN: raise ValueError(f'Colis anormal : {n} fichiers, {total} octets, {m.name} {m.size}')
            f = sortie / m.name; f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(t.extractfile(m).read())
    if n < 1000 or not (sortie / 'donnees' / 'etat.json').exists(): raise ValueError(f'Colis incomplet : {n} fichiers')
    return n, total


if __name__ == '__main__': print('Colis accepté : {} fichiers, {} octets'.format(*ouvrir(*sys.argv[1:3])))
