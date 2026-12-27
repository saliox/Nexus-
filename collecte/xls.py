"""Lecture des anciens classeurs Excel (.xls, BIFF8), sans bibliothèque à installer. Seules les valeurs sont lues, jamais les formules ni les macros."""
import struct

FIN = 0xFFFFFFFA  # au-delà : marques de fin ou de secteur spécial
LIMITE = 80_000_000


def flux(b):
    """Extrait le classeur du conteneur OLE2 : une petite arborescence de secteurs chaînés."""
    if b[:8] != b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1' or len(b) > LIMITE: raise ValueError('ce fichier n’est pas un classeur .xls')
    t, tm = 1 << struct.unpack_from('<H', b, 30)[0], 1 << struct.unpack_from('<H', b, 32)[0]
    rep, seuil, mini, _, difat, _ = struct.unpack_from('<I4xIIIII', b, 48)
    secteur = lambda n, *_: b[(n + 1) * t:(n + 2) * t]
    F, vus = [s for s in struct.unpack_from('<109I', b, 76) if s < FIN], set()
    while difat < FIN and difat not in vus:
        vus.add(difat); x = struct.unpack(f'<{t // 4}I', secteur(difat)); F += [s for s in x[:-1] if s < FIN]; difat = x[-1]
    fat = [n for s in F for n in struct.unpack(f'<{t // 4}I', secteur(s).ljust(t, b'\xff'))]

    def suite(n, table, lire):
        out, vus = [], set()
        while n < FIN and n < len(table):
            if n in vus: raise ValueError('chaîne de secteurs en boucle')
            vus.add(n); out.append(lire(n)); n = table[n]
        return b''.join(out)

    R = suite(rep, fat, secteur); E = {}
    for i in range(0, len(R) - 127, 128):
        l = struct.unpack_from('<H', R, i + 64)[0]
        if l: E[R[i:i + max(0, l - 2)].decode('utf-16-le', 'replace')] = struct.unpack_from('<II', R, i + 116) + (R[i + 66],)
    d, n, _ = E.get('Workbook') or E.get('Book') or (None, 0, 0)
    if d is None: raise ValueError('classeur introuvable dans le fichier')
    if n >= seuil: return suite(d, fat, secteur)[:n]
    petit = suite(next(x[0] for x in E.values() if x[2] == 5), fat, secteur); x = suite(mini, fat, secteur); return suite(d, struct.unpack(f'<{len(x) // 4}I', x), lambda k: petit[k * tm:(k + 1) * tm])[:n]


def textes(M):
    """Table des textes partagés. Un texte peut être coupé entre deux enregistrements : la suite redonne alors son codage."""
    i, k, p, S = 0, 0, 8, []; total = struct.unpack_from('<I', M[0], 4)[0]
    def avance():
        nonlocal k, p
        while k < len(M) and p >= len(M[k]): k, p = k + 1, 0
    while i < total:
        avance()
        if k >= len(M): break
        n, o = struct.unpack_from('<HB', M[k], p); p += 3; riche = ext = 0
        if o & 8: riche = struct.unpack_from('<H', M[k], p)[0]; p += 2
        if o & 4: ext = struct.unpack_from('<I', M[k], p)[0]; p += 4
        large, T = o & 1, []
        while n:
            if p >= len(M[k]):
                k, p = k + 1, 0; large = M[k][p] & 1; p += 1
            q = min(n, (len(M[k]) - p) // (2 if large else 1)); z = M[k][p:p + q * (2 if large else 1)]
            T.append(z.decode('utf-16-le' if large else 'latin-1', 'replace')); p += len(z); n -= q
            if not q: raise ValueError('texte mal coupé')
        reste = riche * 4 + ext
        while reste:
            avance(); q = min(reste, len(M[k]) - p); p += q; reste -= q
        S.append(''.join(T)); i += 1
    return S


def rk(v):
    x = float(v >> 2 if not v & 0x80000000 else (v >> 2) - (1 << 30)) if v & 2 else struct.unpack('<d', b'\0\0\0\0' + struct.pack('<I', v & 0xFFFFFFFC))[0]
    return x / 100 if v & 1 else x


def feuilles(b, garder=None):
    """{nom de feuille: {ligne: {colonne: valeur}}} ; garder(nom) dit si une feuille est utile."""
    W = flux(b); P, S, p, F = [], [], 0, {}
    while p + 4 <= len(W):
        c, n = struct.unpack_from('<HH', W, p); d = W[p + 4:p + 4 + n]; p += 4 + n
        if c == 0x85: P.append((struct.unpack_from('<I', d)[0], d[8:].decode('utf-16-le' if d[7] & 1 else 'latin-1', 'replace')))
        elif c == 0xFC:
            M = [d]
            while struct.unpack_from('<H', W, p)[0] == 0x3C: n = struct.unpack_from('<H', W, p + 2)[0]; M.append(W[p + 4:p + 4 + n]); p += 4 + n
            S = textes(M)
        elif c == 0x0A: break
    for debut, nom in P:
        if garder and not garder(nom): continue
        L, p = F.setdefault(nom, {}), debut
        while p + 4 <= len(W):
            c, n = struct.unpack_from('<HH', W, p); q = p + 4; p = q + n
            if c == 0x0A: break
            if c == 0xFD: r, k, _, i = struct.unpack_from('<HHHI', W, q); L.setdefault(r, {})[k] = S[i]
            elif c == 0x203: r, k, _, v = struct.unpack_from('<HHHd', W, q); L.setdefault(r, {})[k] = v
            elif c == 0x27E: r, k, _, v = struct.unpack_from('<HHHI', W, q); L.setdefault(r, {})[k] = rk(v)
            elif c == 0xBD:
                r, k = struct.unpack_from('<HH', W, q)
                for i in range((n - 6) // 6): L.setdefault(r, {})[k + i] = rk(struct.unpack_from('<I', W, q + 6 + i * 6)[0])
            elif c == 0x204: r, k, _, l, o = struct.unpack_from('<HHHHB', W, q); L.setdefault(r, {})[k] = W[q + 9:q + 9 + l * (1 + (o & 1))].decode('utf-16-le' if o & 1 else 'latin-1', 'replace')
    return F
