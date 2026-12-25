"""La France et les autres pays de l'Union : grands indicateurs d'Eurostat, et dépense publique par fonction. Valeurs publiées, aucun calcul de note."""
import json
from datetime import date

from commun import Recolte, frais, telecharger

B = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/'
SOURCE = {'titre': 'Base de données européenne', 'editeur': 'Eurostat', 'licence': 'Réutilisation autorisée avec mention de la source', 'url': 'https://ec.europa.eu/eurostat/fr/data/database', 'frequence': 'plusieurs fois par an'}
VERSION, JOURS = 2, 10
UE = 'AT BE BG CY CZ DE DK EE EL ES FI FR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK'.split()
POP = 'migr_pop1ctz?citizen=TOTAL&sex=T&age=TOTAL&unit=NR'  # habitants au 1er janvier
SERIES = {  # clé : (jeu, filtres), et au besoin (tableau des habitants, pour combien d'habitants)
    'dette': ('gov_10dd_edpt1', 'sector=S13&na_item=GD&unit=PC_GDP'), 'deficit': ('gov_10dd_edpt1', 'sector=S13&na_item=B9&unit=PC_GDP'), 'depense': ('gov_10a_exp', 'sector=S13&na_item=TE&unit=PC_GDP&cofog99=TOTAL'),
    'impots': ('gov_10a_taxag', 'sector=S13_S212&na_item=D2_D5_D91_D61_M_D995&unit=PC_GDP'), 'chomage': ('une_rt_a', 'sex=T&age=Y15-74&unit=PC_ACT'), 'inflation': ('prc_hicp_aind', 'coicop=CP00&unit=RCH_A_AVG'),
    'richesse': ('nama_10_pc', 'na_item=B1GQ&unit=CP_PPS_EU27_2020_HAB'), 'gini': ('ilc_di12', 'age=TOTAL'), 'vie': ('demo_mlexpec', 'sex=T&age=Y_LT1'), 'salaires': ('sdg_05_20', 'nace_r2=B-S_X_O'),
    'femmes': ('sdg_05_50', 'org_inst=PARL_NAT'), 'prison': ('crim_pris_cap', 'indic_cr=PRIS_ACT_CAP&unit=P_HTHAB'), 'homicides': ('crim_off_cat', 'iccs=ICCS0101&unit=P_HTHAB'),
    'asile': ('migr_asyappctza', 'citizen=EXT_EU27_2020&applicant=FRST&sex=T&age=TOTAL', POP, 1000), 'sejour': ('migr_resfirst', 'reason=TOTAL&citizen=TOTAL&duration=TOTAL&unit=PER', POP, 1000), 'etrangers': ('migr_pop1ctz', 'citizen=FOR&sex=T&age=TOTAL&unit=NR', POP, 100), 'nes': ('migr_pop3ctb', 'c_birth=FOR&sex=T&age=TOTAL&unit=NR', POP, 100),
    'policiers': ('crim_just_job', 'isco08=OC5412&sex=T&unit=P_HTHAB'), 'juges': ('crim_just_job', 'isco08=OC2612A&sex=T&unit=P_HTHAB'), 'medecins': ('hlth_rs_prs2', 'unit=P_HTHAB&wstatus=PRACT&med_spec=PHYS'), 'lits': ('hlth_rs_bds1', 'unit=P_HTHAB&facility=HBEDT&hlthcare=TOTAL'),
    'pauvrete': ('ilc_li02', 'statinfo=MED_EI&unit=PC&rskpovth=B_60&sex=T&age=TOTAL'), 'renouvelable': ('nrg_ind_ren', 'nrg_bal=REN&unit=PC'), 'ecole': ('gov_10a_exp', 'sector=S13&na_item=TE&unit=PC_GDP&cofog99=GF09'), 'soins': ('gov_10a_exp', 'sector=S13&na_item=TE&unit=PC_GDP&cofog99=GF07'), 'defense': ('gov_10a_exp', 'sector=S13&na_item=TE&unit=PC_GDP&cofog99=GF02'),
    'vieillesse': ('gov_10a_exp', 'sector=S13&na_item=TE&unit=PC_GDP&cofog99=GF1002'), 'prixlog': ('prc_hpi_a', 'purchase=TOTAL&unit=I15_A_AVG'), 'decrochage': ('edat_lfse_14', 'sex=T&wstatus=POP&age=Y18-24'), 'travail': ('lfsi_dwl_a', 'sex=T'), 'emploi': ('lfsi_emp_a', 'indic_em=EMP_LFS&sex=T&age=Y20-64&unit=PC_POP'),
    'jeunes': ('une_rt_a', 'sex=T&age=Y15-24&unit=PC_ACT'), 'natalite': ('demo_find', 'indic_de=TOTFERRT'), 'bio': ('org_cropar', 'crops=UAAXK0000&agprdmet=TOTAL&unit=PC_UAA')}
MINI = 20  # une année n'est retenue que si au moins vingt pays ont publié


def valeurs(x):
    """{pays: {année: valeur}} à partir d'un tableau JSON-stat. Une dimension restée ouverte est refusée : la valeur serait ambiguë, sauf l'âge, où l'on prend l'ensemble."""
    ids, tailles = x['id'], x['size']; pas, p = {}, 1
    for d, t in reversed(list(zip(ids, tailles))): pas[d] = p; p *= t
    base = 0
    for d, t in zip(ids, tailles):
        if d in ('geo', 'time') or t == 1: continue
        k = x['dimension'][d]['category']['index']
        if d != 'age' or 'TOTAL' not in k: raise ValueError(f'dimension ouverte : {d} {list(k)[:6]}')
        base += k['TOTAL'] * pas[d]
    G, T = x['dimension']['geo']['category']['index'], x['dimension']['time']['category']['index']
    return {g: V for g, i in G.items() if (V := {a: x['value'][str(base + i * pas['geo'] + j * pas['time'])] for a, j in T.items() if str(base + i * pas['geo'] + j * pas['time']) in x['value']})}


def collecter(cache=None):
    r = Recolte()
    if not frais(cache, VERSION, JOURS):
        ancien, X, pannes = (cache or {}).get('X') or {}, {}, []
        depuis = date.today().year - 12
        lire = lambda jq: {g: v for g, v in valeurs(json.loads(telecharger(f'{B}{jq}&format=JSON&lang=fr&sinceTimePeriod={depuis}', delai=90))).items() if g in UE or g == 'EU27_2020'}
        hab = {}
        for k, (jeu, q, *pour) in SERIES.items():
            try:
                V = lire(f'{jeu}?{q}')
                if pour:  # rapporté au nombre d'habitants de la même année
                    H = hab[pour[0]] = hab.get(pour[0]) or lire(pour[0]); V = {g: X_ for g, v in V.items() if (X_ := {a: round(n / H[g][a] * pour[1], 2) for a, n in v.items() if H.get(g, {}).get(a)})}
                ans = sorted({a for v in V.values() for a in v}); bon = [a for a in ans if sum(a in V.get(g, {}) for g in UE) >= MINI]
                if not bon or 'FR' not in V: raise ValueError('France ou année complète absente')
                X[k] = {'jeu': jeu, 'an': next((a for a in reversed(bon) if a in V['FR']), None), 'V': {g: {a: v[a] for a in sorted(v)} for g, v in sorted(V.items())}}
            except Exception as e: pannes.append(f'{k} : {str(e)[:80]}'); X.update({k: ancien[k]} if k in ancien else {})
        if len(X) < 8: raise ValueError(' ; '.join(pannes))
        x = json.loads(telecharger(f'{B}gov_10a_exp?format=JSON&lang=fr&geo=FR&sector=S13&na_item=TE&unit=MIO_EUR&sinceTimePeriod={date.today().year - 3}', delai=90)); T, C, n = x['dimension']['time']['category']['index'], x['dimension']['cofog99']['category'], x['size'][-1]
        an = max(a for a, j in T.items() if sum(str(i * n + j) in x['value'] for i in C['index'].values()) > 60)
        cache = {'version': VERSION, 'le': date.today().isoformat(), 'X': X, 'depenses': {'an': an, 'L': [[c, C['label'][c], x['value'][str(i * n + T[an])]] for c, i in C['index'].items() if str(i * n + T[an]) in x['value']]}}
        if pannes: r.notes.append('non lus : ' + ' ; '.join(pannes))
    r.annexes['cache'] = cache; r.notes.append(f"{len(cache['X'])} indicateurs, dépenses {cache['depenses']['an']}"); return r
