try { document.documentElement.dataset.theme = localStorage.getItem('apparence') === 'sombre' ? 'sombre' : 'clair'; } catch { document.documentElement.dataset.theme = 'clair'; }
