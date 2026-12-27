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
    module('xls', 'IiIiTGVjdHVyZSBkZXMgYW5jaWVucyBjbGFzc2V1cnMgRXhjZWwgKC54bHMsIEJJRkY4KSwgc2FucyBiaWJsaW90aMOocXVlIMOgIGluc3RhbGxlci4gU2V1bGVzIGxlcyB2YWxldXJzIHNvbnQgbHVlcywgamFtYWlzIGxlcyBmb3JtdWxlcyBuaSBsZXMgbWFjcm9zLiIiIgppbXBvcnQgc3RydWN0CgpGSU4gPSAweEZGRkZGRkZBICAjIGF1LWRlbMOgIDogbWFycXVlcyBkZSBmaW4gb3UgZGUgc2VjdGV1ciBzcMOpY2lhbApMSU1JVEUgPSA4MF8wMDBfMDAwCgoKZGVmIGZsdXgoYik6CiAgICAiIiJFeHRyYWl0IGxlIGNsYXNzZXVyIGR1IGNvbnRlbmV1ciBPTEUyIDogdW5lIHBldGl0ZSBhcmJvcmVzY2VuY2UgZGUgc2VjdGV1cnMgY2hhw65uw6lzLiIiIgogICAgaWYgYls6OF0gIT0gYidceGQwXHhjZlx4MTFceGUwXHhhMVx4YjFceDFhXHhlMScgb3IgbGVuKGIpID4gTElNSVRFOiByYWlzZSBWYWx1ZUVycm9yKCdjZSBmaWNoaWVyIG7igJllc3QgcGFzIHVuIGNsYXNzZXVyIC54bHMnKQogICAgdCwgdG0gPSAxIDw8IHN0cnVjdC51bnBhY2tfZnJvbSgnPEgnLCBiLCAzMClbMF0sIDEgPDwgc3RydWN0LnVucGFja19mcm9tKCc8SCcsIGIsIDMyKVswXQogICAgcmVwLCBzZXVpbCwgbWluaSwgXywgZGlmYXQsIF8gPSBzdHJ1Y3QudW5wYWNrX2Zyb20oJzxJNHhJSUlJSScsIGIsIDQ4KQogICAgc2VjdGV1ciA9IGxhbWJkYSBuLCAqXzogYlsobiArIDEpICogdDoobiArIDIpICogdF0KICAgIEYsIHZ1cyA9IFtzIGZvciBzIGluIHN0cnVjdC51bnBhY2tfZnJvbSgnPDEwOUknLCBiLCA3NikgaWYgcyA8IEZJTl0sIHNldCgpCiAgICB3aGlsZSBkaWZhdCA8IEZJTiBhbmQgZGlmYXQgbm90IGluIHZ1czoKICAgICAgICB2dXMuYWRkKGRpZmF0KTsgeCA9IHN0cnVjdC51bnBhY2soZic8e3QgLy8gNH1JJywgc2VjdGV1cihkaWZhdCkpOyBGICs9IFtzIGZvciBzIGluIHhbOi0xXSBpZiBzIDwgRklOXTsgZGlmYXQgPSB4Wy0xXQogICAgZmF0ID0gW24gZm9yIHMgaW4gRiBmb3IgbiBpbiBzdHJ1Y3QudW5wYWNrKGYnPHt0IC8vIDR9SScsIHNlY3RldXIocykubGp1c3QodCwgYidceGZmJykpXQoKICAgIGRlZiBzdWl0ZShuLCB0YWJsZSwgbGlyZSk6CiAgICAgICAgb3V0LCB2dXMgPSBbXSwgc2V0KCkKICAgICAgICB3aGlsZSBuIDwgRklOIGFuZCBuIDwgbGVuKHRhYmxlKToKICAgICAgICAgICAgaWYgbiBpbiB2dXM6IHJhaXNlIFZhbHVlRXJyb3IoJ2NoYcOubmUgZGUgc2VjdGV1cnMgZW4gYm91Y2xlJykKICAgICAgICAgICAgdnVzLmFkZChuKTsgb3V0LmFwcGVuZChsaXJlKG4pKTsgbiA9IHRhYmxlW25dCiAgICAgICAgcmV0dXJuIGInJy5qb2luKG91dCkKCiAgICBSID0gc3VpdGUocmVwLCBmYXQsIHNlY3RldXIpOyBFID0ge30KICAgIGZvciBpIGluIHJhbmdlKDAsIGxlbihSKSAtIDEyNywgMTI4KToKICAgICAgICBsID0gc3RydWN0LnVucGFja19mcm9tKCc8SCcsIFIsIGkgKyA2NClbMF0KICAgICAgICBpZiBsOiBFW1JbaTppICsgbWF4KDAsIGwgLSAyKV0uZGVjb2RlKCd1dGYtMTYtbGUnLCAncmVwbGFjZScpXSA9IHN0cnVjdC51bnBhY2tfZnJvbSgnPElJJywgUiwgaSArIDExNikgKyAoUltpICsgNjZdLCkKICAgIGQsIG4sIF8gPSBFLmdldCgnV29ya2Jvb2snKSBvciBFLmdldCgnQm9vaycpIG9yIChOb25lLCAwLCAwKQogICAgaWYgZCBpcyBOb25lOiByYWlzZSBWYWx1ZUVycm9yKCdjbGFzc2V1ciBpbnRyb3V2YWJsZSBkYW5zIGxlIGZpY2hpZXInKQogICAgaWYgbiA+PSBzZXVpbDogcmV0dXJuIHN1aXRlKGQsIGZhdCwgc2VjdGV1cilbOm5dCiAgICBwZXRpdCA9IHN1aXRlKG5leHQoeFswXSBmb3IgeCBpbiBFLnZhbHVlcygpIGlmIHhbMl0gPT0gNSksIGZhdCwgc2VjdGV1cik7IHggPSBzdWl0ZShtaW5pLCBmYXQsIHNlY3RldXIpOyByZXR1cm4gc3VpdGUoZCwgc3RydWN0LnVucGFjayhmJzx7bGVuKHgpIC8vIDR9SScsIHgpLCBsYW1iZGEgazogcGV0aXRbayAqIHRtOihrICsgMSkgKiB0bV0pWzpuXQoKCmRlZiB0ZXh0ZXMoTSk6CiAgICAiIiJUYWJsZSBkZXMgdGV4dGVzIHBhcnRhZ8Opcy4gVW4gdGV4dGUgcGV1dCDDqnRyZSBjb3Vww6kgZW50cmUgZGV1eCBlbnJlZ2lzdHJlbWVudHMgOiBsYSBzdWl0ZSByZWRvbm5lIGFsb3JzIHNvbiBjb2RhZ2UuIiIiCiAgICBpLCBrLCBwLCBTID0gMCwgMCwgOCwgW107IHRvdGFsID0gc3RydWN0LnVucGFja19mcm9tKCc8SScsIE1bMF0sIDQpWzBdCiAgICBkZWYgYXZhbmNlKCk6CiAgICAgICAgbm9ubG9jYWwgaywgcAogICAgICAgIHdoaWxlIGsgPCBsZW4oTSkgYW5kIHAgPj0gbGVuKE1ba10pOiBrLCBwID0gayArIDEsIDAKICAgIHdoaWxlIGkgPCB0b3RhbDoKICAgICAgICBhdmFuY2UoKQogICAgICAgIGlmIGsgPj0gbGVuKE0pOiBicmVhawogICAgICAgIG4sIG8gPSBzdHJ1Y3QudW5wYWNrX2Zyb20oJzxIQicsIE1ba10sIHApOyBwICs9IDM7IHJpY2hlID0gZXh0ID0gMAogICAgICAgIGlmIG8gJiA4OiByaWNoZSA9IHN0cnVjdC51bnBhY2tfZnJvbSgnPEgnLCBNW2tdLCBwKVswXTsgcCArPSAyCiAgICAgICAgaWYgbyAmIDQ6IGV4dCA9IHN0cnVjdC51bnBhY2tfZnJvbSgnPEknLCBNW2tdLCBwKVswXTsgcCArPSA0CiAgICAgICAgbGFyZ2UsIFQgPSBvICYgMSwgW10KICAgICAgICB3aGlsZSBuOgogICAgICAgICAgICBpZiBwID49IGxlbihNW2tdKToKICAgICAgICAgICAgICAgIGssIHAgPSBrICsgMSwgMDsgbGFyZ2UgPSBNW2tdW3BdICYgMTsgcCArPSAxCiAgICAgICAgICAgIHEgPSBtaW4obiwgKGxlbihNW2tdKSAtIHApIC8vICgyIGlmIGxhcmdlIGVsc2UgMSkpOyB6ID0gTVtrXVtwOnAgKyBxICogKDIgaWYgbGFyZ2UgZWxzZSAxKV0KICAgICAgICAgICAgVC5hcHBlbmQoei5kZWNvZGUoJ3V0Zi0xNi1sZScgaWYgbGFyZ2UgZWxzZSAnbGF0aW4tMScsICdyZXBsYWNlJykpOyBwICs9IGxlbih6KTsgbiAtPSBxCiAgICAgICAgICAgIGlmIG5vdCBxOiByYWlzZSBWYWx1ZUVycm9yKCd0ZXh0ZSBtYWwgY291cMOpJykKICAgICAgICByZXN0ZSA9IHJpY2hlICogNCArIGV4dAogICAgICAgIHdoaWxlIHJlc3RlOgogICAgICAgICAgICBhdmFuY2UoKTsgcSA9IG1pbihyZXN0ZSwgbGVuKE1ba10pIC0gcCk7IHAgKz0gcTsgcmVzdGUgLT0gcQogICAgICAgIFMuYXBwZW5kKCcnLmpvaW4oVCkpOyBpICs9IDEKICAgIHJldHVybiBTCgoKZGVmIHJrKHYpOgogICAgeCA9IGZsb2F0KHYgPj4gMiBpZiBub3QgdiAmIDB4ODAwMDAwMDAgZWxzZSAodiA+PiAyKSAtICgxIDw8IDMwKSkgaWYgdiAmIDIgZWxzZSBzdHJ1Y3QudW5wYWNrKCc8ZCcsIGInXDBcMFwwXDAnICsgc3RydWN0LnBhY2soJzxJJywgdiAmIDB4RkZGRkZGRkMpKVswXQogICAgcmV0dXJuIHggLyAxMDAgaWYgdiAmIDEgZWxzZSB4CgoKZGVmIGZldWlsbGVzKGIsIGdhcmRlcj1Ob25lKToKICAgICIiIntub20gZGUgZmV1aWxsZToge2xpZ25lOiB7Y29sb25uZTogdmFsZXVyfX19IDsgZ2FyZGVyKG5vbSkgZGl0IHNpIHVuZSBmZXVpbGxlIGVzdCB1dGlsZS4iIiIKICAgIFcgPSBmbHV4KGIpOyBQLCBTLCBwLCBGID0gW10sIFtdLCAwLCB7fQogICAgd2hpbGUgcCArIDQgPD0gbGVuKFcpOgogICAgICAgIGMsIG4gPSBzdHJ1Y3QudW5wYWNrX2Zyb20oJzxISCcsIFcsIHApOyBkID0gV1twICsgNDpwICsgNCArIG5dOyBwICs9IDQgKyBuCiAgICAgICAgaWYgYyA9PSAweDg1OiBQLmFwcGVuZCgoc3RydWN0LnVucGFja19mcm9tKCc8SScsIGQpWzBdLCBkWzg6XS5kZWNvZGUoJ3V0Zi0xNi1sZScgaWYgZFs3XSAmIDEgZWxzZSAnbGF0aW4tMScsICdyZXBsYWNlJykpKQogICAgICAgIGVsaWYgYyA9PSAweEZDOgogICAgICAgICAgICBNID0gW2RdCiAgICAgICAgICAgIHdoaWxlIHN0cnVjdC51bnBhY2tfZnJvbSgnPEgnLCBXLCBwKVswXSA9PSAweDNDOiBuID0gc3RydWN0LnVucGFja19mcm9tKCc8SCcsIFcsIHAgKyAyKVswXTsgTS5hcHBlbmQoV1twICsgNDpwICsgNCArIG5dKTsgcCArPSA0ICsgbgogICAgICAgICAgICBTID0gdGV4dGVzKE0pCiAgICAgICAgZWxpZiBjID09IDB4MEE6IGJyZWFrCiAgICBmb3IgZGVidXQsIG5vbSBpbiBQOgogICAgICAgIGlmIGdhcmRlciBhbmQgbm90IGdhcmRlcihub20pOiBjb250aW51ZQogICAgICAgIEwsIHAgPSBGLnNldGRlZmF1bHQobm9tLCB7fSksIGRlYnV0CiAgICAgICAgd2hpbGUgcCArIDQgPD0gbGVuKFcpOgogICAgICAgICAgICBjLCBuID0gc3RydWN0LnVucGFja19mcm9tKCc8SEgnLCBXLCBwKTsgcSA9IHAgKyA0OyBwID0gcSArIG4KICAgICAgICAgICAgaWYgYyA9PSAweDBBOiBicmVhawogICAgICAgICAgICBpZiBjID09IDB4RkQ6IHIsIGssIF8sIGkgPSBzdHJ1Y3QudW5wYWNrX2Zyb20oJzxISEhJJywgVywgcSk7IEwuc2V0ZGVmYXVsdChyLCB7fSlba10gPSBTW2ldCiAgICAgICAgICAgIGVsaWYgYyA9PSAweDIwMzogciwgaywgXywgdiA9IHN0cnVjdC51bnBhY2tfZnJvbSgnPEhISGQnLCBXLCBxKTsgTC5zZXRkZWZhdWx0KHIsIHt9KVtrXSA9IHYKICAgICAgICAgICAgZWxpZiBjID09IDB4MjdFOiByLCBrLCBfLCB2ID0gc3RydWN0LnVucGFja19mcm9tKCc8SEhISScsIFcsIHEpOyBMLnNldGRlZmF1bHQociwge30pW2tdID0gcmsodikKICAgICAgICAgICAgZWxpZiBjID09IDB4QkQ6CiAgICAgICAgICAgICAgICByLCBrID0gc3RydWN0LnVucGFja19mcm9tKCc8SEgnLCBXLCBxKQogICAgICAgICAgICAgICAgZm9yIGkgaW4gcmFuZ2UoKG4gLSA2KSAvLyA2KTogTC5zZXRkZWZhdWx0KHIsIHt9KVtrICsgaV0gPSByayhzdHJ1Y3QudW5wYWNrX2Zyb20oJzxJJywgVywgcSArIDYgKyBpICogNilbMF0pCiAgICAgICAgICAgIGVsaWYgYyA9PSAweDIwNDogciwgaywgXywgbCwgbyA9IHN0cnVjdC51bnBhY2tfZnJvbSgnPEhISEhCJywgVywgcSk7IEwuc2V0ZGVmYXVsdChyLCB7fSlba10gPSBXW3EgKyA5OnEgKyA5ICsgbCAqICgxICsgKG8gJiAxKSldLmRlY29kZSgndXRmLTE2LWxlJyBpZiBvICYgMSBlbHNlICdsYXRpbi0xJywgJ3JlcGxhY2UnKQogICAgcmV0dXJuIEYK'); M = module('pauvrete', 'IiIiVGF1eCBkZSBwYXV2cmV0w6kgZGVzIGNvbW11bmVzIGF2YW50IDIwMjIgKEluc2VlKS4gTGEgbcOpdGhvZGUgYSBjaGFuZ8OpIGVuc3VpdGUgOiBjZXMgYW5uw6llcyBzZSBjb21wYXJlbnQgZW50cmUgZWxsZXMsIHBhcyBhdmVjIGxlcyBjaGlmZnJlcyBkZSAyMDIzLiIiIgppbXBvcnQgY3N2LCBpbywgcmUsIHppcGZpbGUKZnJvbSBkYXRldGltZSBpbXBvcnQgZGF0ZQoKaW1wb3J0IHhscwpmcm9tIGNvbW11biBpbXBvcnQgUmVjb2x0ZSwgZnJhaXMsIHRlbGVjaGFyZ2VyCgpCQVNFID0gJ2h0dHBzOi8vd3d3Lmluc2VlLmZyL2ZyL3N0YXRpc3RpcXVlcy8nClNPVVJDRSA9IHsndGl0cmUnOiAnUmV2ZW51cyBldCBwYXV2cmV0w6kgZGVzIG3DqW5hZ2VzLCAyMDE0IMOgIDIwMjEgKEZpbG9zb2ZpKScsICdlZGl0ZXVyJzogJ0luc2VlJywgJ2xpY2VuY2UnOiAnTGljZW5jZSBPdXZlcnRlIDIuMCcsICd1cmwnOiBCQVNFICsgJzc3NTY4NTU/c29tbWFpcmU9Nzc1Njg1OScsICdmcmVxdWVuY2UnOiAnc8OpcmllIGNsb3NlIDogbGEgbcOpdGhvZGUgYSBjaGFuZ8OpIGVuIDIwMjMnfQpWRVJTSU9OLCBKT1VSUywgTUlOSSA9IDEsIDIwMCwgMzAwMAojIHVuZSBhcmNoaXZlIHBhciBhbm7DqWUgOyBwb3VyIDIwMjEsIGxlcyBjb21tdW5lcyBldCBsZXMgdGVycml0b2lyZXMgcGx1cyBncmFuZHMgc29udCBkYW5zIGRldXggYXJjaGl2ZXMKQU5ORUVTID0geycyMDE0JzogWyczMTI2NDMyL2ZpbG8tcmV2ZW51LXBhdXZyZXRlLW1lbmFnZS0yMDE0LnppcCddLCAnMjAxNyc6IFsnNDUwNzIyNS9iYXNlLWZpbG9zb2ZpLTIwMTdfQ1NWLnppcCddLCAnMjAyMSc6IFsnNzc1Njg1NS9pbmRpYy1zdHJ1Y3QtZGlzdHJpYi1yZXZlbnUtMjAyMS1DT01NVU5FU19jc3YuemlwJywgJzc3NTY4NTUvaW5kaWMtc3RydWN0LWRpc3RyaWItcmV2ZW51LTIwMjEtU1VQUkFfY3N2LnppcCddfQpOSVZFQVUgPSByZS5jb21waWxlKHInXig/OmNjX2ZpbG9zb2ZpX1xkezR9fEZJTE9cZHs0fV9ESVNQX1BBVVZSRVMpXyhDT018REVQfE1FVFJPfE1FVFJPUE9MRSlcLmNzdiQnLCByZS5JKQoKCmRlZiBub21icmUodik6CiAgICBpZiBpc2luc3RhbmNlKHYsIGZsb2F0KTogcmV0dXJuIHJvdW5kKHYsIDEpCiAgICB0cnk6IHJldHVybiByb3VuZChmbG9hdChzdHIodikucmVwbGFjZSgnLCcsICcuJykpLCAxKQogICAgZXhjZXB0IFZhbHVlRXJyb3I6IHJldHVybiBOb25lICAjIMKrIHMgwrsgOiBzZWNyZXQgc3RhdGlzdGlxdWUgOyDCqyBOQSDCuyBvdSB2aWRlIDogbm9uIHB1Ymxpw6kKCgpkZWYgdGFibGVhdXgoeiwgYW4pOgogICAgIiIiKG5pdmVhdSwgbGlnbmVzKSBwb3VyIGNoYXF1ZSB0YWJsZWF1IHV0aWxlIGRlIGwnYXJjaGl2ZSwgcXUnZWxsZSBjb250aWVubmUgZGVzIENTViBvdSB1biBjbGFzc2V1ci4iIiIKICAgIGZvciBuIGluIHoubmFtZWxpc3QoKToKICAgICAgICBjb3VydCA9IG4ucnNwbGl0KCcvJywgMSlbLTFdCiAgICAgICAgaWYgbSA6PSBOSVZFQVUubWF0Y2goY291cnQpOgogICAgICAgICAgICB3aXRoIHoub3BlbihuKSBhcyBmOiB5aWVsZCBtWzFdLnVwcGVyKCksIGNzdi5yZWFkZXIoaW8uVGV4dElPV3JhcHBlcihmLCAndXRmLTgtc2lnJywgJ3JlcGxhY2UnKSwgZGVsaW1pdGVyPSc7JykKICAgICAgICBlbGlmIGNvdXJ0Lmxvd2VyKCkuZW5kc3dpdGgoJy54bHMnKToKICAgICAgICAgICAgZm9yIG5vbSwgTCBpbiB4bHMuZmV1aWxsZXMoei5yZWFkKG4pLCBsYW1iZGEgeDogcmUuZnVsbG1hdGNoKHInQ09NfERFUHxNRVRST1x3KnxGUlx3KicsIHgsIHJlLkkpKS5pdGVtcygpOiB5aWVsZCBub20udXBwZXIoKSwgKFtMW3JdLmdldChrLCAnJykgZm9yIGsgaW4gcmFuZ2UobWF4KExbcl0pICsgMSldIGZvciByIGluIHNvcnRlZChMKSkKCgpkZWYgdGF1eChsaWduZXMsIGFuKToKICAgICIiIntjb2RlOiB0YXV4IGRlIHBhdXZyZXTDqX0gOyBsZXMgdGl0cmVzIGF1LWRlc3N1cyBkZSBsJ2VuLXTDqnRlIHNvbnQgc2F1dMOpcy4iIiIKICAgIFQsIGMgPSB7fSwgTm9uZQogICAgZm9yIGwgaW4gbGlnbmVzOgogICAgICAgIGlmIGMgaXMgTm9uZToKICAgICAgICAgICAgSCA9IFtzdHIoeCkuc3RyaXAoKS51cHBlcigpIGZvciB4IGluIGxdCiAgICAgICAgICAgIGlmICdDT0RHRU8nIGluIEggYW5kIGYnVFA2MHthblsyOl19JyBpbiBIOiBjID0gSC5pbmRleCgnQ09ER0VPJyksIEguaW5kZXgoZidUUDYwe2FuWzI6XX0nKQogICAgICAgICAgICBjb250aW51ZQogICAgICAgIGlmIGxlbihsKSA+IG1heChjKSBhbmQgKHYgOj0gbm9tYnJlKGxbY1sxXV0pKSBpcyBub3QgTm9uZTogVFtzdHIobFtjWzBdXSkuc3RyaXAoKV0gPSB2CiAgICByZXR1cm4gVAoKCmRlZiBhbm5lZShhbiwgYXJjaGl2ZXMpOgogICAgWCA9IHt9CiAgICBmb3IgYiBpbiBhcmNoaXZlczoKICAgICAgICBmb3Igbml2ZWF1LCBMIGluIHRhYmxlYXV4KHppcGZpbGUuWmlwRmlsZShpby5CeXRlc0lPKGIpKSwgYW4pOgogICAgICAgICAgICBUID0gdGF1eChMLCBhbikKICAgICAgICAgICAgaWYgbml2ZWF1LnN0YXJ0c3dpdGgoKCdNRVRSTycsICdGUicpKTogWCB8PSB7J2ZyJzogdiBmb3IgdiBpbiBULnZhbHVlcygpfQogICAgICAgICAgICBlbHNlOiBYIHw9IHsnY29tOicgKyBrLnVwcGVyKCkgaWYgbml2ZWF1ID09ICdDT00nIGVsc2UgJ2RlcDonICsgay5sb3dlcigpOiB2IGZvciBrLCB2IGluIFQuaXRlbXMoKX0KICAgIHJldHVybiBYCgoKZGVmIGNvbGxlY3RlcihjYWNoZT1Ob25lKToKICAgIHIgPSBSZWNvbHRlKCkKICAgIGlmIG5vdCBmcmFpcyhjYWNoZSwgVkVSU0lPTiwgSk9VUlMpOgogICAgICAgIEEgPSB7YW46IGFubmVlKGFuLCBbdGVsZWNoYXJnZXIoQkFTRSArICdmaWNoaWVyLycgKyB1LCBkZWxhaT0yNDApIGZvciB1IGluIFVdKSBmb3IgYW4sIFUgaW4gQU5ORUVTLml0ZW1zKCl9CiAgICAgICAgZm9yIGFuLCBYIGluIEEuaXRlbXMoKToKICAgICAgICAgICAgbiA9IHN1bShib29sKHJlLmZ1bGxtYXRjaChyJ2NvbTpcZFtcZEFCXVxkezN9JywgaykpIGZvciBrIGluIFgpCiAgICAgICAgICAgIGlmIG4gPCBNSU5JIG9yIG5vdCAxMCA8IFguZ2V0KCdmcicsIDApIDwgMjA6IHJhaXNlIFZhbHVlRXJyb3IoZidwYXV2cmV0w6kge2FufSA6IHtufSBjb21tdW5lcywgRnJhbmNlIHtYLmdldCgiZnIiKX0nKQogICAgICAgIEwgPSB7fQogICAgICAgIGZvciBpLCBhbiBpbiBlbnVtZXJhdGUoQSk6CiAgICAgICAgICAgIGZvciBrLCB2IGluIEFbYW5dLml0ZW1zKCk6IEwuc2V0ZGVmYXVsdChrLCBbTm9uZV0gKiBsZW4oQSkpW2ldID0gdgogICAgICAgIGNhY2hlID0geyd2ZXJzaW9uJzogVkVSU0lPTiwgJ2xlJzogZGF0ZS50b2RheSgpLmlzb2Zvcm1hdCgpLCAnYW5zJzogbGlzdChBKSwgJ0wnOiB7azogdiBmb3IgaywgdiBpbiBMLml0ZW1zKCkgaWYgc3VtKHggaXMgbm90IE5vbmUgZm9yIHggaW4gdikgPiAxfX0KICAgIHIuYW5uZXhlc1snY2FjaGUnXSA9IGNhY2hlOyByLm5vdGVzLmFwcGVuZChmIlBhdXZyZXTDqSBhdmFudCAyMDIyIDoge3N1bShrLnN0YXJ0c3dpdGgoJ2NvbTonKSBmb3IgayBpbiBjYWNoZVsnTCddKX0gY29tbXVuZXMsIGFubsOpZXMgeycsICcuam9pbihjYWNoZVsnYW5zJ10pfSIpOyByZXR1cm4gcgo='); o = {}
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
def liens():
    o = {}
    for u in ('https://elnetwork.fr/fil-info/au-dome-de-paris-bruno-retailleau-et-manuel-valls-unis-contre-lislamisme/', 'https://elnetwork.fr/analyse/debat-i24-news-sondage-ifop-commande-elnet-france-i24-news/', 'https://www.lejdd.fr/politique/david-lisnard-pour-mieux-conquerir-lart-de-ne-pas-se-laisser-rallier-192321'): o[u] = art(u, 6000)
    for q in ('Kasbarian Lisnard', 'Lisnard ministre Barnier', 'Lisnard BFMTV temps', 'Lisnard Israël lobby'):
        time.sleep(1)
        try: t = texte(telecharger('https://www.franceinfo.fr/recherche/?request=%s' % Q(q), delai=40)); o['fi:' + q] = [h for h in dict.fromkeys(re.findall(r'href="([^"#]+_\d+\.html)"', t)) if re.search('lisnard|kasbarian|bfm', h)][:14]
        except Exception as e: o['fi:' + q] = repr(e)[:80]
    for h in [x for x in dict.fromkeys(h for k, L in o.items() if k.startswith('fi:') and isinstance(L, list) for h in L)][:7]: o['a:' + h] = art(h if h.startswith('http') else 'https://www.franceinfo.fr' + h, 3500)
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
# envoi 124 1798363792
