"""Immigration en chiffres : titres de séjour, asile, obligations de quitter le territoire, naturalisations, population née à l'étranger. Chiffres transmis par la France à Eurostat. Aucune personne."""
from collections import defaultdict
from datetime import date

from commun import Recolte, frais
from eurostat import lignes, noms, tableau

SOURCE = {'titre': 'Migrations, asile et titres de séjour', 'editeur': 'Eurostat, d’après le ministère de l’Intérieur et l’Insee', 'licence': 'Réutilisation autorisée avec mention de la source', 'url': 'https://ec.europa.eu/eurostat/fr/web/migration-asylum/database', 'frequence': 'annuelle'}
VERSION, JOURS = 1, 12
SOMMES = {'TOTAL', 'EXT_EU27_2020', 'EU27_2020_FOR', 'NEU27_2020_FOR', 'FOR', 'FOR_STLS', 'NAT', 'STLS', 'UNK', 'EUR', 'AFR', 'AME', 'ASI', 'OCE', 'RNC', 'XX'}


def serie(jeu, filtres, axe=None, garder=None):
    """{année: valeur} ou, avec un axe, {code: {année: valeur}}."""
    S = defaultdict(dict)
    for c, v in lignes(tableau(jeu, filtres + '&sinceTimePeriod=2008')):
        k = c[axe] if axe else ''
        if not garder or k in garder: S[k][c['time']] = v
    return dict(S) if axe else dict(S[''])


def pays(jeu, filtres, axe, n=12):
    """Les pays les plus représentés, dernière année publiée. Les totaux par continent sont écartés : seuls les codes de deux lettres sont des pays."""
    x = tableau(jeu, filtres + '&sinceTimePeriod=2023'); N = noms(x, axe); L = [(c['time'], c[axe], v) for c, v in lignes(x)]; an = max(l[0] for l in L)
    return [an, sorted(([N[k].split(' (')[0], v] for a, k, v in L if a == an and len(k) == 2 and k != 'FR' and k not in SOMMES), key=lambda p: -p[1])[:n]]


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        X = {'sejour': serie('migr_resfirst', 'citizen=TOTAL&duration=TOTAL&unit=PER', 'reason'),
             'asile': serie('migr_asyappctza', 'citizen=TOTAL&applicant=FRST&sex=T&age=TOTAL&unit=PER'),
             'decisions': serie('migr_asydcfsta', 'citizen=TOTAL&sex=T&age=TOTAL&unit=PER', 'decision'),
             'oqtf': serie('migr_eiord', 'citizen=TOTAL&sex=T&age=TOTAL&unit=PER'), 'departs': serie('migr_eirtn', 'citizen=TOTAL&c_dest=TOTAL&sex=T&age=TOTAL&unit=PER'),
             'natu': serie('migr_acq', 'citizen=TOTAL&agedef=REACH&sex=T&age=TOTAL&unit=NR'), 'nes': serie('migr_pop3ctb', 'sex=T&age=TOTAL&unit=NR', 'c_birth', {'TOTAL', 'FOR'}),
             'P_sejour': pays('migr_resfirst', 'reason=TOTAL&duration=TOTAL&unit=PER', 'citizen'), 'P_asile': pays('migr_asyappctza', 'applicant=FRST&sex=T&age=TOTAL&unit=PER', 'citizen'), 'P_oqtf': pays('migr_eiord', 'sex=T&age=TOTAL&unit=PER', 'citizen'), 'P_natu': pays('migr_acq', 'agedef=REACH&sex=T&age=TOTAL&unit=NR', 'citizen')}
        t = X['sejour']['TOTAL']; a = max(t); s = sum(X['sejour'][k].get(a, 0) for k in ('FAM', 'EDUC', 'EMP', 'OTH'))
        if not 150000 < t[a] < 1000000 or abs(s - t[a]) > t[a] * .02: raise ValueError(f'Titres de séjour incohérents : {t[a]} au total, {s} par motif')
        for k in ('asile', 'oqtf', 'departs', 'natu'):
            if len(X[k]) < 5: raise ValueError(f'{k} : {len(X[k])} années seulement')
        cache = {'version': VERSION, 'le': date.today().isoformat(), **X}
    r.annexes['cache'] = cache; t = cache['sejour']['TOTAL']; a = max(t); r.notes.append(f"{t[a]:.0f} premiers titres de séjour en {a} ; obligations de quitter le territoire jusqu’en {max(cache['oqtf'])}"); return r
