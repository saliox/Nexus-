"""Contrôle de disponibilité, pas validation factuelle. Python 3, sans dépendance."""
import json
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.parse import urlsplit
from datetime import datetime, timezone

root = Path(__file__).resolve().parents[1]
rows = json.loads((root / 'data/dossiers.json').read_text(encoding='utf-8'))
urls = sorted({url for row in rows for url in row['sources']})
results = []
for url in urls:
    result = {'url': url, 'checked_at': datetime.now(timezone.utc).isoformat(), 'content_verified': False}
    try:
        if urlsplit(url).scheme != 'https':
            raise ValueError('HTTPS requis')
        with urlopen(Request(url, headers={'User-Agent': 'Nexus-France source availability checker'}), timeout=15) as response:
            result.update(http_status=response.status, final_url=response.geturl(), availability='accessible')
    except Exception as exc:
        result.update(availability='indeterminate', error=str(exc))
    results.append(result)
(root / 'data/source-checks.json').write_text(json.dumps(results, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print(f'{len(results)} sources contrôlées ; aucune validation factuelle automatique.')
