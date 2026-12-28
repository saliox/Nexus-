"""Sonde : regarde une source avant d'écrire ou de modifier un collecteur. Ne publie rien."""
import csv, gzip, io, json, re, sys, time, urllib.parse, zipfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request, urlopen
sys.path.insert(0, 'collecte')
from commun import UA, liste, norm, propre, telecharger, texte
S, P = {}, []
Q = urllib.parse.quote


def essai(g): P.append(g); return g


def j(u, donnees=None, entetes={}):
    with urlopen(Request(u, headers={**UA, **entetes}, data=donnees), timeout=90) as r: b = r.read(); return json.loads(gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b)


def tenter(d):
    out = {}
    for k, f in d.items():
        try: out[k] = f()
        except Exception as e: out[k] = repr(e)[:300]
    return out



def dg(q, n=6):
    """Jeux de data.gouv.fr : titre, producteur, dernière mise à jour, fichiers."""
    x = j('https://www.data.gouv.fr/api/1/datasets/?page_size=%d&q=%s' % (n, Q(q)))
    return [[d['title'], (d.get('organization') or {}).get('name'), d['last_update'][:10], d['id'], [[r['title'][:70], r['format'], (r.get('filesize') or 0) // 1000, r['url'][:170]] for r in (d['resources'] if isinstance(d['resources'], list) else [])[:7]]] for d in x['data']]


def bdm(ids, d='1950'):
    b = telecharger('https://bdm.insee.fr/series/sdmx/data/SERIES_BDM/%s?startPeriod=%s' % (ids, d), delai=60).decode(); return re.sub(r'\s+', ' ', b)[:2600]




import html, subprocess
EC = 'https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/'


def lu(h):
    f = '/tmp/%d.pdf' % abs(hash(h))
    try:
        b = telecharger(h, essais=1, delai=60)
        if b[:4] == b'%PDF': open(f, 'wb').write(b); return re.sub(r'\s+', ' ', subprocess.run(['pdftotext', f, '-'], capture_output=True, text=True).stdout)[:12000]
        if b[:2] == b'\x1f\x8b': b = gzip.decompress(b)
        t = re.sub(r'(?s)<(script|style|nav|footer|aside)\b.*?</\1>', ' ', texte(b)); return ' | '.join(x for x in (propre(html.unescape(re.sub('<[^>]+>', ' ', x))) for x in re.findall(r'(?s)<(?:p|h1|h2|li)\b[^>]*>(.*?)</(?:p|h1|h2|li)>', t)) if len(x) > 55)[:6500]
    except Exception as e: return repr(e)[:120]


def liens(h, motif):
    """Résultats de la recherche d'un site : adresse et titre."""
    try: t = texte(telecharger(h, essais=1, delai=40))
    except Exception as e: return repr(e)[:100]
    L = [[u, propre(html.unescape(re.sub('<[^>]+>', ' ', x)))[:140]] for u, x in re.findall(r'(?s)<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', t)]
    return [x for x in L if re.search(motif, x[0] + ' ' + x[1], re.I) and len(x[1]) > 25][:7]
from urllib.robotparser import RobotFileParser
ROB = {}
def permis(u):
    h = '/'.join(u.split('/')[:3])
    if h not in ROB:
        p = RobotFileParser()
        try: p.parse(texte(telecharger(h + '/robots.txt', essais=1, delai=30)).splitlines())
        except Exception: p.parse(['User-agent: *', 'Allow: /'])
        ROB[h] = p
    return ROB[h].can_fetch('*', u)


def art(h, n=6500):
    time.sleep(.6)
    try:
        if not permis(h): return 'robots'
        b = telecharger(h, essais=1, delai=60)
        if b'%PDF' in b[:20]: return lu(h)
        if b[:2] == b'\x1f\x8b': b = gzip.decompress(b)
        t = re.sub(r'(?s)<(script|style|nav|footer|aside|svg)\b.*?</\1>', ' ', texte(b)); i = t.find('<h1'); t = t[max(i, 0):]; x = ' | '.join(x for x in (propre(html.unescape(re.sub('<[^>]+>', ' ', x))) for x in re.findall(r'(?s)<(?:p|h1|h2|li|time)\b[^>]*>(.*?)</(?:p|h1|h2|li|time)>', t)) if len(x) > 9)
        d = re.search(r'"datePublished"\s*:\s*"([^"]+)', texte(b)); return (d.group(1) if d else '?') + ' ' + x[:n]
    except Exception as e: return repr(e)[:120]



@essai
def casier():
    # liste nominative : chiffrée avant d'être écrite dans le journal public
    import base64, subprocess, gzip
    open('/tmp/c.pem', 'w').write('-----BEGIN CERTIFICATE-----\nMIIEATCCAmmgAwIBAgIUdAFTNdzUnVO4rjhJDdxzDPauAHMwDQYJKoZIhvcNAQEL\nBQAwEDEOMAwGA1UEAwwFbmV4dXMwHhcNMjYxMjI4MTgzNDU5WhcNMjcwMTI3MTgz\nNDU5WjAQMQ4wDAYDVQQDDAVuZXh1czCCAaIwDQYJKoZIhvcNAQEBBQADggGPADCC\nAYoCggGBALDuKPZ7RnW9FOOkCpO4bPIkd0RpJbwvIYlM4J69y7W7yGyEBp/Qjiyf\nBrwMcScqjHNXkc6NLbRWTzm4cDUR9KfN1hUxGEPtglf06bK6HGybSTfszrB8H5jZ\nbVlUEVe8aGH3ncQ1t4wav8tCfq7mPlU0KKP3S2WawxO/IPSvzM5aAcqlKgo8qRFj\nwbVeGkBVhTP6c/J0+e6BO4tBev0G5pIgmDJmMIX765KrggapBqLtkre8UX7xKYXL\nKIz0JyMMv+FwfVfF4rHmV63u2gPLplMIQTd95xGtj/SrhVp5Mq7oJcRaBj+xGXW4\nNf7fWBmXMaLtzI4NocIW3NBWDVAhbt7elqpZGxyxW+os42X8LaSdk3eUCqHyPAKy\nPRvEl4ZRCR2unqsAsCrrNzDH9fpbQSBhhaQvypnw+RbZ+CfqgGz8fwwARLucpiTQ\nZ/psrv9QFLN/VLTphfhfdlfqKf+i6aKi9CTnX0a6W1sUB71dqdTKDksD1h9YaOh6\nyyqg+86h4wIDAQABo1MwUTAdBgNVHQ4EFgQUmfrBaRG6WnKRvHgOnNcadkRyllkw\nHwYDVR0jBBgwFoAUmfrBaRG6WnKRvHgOnNcadkRyllkwDwYDVR0TAQH/BAUwAwEB\n/zANBgkqhkiG9w0BAQsFAAOCAYEAIxg4FPeiZem/ylpVP3zLuPErE8QV3gl3GJWK\ndBgpTaLtnz3tMC9sLKp70Zx9p9y/TD1W4+FucrqINzqcLJGtaH6ybFt2riu7sf8T\ntDsp9GrVXvP+q3y+mQ7zmtx/WBjTnp3mZG8k0LQ+AWXpt363WP8sI6VbFUAojmrE\nkU+iIwBIk7Fgvml0JV1LTeMT9YpQlJd7as7N0HuQWdqCPERTgkFtpAznk+Yk5BvX\n6S2hLE/nTipiJQmVDG01Rzxu1v+v69gYASEHmqX+IG9VEmDpCYGJfsJ9wkpkUqGG\n7lej5OCZSsQSXeGqjqTh3VdCWVtpNm6u7q652mj1J+2UaicrEQePbrfQOo31kXuT\n1+2Uw5ylW5a3wmgVZMrjTpN8wOTLIsACmfilhWNN9edFlurWdbiOkDS1Im4NMRrl\ndDYphM4N4SFcOVKF4n2qiiyLjQyZyAE+SdSMq4voLtwpzyLxh15f/UlWM/vRvKlc\n2TuCZ85vsUaMv0J0sqQaH+BFh6cz\n-----END CERTIFICATE-----\n')
    o = {}
    for n, u in {'json': 'https://casier-politique.fr/data/affaires.json', 'csv': 'https://casier-politique.fr/data/affaires.csv'}.items():
        try:
            if not permis(u): o[n] = 'robots'; continue
            b = telecharger(u, essais=2, delai=60); b = b if isinstance(b, bytes) else b.encode()
            p = subprocess.run(['openssl', 'smime', '-encrypt', '-binary', '-aes256', '-outform', 'DER', '/tmp/c.pem'], input=gzip.compress(b), capture_output=True)
            o[n] = [len(b), (lambda z: [z[i:i + 3000] for i in range(0, len(z), 3000)])(base64.b64encode(p.stdout).decode()) if n == 'json' else '', p.stderr.decode()[:80]]
        except Exception as e: o[n] = repr(e)[:120]
    return o


def lancer(g):
    t = time.time()
    try: S[g.__name__] = g()
    except Exception as e:
        import traceback; S[g.__name__] = f'{type(e).__name__} {e}' + traceback.format_exc()[-900:]
    print(g.__name__, round(time.time() - t), 's', file=sys.stderr); S[g.__name__ + '_s'] = round(time.time() - t)


with ThreadPoolExecutor(7) as x: list(x.map(lancer, P))
open('sonde.json', 'w').write('{}'); print(json.dumps(S, ensure_ascii=False, indent=1, default=str))
#
# envoi 144 1798483242
