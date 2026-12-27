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



import types, sys, base64
def module(n, c):
    m = types.ModuleType(n); sys.modules[n] = m; exec(compile(base64.b64decode(c).decode(), n + '.py', 'exec'), m.__dict__); return m


@essai
def pauvrete():
    module('xls', 'IiIiTGVjdHVyZSBkZXMgYW5jaWVucyBjbGFzc2V1cnMgRXhjZWwgKC54bHMsIEJJRkY4KSwgc2FucyBiaWJsaW90aMOocXVlIMOgIGluc3RhbGxlci4gU2V1bGVzIGxlcyB2YWxldXJzIHNvbnQgbHVlcywgamFtYWlzIGxlcyBmb3JtdWxlcyBuaSBsZXMgbWFjcm9zLiIiIgppbXBvcnQgc3RydWN0CgpGSU4gPSAweEZGRkZGRkZBICAjIGF1LWRlbMOgIDogbWFycXVlcyBkZSBmaW4gb3UgZGUgc2VjdGV1ciBzcMOpY2lhbApMSU1JVEUgPSA4MF8wMDBfMDAwCgoKZGVmIGZsdXgoYik6CiAgICAiIiJFeHRyYWl0IGxlIGNsYXNzZXVyIGR1IGNvbnRlbmV1ciBPTEUyIDogdW5lIHBldGl0ZSBhcmJvcmVzY2VuY2UgZGUgc2VjdGV1cnMgY2hhw65uw6lzLiIiIgogICAgaWYgYls6OF0gIT0gYidceGQwXHhjZlx4MTFceGUwXHhhMVx4YjFceDFhXHhlMScgb3IgbGVuKGIpID4gTElNSVRFOiByYWlzZSBWYWx1ZUVycm9yKCdjZSBmaWNoaWVyIG7igJllc3QgcGFzIHVuIGNsYXNzZXVyIC54bHMnKQogICAgdCwgdG0gPSAxIDw8IHN0cnVjdC51bnBhY2tfZnJvbSgnPEgnLCBiLCAzMClbMF0sIDEgPDwgc3RydWN0LnVucGFja19mcm9tKCc8SCcsIGIsIDMyKVswXQogICAgcmVwLCBzZXVpbCwgbWluaSwgXywgZGlmYXQsIF8gPSBzdHJ1Y3QudW5wYWNrX2Zyb20oJzxJNHhJSUlJSScsIGIsIDQ4KQogICAgc2VjdGV1ciA9IGxhbWJkYSBuLCAqXzogYlsobiArIDEpICogdDoobiArIDIpICogdF0KICAgIEYsIHZ1cyA9IFtzIGZvciBzIGluIHN0cnVjdC51bnBhY2tfZnJvbSgnPDEwOUknLCBiLCA3NikgaWYgcyA8IEZJTl0sIHNldCgpCiAgICB3aGlsZSBkaWZhdCA8IEZJTiBhbmQgZGlmYXQgbm90IGluIHZ1czoKICAgICAgICB2dXMuYWRkKGRpZmF0KTsgeCA9IHN0cnVjdC51bnBhY2soZic8e3QgLy8gNH1JJywgc2VjdGV1cihkaWZhdCkpOyBGICs9IFtzIGZvciBzIGluIHhbOi0xXSBpZiBzIDwgRklOXTsgZGlmYXQgPSB4Wy0xXQogICAgZmF0ID0gW24gZm9yIHMgaW4gRiBmb3IgbiBpbiBzdHJ1Y3QudW5wYWNrKGYnPHt0IC8vIDR9SScsIHNlY3RldXIocykubGp1c3QodCwgYidceGZmJykpXQoKICAgIGRlZiBzdWl0ZShuLCB0YWJsZSwgbGlyZSk6CiAgICAgICAgb3V0LCB2dXMgPSBbXSwgc2V0KCkKICAgICAgICB3aGlsZSBuIDwgRklOIGFuZCBuIDwgbGVuKHRhYmxlKToKICAgICAgICAgICAgaWYgbiBpbiB2dXM6IHJhaXNlIFZhbHVlRXJyb3IoJ2NoYcOubmUgZGUgc2VjdGV1cnMgZW4gYm91Y2xlJykKICAgICAgICAgICAgdnVzLmFkZChuKTsgb3V0LmFwcGVuZChsaXJlKG4pKTsgbiA9IHRhYmxlW25dCiAgICAgICAgcmV0dXJuIGInJy5qb2luKG91dCkKCiAgICBSID0gc3VpdGUocmVwLCBmYXQsIHNlY3RldXIpOyBFID0ge30KICAgIGZvciBpIGluIHJhbmdlKDAsIGxlbihSKSAtIDEyNywgMTI4KToKICAgICAgICBsID0gc3RydWN0LnVucGFja19mcm9tKCc8SCcsIFIsIGkgKyA2NClbMF0KICAgICAgICBpZiBsOiBFW1JbaTppICsgbWF4KDAsIGwgLSAyKV0uZGVjb2RlKCd1dGYtMTYtbGUnLCAncmVwbGFjZScpXSA9IHN0cnVjdC51bnBhY2tfZnJvbSgnPElJJywgUiwgaSArIDExNikgKyAoUltpICsgNjZdLCkKICAgIGQsIG4sIF8gPSBFLmdldCgnV29ya2Jvb2snKSBvciBFLmdldCgnQm9vaycpIG9yIChOb25lLCAwLCAwKQogICAgaWYgZCBpcyBOb25lOiByYWlzZSBWYWx1ZUVycm9yKCdjbGFzc2V1ciBpbnRyb3V2YWJsZSBkYW5zIGxlIGZpY2hpZXInKQogICAgaWYgbiA+PSBzZXVpbDogcmV0dXJuIHN1aXRlKGQsIGZhdCwgc2VjdGV1cilbOm5dCiAgICBwZXRpdCA9IHN1aXRlKG5leHQoeFswXSBmb3IgeCBpbiBFLnZhbHVlcygpIGlmIHhbMl0gPT0gNSksIGZhdCwgc2VjdGV1cik7IHggPSBzdWl0ZShtaW5pLCBmYXQsIHNlY3RldXIpOyByZXR1cm4gc3VpdGUoZCwgc3RydWN0LnVucGFjayhmJzx7bGVuKHgpIC8vIDR9SScsIHgpLCBsYW1iZGEgazogcGV0aXRbayAqIHRtOihrICsgMSkgKiB0bV0pWzpuXQoKCmRlZiB0ZXh0ZXMoTSk6CiAgICAiIiJUYWJsZSBkZXMgdGV4dGVzIHBhcnRhZ8Opcy4gVW4gdGV4dGUgcGV1dCDDqnRyZSBjb3Vww6kgZW50cmUgZGV1eCBlbnJlZ2lzdHJlbWVudHMgOiBsYSBzdWl0ZSByZWRvbm5lIGFsb3JzIHNvbiBjb2RhZ2UuIiIiCiAgICBpLCBrLCBwLCBTID0gMCwgMCwgOCwgW107IHRvdGFsID0gc3RydWN0LnVucGFja19mcm9tKCc8SScsIE1bMF0sIDQpWzBdCiAgICBkZWYgYXZhbmNlKCk6CiAgICAgICAgbm9ubG9jYWwgaywgcAogICAgICAgIHdoaWxlIGsgPCBsZW4oTSkgYW5kIHAgPj0gbGVuKE1ba10pOiBrLCBwID0gayArIDEsIDAKICAgIHdoaWxlIGkgPCB0b3RhbDoKICAgICAgICBhdmFuY2UoKQogICAgICAgIGlmIGsgPj0gbGVuKE0pOiBicmVhawogICAgICAgIG4sIG8gPSBzdHJ1Y3QudW5wYWNrX2Zyb20oJzxIQicsIE1ba10sIHApOyBwICs9IDM7IHJpY2hlID0gZXh0ID0gMAogICAgICAgIGlmIG8gJiA4OiByaWNoZSA9IHN0cnVjdC51bnBhY2tfZnJvbSgnPEgnLCBNW2tdLCBwKVswXTsgcCArPSAyCiAgICAgICAgaWYgbyAmIDQ6IGV4dCA9IHN0cnVjdC51bnBhY2tfZnJvbSgnPEknLCBNW2tdLCBwKVswXTsgcCArPSA0CiAgICAgICAgbGFyZ2UsIFQgPSBvICYgMSwgW10KICAgICAgICB3aGlsZSBuOgogICAgICAgICAgICBpZiBwID49IGxlbihNW2tdKToKICAgICAgICAgICAgICAgIGssIHAgPSBrICsgMSwgMDsgbGFyZ2UgPSBNW2tdW3BdICYgMTsgcCArPSAxCiAgICAgICAgICAgIHEgPSBtaW4obiwgKGxlbihNW2tdKSAtIHApIC8vICgyIGlmIGxhcmdlIGVsc2UgMSkpOyB6ID0gTVtrXVtwOnAgKyBxICogKDIgaWYgbGFyZ2UgZWxzZSAxKV0KICAgICAgICAgICAgVC5hcHBlbmQoei5kZWNvZGUoJ3V0Zi0xNi1sZScgaWYgbGFyZ2UgZWxzZSAnbGF0aW4tMScsICdyZXBsYWNlJykpOyBwICs9IGxlbih6KTsgbiAtPSBxCiAgICAgICAgICAgIGlmIG5vdCBxOiByYWlzZSBWYWx1ZUVycm9yKCd0ZXh0ZSBtYWwgY291cMOpJykKICAgICAgICByZXN0ZSA9IHJpY2hlICogNCArIGV4dAogICAgICAgIHdoaWxlIHJlc3RlOgogICAgICAgICAgICBhdmFuY2UoKTsgcSA9IG1pbihyZXN0ZSwgbGVuKE1ba10pIC0gcCk7IHAgKz0gcTsgcmVzdGUgLT0gcQogICAgICAgIFMuYXBwZW5kKCcnLmpvaW4oVCkpOyBpICs9IDEKICAgIHJldHVybiBTCgoKZGVmIHJrKHYpOgogICAgeCA9IGZsb2F0KHYgPj4gMiBpZiBub3QgdiAmIDB4ODAwMDAwMDAgZWxzZSAodiA+PiAyKSAtICgxIDw8IDMwKSkgaWYgdiAmIDIgZWxzZSBzdHJ1Y3QudW5wYWNrKCc8ZCcsIGInXDBcMFwwXDAnICsgc3RydWN0LnBhY2soJzxJJywgdiAmIDB4RkZGRkZGRkMpKVswXQogICAgcmV0dXJuIHggLyAxMDAgaWYgdiAmIDEgZWxzZSB4CgoKZGVmIGZldWlsbGVzKGIsIGdhcmRlcj1Ob25lKToKICAgICIiIntub20gZGUgZmV1aWxsZToge2xpZ25lOiB7Y29sb25uZTogdmFsZXVyfX19IDsgZ2FyZGVyKG5vbSkgZGl0IHNpIHVuZSBmZXVpbGxlIGVzdCB1dGlsZS4iIiIKICAgIFcgPSBmbHV4KGIpOyBQLCBTLCBwLCBGID0gW10sIFtdLCAwLCB7fQogICAgd2hpbGUgcCArIDQgPD0gbGVuKFcpOgogICAgICAgIGMsIG4gPSBzdHJ1Y3QudW5wYWNrX2Zyb20oJzxISCcsIFcsIHApOyBkID0gV1twICsgNDpwICsgNCArIG5dOyBwICs9IDQgKyBuCiAgICAgICAgaWYgYyA9PSAweDg1OiBQLmFwcGVuZCgoc3RydWN0LnVucGFja19mcm9tKCc8SScsIGQpWzBdLCBkWzg6XS5kZWNvZGUoJ3V0Zi0xNi1sZScgaWYgZFs3XSAmIDEgZWxzZSAnbGF0aW4tMScsICdyZXBsYWNlJykpKQogICAgICAgIGVsaWYgYyA9PSAweEZDOgogICAgICAgICAgICBNID0gW2RdCiAgICAgICAgICAgIHdoaWxlIHN0cnVjdC51bnBhY2tfZnJvbSgnPEgnLCBXLCBwKVswXSA9PSAweDNDOiBuID0gc3RydWN0LnVucGFja19mcm9tKCc8SCcsIFcsIHAgKyAyKVswXTsgTS5hcHBlbmQoV1twICsgNDpwICsgNCArIG5dKTsgcCArPSA0ICsgbgogICAgICAgICAgICBTID0gdGV4dGVzKE0pCiAgICAgICAgZWxpZiBjID09IDB4MEE6IGJyZWFrCiAgICBmb3IgZGVidXQsIG5vbSBpbiBQOgogICAgICAgIGlmIGdhcmRlciBhbmQgbm90IGdhcmRlcihub20pOiBjb250aW51ZQogICAgICAgIEwsIHAgPSBGLnNldGRlZmF1bHQobm9tLCB7fSksIGRlYnV0CiAgICAgICAgd2hpbGUgcCArIDQgPD0gbGVuKFcpOgogICAgICAgICAgICBjLCBuID0gc3RydWN0LnVucGFja19mcm9tKCc8SEgnLCBXLCBwKTsgcSA9IHAgKyA0OyBwID0gcSArIG4KICAgICAgICAgICAgaWYgYyA9PSAweDBBOiBicmVhawogICAgICAgICAgICBpZiBjID09IDB4RkQ6IHIsIGssIF8sIGkgPSBzdHJ1Y3QudW5wYWNrX2Zyb20oJzxISEhJJywgVywgcSk7IEwuc2V0ZGVmYXVsdChyLCB7fSlba10gPSBTW2ldCiAgICAgICAgICAgIGVsaWYgYyA9PSAweDIwMzogciwgaywgXywgdiA9IHN0cnVjdC51bnBhY2tfZnJvbSgnPEhISGQnLCBXLCBxKTsgTC5zZXRkZWZhdWx0KHIsIHt9KVtrXSA9IHYKICAgICAgICAgICAgZWxpZiBjID09IDB4MjdFOiByLCBrLCBfLCB2ID0gc3RydWN0LnVucGFja19mcm9tKCc8SEhISScsIFcsIHEpOyBMLnNldGRlZmF1bHQociwge30pW2tdID0gcmsodikKICAgICAgICAgICAgZWxpZiBjID09IDB4QkQ6CiAgICAgICAgICAgICAgICByLCBrID0gc3RydWN0LnVucGFja19mcm9tKCc8SEgnLCBXLCBxKQogICAgICAgICAgICAgICAgZm9yIGkgaW4gcmFuZ2UoKG4gLSA2KSAvLyA2KTogTC5zZXRkZWZhdWx0KHIsIHt9KVtrICsgaV0gPSByayhzdHJ1Y3QudW5wYWNrX2Zyb20oJzxJJywgVywgcSArIDYgKyBpICogNilbMF0pCiAgICAgICAgICAgIGVsaWYgYyA9PSAweDIwNDogciwgaywgXywgbCwgbyA9IHN0cnVjdC51bnBhY2tfZnJvbSgnPEhISEhCJywgVywgcSk7IEwuc2V0ZGVmYXVsdChyLCB7fSlba10gPSBXW3EgKyA5OnEgKyA5ICsgbCAqICgxICsgKG8gJiAxKSldLmRlY29kZSgndXRmLTE2LWxlJyBpZiBvICYgMSBlbHNlICdsYXRpbi0xJywgJ3JlcGxhY2UnKQogICAgcmV0dXJuIEYK'); M = module('pauvrete', 'IiIiVGF1eCBkZSBwYXV2cmV0w6kgZGVzIGNvbW11bmVzIGF2YW50IDIwMjIgKEluc2VlKS4gTGEgbcOpdGhvZGUgYSBjaGFuZ8OpIGVuc3VpdGUgOiBjZXMgYW5uw6llcyBzZSBjb21wYXJlbnQgZW50cmUgZWxsZXMsIHBhcyBhdmVjIGxlcyBjaGlmZnJlcyBkZSAyMDIzLiIiIgppbXBvcnQgY3N2LCBpbywgcmUsIHppcGZpbGUKZnJvbSBkYXRldGltZSBpbXBvcnQgZGF0ZQoKaW1wb3J0IHhscwpmcm9tIGNvbW11biBpbXBvcnQgUmVjb2x0ZSwgZnJhaXMsIHRlbGVjaGFyZ2VyCgpCQVNFID0gJ2h0dHBzOi8vd3d3Lmluc2VlLmZyL2ZyL3N0YXRpc3RpcXVlcy8nClNPVVJDRSA9IHsndGl0cmUnOiAnUmV2ZW51cyBldCBwYXV2cmV0w6kgZGVzIG3DqW5hZ2VzLCAyMDE0IMOgIDIwMjEgKEZpbG9zb2ZpKScsICdlZGl0ZXVyJzogJ0luc2VlJywgJ2xpY2VuY2UnOiAnTGljZW5jZSBPdXZlcnRlIDIuMCcsICd1cmwnOiBCQVNFICsgJzc3NTY4NTU/c29tbWFpcmU9Nzc1Njg1OScsICdmcmVxdWVuY2UnOiAnc8OpcmllIGNsb3NlIDogbGEgbcOpdGhvZGUgYSBjaGFuZ8OpIGVuIDIwMjMnfQpWRVJTSU9OLCBKT1VSUywgTUlOSSA9IDEsIDIwMCwgMzAwMAojIHVuZSBhcmNoaXZlIHBhciBhbm7DqWUgOyBwb3VyIDIwMjEsIGxlcyBjb21tdW5lcyBldCBsZXMgdGVycml0b2lyZXMgcGx1cyBncmFuZHMgc29udCBkYW5zIGRldXggYXJjaGl2ZXMKQU5ORUVTID0geycyMDE0JzogWyczMTI2NDMyL2ZpbG8tcmV2ZW51LXBhdXZyZXRlLW1lbmFnZS0yMDE0LnppcCddLCAnMjAxNyc6IFsnNDUwNzIyNS9iYXNlLWZpbG9zb2ZpLTIwMTdfQ1NWLnppcCddLCAnMjAyMSc6IFsnNzc1Njg1NS9pbmRpYy1zdHJ1Y3QtZGlzdHJpYi1yZXZlbnUtMjAyMS1DT01NVU5FU19jc3YuemlwJywgJzc3NTY4NTUvaW5kaWMtc3RydWN0LWRpc3RyaWItcmV2ZW51LTIwMjEtU1VQUkFfY3N2LnppcCddfQpOSVZFQVUgPSByZS5jb21waWxlKHInXig/OmNjX2ZpbG9zb2ZpX1xkezR9fEZJTE9cZHs0fV9ESVNQKV8oQ09NfERFUHxNRVRST3xNRVRST1BPTEUpXC5jc3YkJywgcmUuSSkKCgpkZWYgbm9tYnJlKHYpOgogICAgaWYgaXNpbnN0YW5jZSh2LCBmbG9hdCk6IHJldHVybiByb3VuZCh2LCAxKQogICAgdHJ5OiByZXR1cm4gcm91bmQoZmxvYXQoc3RyKHYpLnJlcGxhY2UoJywnLCAnLicpKSwgMSkKICAgIGV4Y2VwdCBWYWx1ZUVycm9yOiByZXR1cm4gTm9uZSAgIyDCqyBzIMK7IDogc2VjcmV0IHN0YXRpc3RpcXVlIDsgwqsgTkEgwrsgb3UgdmlkZSA6IG5vbiBwdWJsacOpCgoKZGVmIHRhYmxlYXV4KHosIGFuKToKICAgICIiIihuaXZlYXUsIGxpZ25lcykgcG91ciBjaGFxdWUgdGFibGVhdSB1dGlsZSBkZSBsJ2FyY2hpdmUsIHF1J2VsbGUgY29udGllbm5lIGRlcyBDU1Ygb3UgdW4gY2xhc3NldXIuIiIiCiAgICBmb3IgbiBpbiB6Lm5hbWVsaXN0KCk6CiAgICAgICAgY291cnQgPSBuLnJzcGxpdCgnLycsIDEpWy0xXQogICAgICAgIGlmIG0gOj0gTklWRUFVLm1hdGNoKGNvdXJ0KToKICAgICAgICAgICAgd2l0aCB6Lm9wZW4obikgYXMgZjogeWllbGQgbVsxXS51cHBlcigpLCBjc3YucmVhZGVyKGlvLlRleHRJT1dyYXBwZXIoZiwgJ3V0Zi04LXNpZycsICdyZXBsYWNlJyksIGRlbGltaXRlcj0nOycpCiAgICAgICAgZWxpZiBjb3VydC5sb3dlcigpLmVuZHN3aXRoKCcueGxzJyk6CiAgICAgICAgICAgIGZvciBub20sIEwgaW4geGxzLmZldWlsbGVzKHoucmVhZChuKSwgbGFtYmRhIHg6IHJlLmZ1bGxtYXRjaChyJ0NPTXxERVB8TUVUUk9cdyp8RlJcdyonLCB4LCByZS5JKSkuaXRlbXMoKTogeWllbGQgbm9tLnVwcGVyKCksIChbTFtyXS5nZXQoaywgJycpIGZvciBrIGluIHJhbmdlKG1heChMW3JdKSArIDEpXSBmb3IgciBpbiBzb3J0ZWQoTCkpCgoKZGVmIHRhdXgobGlnbmVzLCBhbik6CiAgICAiIiJ7Y29kZTogdGF1eCBkZSBwYXV2cmV0w6l9IDsgbGVzIHRpdHJlcyBhdS1kZXNzdXMgZGUgbCdlbi10w6p0ZSBzb250IHNhdXTDqXMuIiIiCiAgICBULCBjID0ge30sIE5vbmUKICAgIGZvciBsIGluIGxpZ25lczoKICAgICAgICBpZiBjIGlzIE5vbmU6CiAgICAgICAgICAgIEggPSBbc3RyKHgpLnN0cmlwKCkudXBwZXIoKSBmb3IgeCBpbiBsXQogICAgICAgICAgICBpZiAnQ09ER0VPJyBpbiBIIGFuZCBmJ1RQNjB7YW5bMjpdfScgaW4gSDogYyA9IEguaW5kZXgoJ0NPREdFTycpLCBILmluZGV4KGYnVFA2MHthblsyOl19JykKICAgICAgICAgICAgY29udGludWUKICAgICAgICBpZiBsZW4obCkgPiBtYXgoYykgYW5kICh2IDo9IG5vbWJyZShsW2NbMV1dKSkgaXMgbm90IE5vbmU6IFRbc3RyKGxbY1swXV0pLnN0cmlwKCldID0gdgogICAgcmV0dXJuIFQKCgpkZWYgYW5uZWUoYW4sIGFyY2hpdmVzKToKICAgIFggPSB7fQogICAgZm9yIGIgaW4gYXJjaGl2ZXM6CiAgICAgICAgZm9yIG5pdmVhdSwgTCBpbiB0YWJsZWF1eCh6aXBmaWxlLlppcEZpbGUoaW8uQnl0ZXNJTyhiKSksIGFuKToKICAgICAgICAgICAgVCA9IHRhdXgoTCwgYW4pCiAgICAgICAgICAgIGlmIG5pdmVhdS5zdGFydHN3aXRoKCgnTUVUUk8nLCAnRlInKSk6IFggfD0geydmcic6IHYgZm9yIHYgaW4gVC52YWx1ZXMoKX0KICAgICAgICAgICAgZWxzZTogWCB8PSB7J2NvbTonICsgay51cHBlcigpIGlmIG5pdmVhdSA9PSAnQ09NJyBlbHNlICdkZXA6JyArIGsubG93ZXIoKTogdiBmb3IgaywgdiBpbiBULml0ZW1zKCl9CiAgICByZXR1cm4gWAoKCmRlZiBjb2xsZWN0ZXIoY2FjaGU9Tm9uZSk6CiAgICByID0gUmVjb2x0ZSgpCiAgICBpZiBub3QgZnJhaXMoY2FjaGUsIFZFUlNJT04sIEpPVVJTKToKICAgICAgICBBID0ge2FuOiBhbm5lZShhbiwgW3RlbGVjaGFyZ2VyKEJBU0UgKyAnZmljaGllci8nICsgdSwgZGVsYWk9MjQwKSBmb3IgdSBpbiBVXSkgZm9yIGFuLCBVIGluIEFOTkVFUy5pdGVtcygpfQogICAgICAgIGZvciBhbiwgWCBpbiBBLml0ZW1zKCk6CiAgICAgICAgICAgIG4gPSBzdW0oYm9vbChyZS5mdWxsbWF0Y2gocidjb206XGRbXGRBQl1cZHszfScsIGspKSBmb3IgayBpbiBYKQogICAgICAgICAgICBpZiBuIDwgTUlOSSBvciBub3QgMTAgPCBYLmdldCgnZnInLCAwKSA8IDIwOiByYWlzZSBWYWx1ZUVycm9yKGYncGF1dnJldMOpIHthbn0gOiB7bn0gY29tbXVuZXMsIEZyYW5jZSB7WC5nZXQoImZyIil9JykKICAgICAgICBMID0ge30KICAgICAgICBmb3IgaSwgYW4gaW4gZW51bWVyYXRlKEEpOgogICAgICAgICAgICBmb3IgaywgdiBpbiBBW2FuXS5pdGVtcygpOiBMLnNldGRlZmF1bHQoaywgW05vbmVdICogbGVuKEEpKVtpXSA9IHYKICAgICAgICBjYWNoZSA9IHsndmVyc2lvbic6IFZFUlNJT04sICdsZSc6IGRhdGUudG9kYXkoKS5pc29mb3JtYXQoKSwgJ2Fucyc6IGxpc3QoQSksICdMJzoge2s6IHYgZm9yIGssIHYgaW4gTC5pdGVtcygpIGlmIHN1bSh4IGlzIG5vdCBOb25lIGZvciB4IGluIHYpID4gMX19CiAgICByLmFubmV4ZXNbJ2NhY2hlJ10gPSBjYWNoZTsgci5ub3Rlcy5hcHBlbmQoZiJQYXV2cmV0w6kgYXZhbnQgMjAyMiA6IHtzdW0oay5zdGFydHN3aXRoKCdjb206JykgZm9yIGsgaW4gY2FjaGVbJ0wnXSl9IGNvbW11bmVzLCBhbm7DqWVzIHsnLCAnLmpvaW4oY2FjaGVbJ2FucyddKX0iKTsgcmV0dXJuIHIK'); o = {}
    t = time.time(); c = M.collecter().annexes['cache']; o['duree'] = round(time.time() - t, 1); o['ans'] = c['ans']; o['n'] = len(c['L'])
    for k in ('com:06029', 'com:14258', 'com:75056', 'com:2A004', 'com:13055', 'dep:06', 'dep:2a', 'dep:974', 'fr'): o[k] = c['L'].get(k)
    o['couverture'] = [sum(k.startswith('com:') and v[i] is not None for k, v in c['L'].items()) for i in range(3)]
    for an, u in {'2012': '1895078/revenu-pauvrete-menage-2012.zip', '2013': '2388572/filo-revenu-pauvrete-menage-2013.zip', '2015': '3560121/filo-revenu-pauvrete-menage-2015.zip', '2018': '5009236/base-cc-filosofi-2018_CSV_geo2021.zip', '2019': '6036902/base-cc-filosofi-2019_CSV.zip'}.items():
        try:
            b = telecharger(M.BASE + 'fichier/' + u, delai=200); X = M.annee(an, [b]); o[an] = [len(X), X.get('com:06029'), X.get('dep:06'), X.get('fr')]
            if len(X) < 9:
                import zipfile, io; z = zipfile.ZipFile(io.BytesIO(b)); o[an].append([[n, {k: [list(map(str, v[r].values()))[:9] for r in sorted(v)[:7]] for k, v in sys.modules['xls'].feuilles(z.read(n)).items()}] for n in z.namelist() if n.endswith('.xls')])
        except Exception as e: o[an] = repr(e)[:200]
    return o


@essai
def erfs():
    import csv, io, zipfile
    z = zipfile.ZipFile(io.BytesIO(telecharger('https://api.insee.fr/melodi/file/DS_ERFS_RETROPOLE/DS_ERFS_RETROPOLE_CSV_FR', delai=90))); n = next(x for x in z.namelist() if x.endswith('_data.csv'))
    L = [l for l in csv.DictReader(io.TextIOWrapper(z.open(n), 'utf-8'), delimiter=';')]; o = {'col': list(L[0])}
    o['x'] = [l for l in L if '60' in json.dumps(l) and l.get('TIME_PERIOD') in ('2013', '2014', '2021', '2023', '2024')][:24]
    return o


@essai
def liens():
    o = {}
    for u in ('https://elnetwork.fr/?s=dabi', 'https://elnetwork.fr/?s=ifop'):
        try: t = texte(telecharger(u, essais=1, delai=40)); o[u] = [h for h in dict.fromkeys(re.findall(r'href="(https://elnetwork.fr/[^"#?]+)"', t)) if h.count('/') > 3][:50]
        except Exception as e: o[u] = repr(e)[:80]
    for u in [h for L in o.values() if isinstance(L, list) for h in L if re.search('ifop|sondage|enquete|fracture|delit|meeting|craint', h)][:5]: o['a:' + u] = art(u, 3500)
    for u in ('https://www.lejdd.fr/recherche?q=metzdorf+lisnard', 'https://www.lejdd.fr/politique/presidentielle-2027-nicolas-metzdorf-rallie-david-lisnard'):
        try: t = texte(telecharger(u, essais=1, delai=40)); o[u] = [h for h in dict.fromkeys(re.findall(r'href="([^"#]+)"', t)) if re.search('metzdorf|lisnard', h)][:12]
        except Exception as e: o[u] = repr(e)[:80]
    for u in ('https://fr.euronews.com/2026/12/02/presidentielle-david-lisnard-donne-au-second-tour-selon-un-sondage', 'https://fr.news.yahoo.com/sport/macroniste-kasbarian-lisnard-entre-l-121223944.html', 'https://www.fdesouche.com/2026/12/13/bfmtv-couverture-david-lisnard-marine-le-pen-french-report-estimation/'): o[u] = art(u, 3800)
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
# envoi 123 1798363664
