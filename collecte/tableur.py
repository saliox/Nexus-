"""Lecture directe d'un classeur (.xlsx ou .ods), feuille par feuille. La bibliothèque standard suffit pour des tableaux simples."""
import io, re, zipfile
from html import unescape

nu = lambda s: unescape(re.sub(r'\s+', ' ', re.sub('<[^>]+>', ' ', s))).strip()


class Classeur:
    def __init__(self, octets):
        self.z = zipfile.ZipFile(io.BytesIO(octets)); noms = self.z.namelist(); w = self.z.read('xl/workbook.xml').decode()
        rel = dict((i, c) for c, i in re.findall(r'<Relationship [^>]*?Target="([^"]+)"[^>]*?Id="([^"]+)"', self.z.read('xl/_rels/workbook.xml.rels').decode())); rel |= dict(re.findall(r'<Relationship [^>]*?Id="([^"]+)"[^>]*?Target="([^"]+)"', self.z.read('xl/_rels/workbook.xml.rels').decode()))
        self.f = {unescape(n): 'xl/' + rel[i].removeprefix('/xl/') for n, i in re.findall(r'<sheet [^>]*?name="([^"]+)"[^>]*?r:id="([^"]+)"', w)}
        self.ch = [nu(re.sub(r'(?s)<rPh.*?</rPh>', '', m)) for m in re.findall(r'(?s)<si>(.*?)</si>', self.z.read('xl/sharedStrings.xml').decode())] if 'xl/sharedStrings.xml' in noms else []

    def noms(self): return list(self.f)

    def lignes(self, nom):
        for q in re.findall(r'(?s)<row[ >].*?</row>', self.z.read(self.f[nom]).decode()):
            L = []
            for a, c in re.findall(r'(?s)<c ([^>]*?)(?:/>|>(.*?)</c>)', q):
                col = 0
                for x in re.search(r'r="([A-Z]+)', a)[1]: col = col * 26 + ord(x) - 64
                v = re.search(r'(?s)<v>(.*?)</v>', c or ''); t = re.search(r'(?s)<t[^>]*>(.*?)</t>', c or '')
                L += [''] * (col - 1 - len(L)); L.append(self.ch[int(v[1])] if v and 't="s"' in a else unescape(v[1]) if v else unescape(t[1]) if t else '')
            yield L


def lignes_ods(octets):
    """Lignes de la première feuille d'un classeur .ods, cellules répétées comprises."""
    x = zipfile.ZipFile(io.BytesIO(octets)).read('content.xml').decode(); x = x[x.find('<table:table '):]; x = x[:x.find('</table:table>')]
    for q in re.findall(r'(?s)<table:table-row[^>]*?(?:/>|>.*?</table:table-row>)', x):
        L = []
        for a, c in re.findall(r'(?s)<table:(?:covered-)?table-cell([^>]*?)(?:/>|>(.*?)</table:(?:covered-)?table-cell>)', q):
            n = int((re.search(r'number-columns-repeated="(\d+)"', a) or [0, 1])[1]); v = re.search(r'office:value="([^"]+)"', a); L += [v[1] if v else nu(c or '')] * min(n, 40)
        yield L
