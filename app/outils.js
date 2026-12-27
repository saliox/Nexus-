// Échappe tout, puis pose les espaces insécables de la typographie française.
export const esc = s => String(s ?? '').replace(/« /g, '«\u00a0').replace(/(\d) (?=\d{3}(?!\d))/g, '$1\u202f').replace(/ (»|[:;?!%€])/g, '\u00a0$1').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
export const trace = d => /^[\dMLHVCSQTAZmlhvcsqtaz.,\s-]*$/.test(d) ? d : ''; // dessin d'une carte : des chiffres et des lettres de tracé, rien d'autre
export const lien = u => /^https?:\/\//i.test(u || '') ? esc(u.replace(/^http:/i, 'https:')) : '#'; // jamais « javascript: », jamais de lien non chiffré
export const nb = n => Number(n).toLocaleString('fr-FR');
const M = 'janvier février mars avril mai juin juillet août septembre octobre novembre décembre'.split(' ');
export const jour = d => { if (!d) return ''; const [a, m, j] = d.slice(0, 10).split('-'); return !m ? a : !j ? `${M[m - 1]} ${a}` : `${+j === 1 ? '1er' : +j} ${M[m - 1]} ${a}`; };
export const euros = v => { const f = (x, u) => x.toLocaleString('fr-FR', { maximumFractionDigits: x < 10 ? 2 : x < 100 ? 1 : 0 }) + '\u00a0' + u, s = x => x < 2 ? '' : 's'; return v >= 1e9 ? f(v / 1e9, `milliard${s(v / 1e9)}\u00a0€`) : v >= 1e6 ? f(v / 1e6, `million${s(v / 1e6)}\u00a0€`) : v.toLocaleString('fr-FR', { maximumFractionDigits: 2 }) + '\u00a0€'; };
export const periode = (a, b) => a && b ? (a.slice(0, 4) === b.slice(0, 4) ? a.slice(0, 4) : `${a.slice(0, 4)}–${b.slice(0, 4)}`) : a ? `depuis ${a.slice(0, 4)}` : b ? `jusqu’en ${b.slice(0, 4)}` : '';
export const TYPES = { personne: ['pe', 'Responsable public'], representant: ['ri', 'Représentant d’intérêts'], organisation: ['or', 'Organisation'], parti: ['or', 'Parti politique'], institution: ['in', 'Institution'], decision: ['do', 'Décision'], dossier: ['do', 'Dossier'], proprietaire: ['mp', 'Propriétaire de médias'], media: ['me', 'Média'], sondage: ['so', 'Sondage'] };
export const NOMS = Object.keys(TYPES);
const formes = { pe: '<circle cx="12" cy="12" r="9"/>', mp: '<circle cx="12" cy="12" r="9"/>', me: '<path d="M3 4h18v12h-8l-4 4.5V16H3z"/>', so: '<path d="M3 21V12h5v9zM9.5 21V4h5v17zM16 21v-6h5v6z"/>', or: '<rect x="4" y="4" width="16" height="16" rx="2"/>', ri: '<path d="M12 2l10 10-10 10L2 12z"/>', in: '<path d="M7 3.5h10l5 8.5-5 8.5H7L2 12z"/>', do: '<path d="M3 20V5h7l2 3h9v12z"/>' };
export const forme = t => { const k = TYPES[t]?.[0] || 'or'; return `<svg class="f t-${k}" viewBox="0 0 24 24" aria-hidden="true">${formes[k]}</svg>`; };
// initiales dans la forme du type : cercle pour une personne, carré pour une organisation, losange, hexagone, chemise
export const avatar = (t, n) => { const k = TYPES[t]?.[0] || 'or', m = n.replace(/\([^)]*\)/g, '').split(' ').filter(x => /^[\p{Lu}\d]/u.test(x)); return `<svg class="avatar a-${k}" viewBox="0 0 24 24" aria-hidden="true">${formes[k]}<text x="12" y="${k === 'me' ? 12.6 : k === 'do' ? 16.8 : 14.7}">${esc((m[0]?.[0] || n[0] || '') + (m[1]?.[0] || ''))}</text></svg>`; };
export const formeG = (t, x, y, e = 1) => { const k = TYPES[t]?.[0] || 'or'; return `<g class="t-${k}" transform="translate(${x - 12 * e} ${y - 12 * e}) scale(${e})">${formes[k]}</g>`; };
export const ligne = (id, type, nom, s, d = '', url) => `<li><a class="ligne" href="${url || '#/fiche/' + encodeURIComponent(id)}">${forme(type)}<span><b>${esc(nom)}</b>${s ? `<span class="s">${esc(s)}</span>` : ''}</span><span class="d">${esc(d)}</span></a></li>`;
// étape de procédure : symbole sans couleur, toujours doublé d'un libellé
export const symbole = e => {
  const n = /^(relaxes?|acquittements?|non-lieux?|classement|prescription)(?=$|[ ,;])(?!.*condamn)|annulée/i.test(e) ? 'barre' : /^(mises? en examen|(deux )?enquêtes?|informations? judiciaires?|instruction|plainte|renvoi)(?=$|[ ,;])/i.test(e) ? 'vide'
    : /retiré son appel|^sanction définitive|, sans (appel|recours)|reconnaissance de culpabilité|^peine acceptée/i.test(e) ? 'plein' : /non définitive|contestée|en cours|recours possible|première instance|(appel|recours) annoncé/i.test(e) ? 'demi' : /définiti[fv]|convention|terminée|homologué|plaider-coupable|^accord |^règlement /i.test(e) ? 'plein' : /en appel|pourvoi/i.test(e) ? 'demi' : 'vide';
  return `<svg class="gl" viewBox="0 0 18 18" aria-hidden="true"><circle cx="9" cy="9" r="7" fill="${n === 'plein' ? 'currentColor' : 'none'}" stroke="currentColor" stroke-width="2"/>${n === 'demi' ? '<path d="M9 2a7 7 0 010 14z" fill="currentColor"/>' : n === 'barre' ? '<path d="M4 14L14 4" stroke="currentColor" stroke-width="2"/>' : ''}</svg>`;
};
// [titre vu depuis l'origine, titre vu depuis la cible, phrase]
export const REL = {
  detient: ['Actions déclarées dans de grandes sociétés', 'Élus qui déclarent des actions', (a, b, d) => `${a} a déclaré détenir des actions de ${b}${d ? ` (${d})` : ''}`],
  voyage: ['Voyages et cadeaux offerts par', 'Élus ayant déclaré un voyage ou un cadeau', (a, b, d) => `${a} a déclaré un ${d || 'voyage ou un cadeau'} offert par ${b}`],
  influence: ['États étrangers représentés', 'Agissent en France pour ce pays', (a, b) => `${a} a déclaré agir en France pour le compte de : ${b}`],
  dossier: ['Dossiers', 'Acteurs du dossier', (a, b, d) => `${a}, ${d || 'cité'} dans « ${b} »`],
  convention: ['Conventions judiciaires', 'Entreprise signataire', (a, b, d) => `${a} a signé une convention judiciaire d’intérêt public${d > 0 ? `, ${euros(+d)} d’amende` : ''}. Ce n’est pas une condamnation`],
  sanction: ['Décisions de sanction', 'Entreprises sanctionnées', (a, b, d) => `${a}, sanctionnée${d > 0 ? ' à hauteur de ' + euros(+d) : ''} : ${b}`],
  propriete: ['Possède', 'Propriétaires', (a, b, d) => `${a} possède ${d ? d.replace(/^contrôle/, 'le contrôle') + (/^en \d/.test(d) ? ' : ' : ' de ') : ''}${b}`],
  dirige: ['Fonctions dans des entreprises', 'Dirigeants connus du registre', (a, b, d) => `${a} exerce une fonction dans ${b}${d ? ` (${d.toLowerCase()})` : ''}`],
  marche: ['Principaux acheteurs publics', 'Entreprises titulaires de marchés', (a, b, d) => `${a} est titulaire de marchés publics passés par ${b}${d ? ` (${d})` : ''}`],
  commande: ['Sondages commandés', 'Commandé par', (a, b) => `${a} a commandé le sondage « ${b} »`],
  realise: ['Sondages réalisés', 'Réalisé par', (a, b) => `${a} a réalisé le sondage « ${b} »`],
  gouvernement: ['Fonctions gouvernementales', 'Membres du gouvernement', (a, b, d) => `${a}, ${d || 'membre'}, ${b}`],
  groupe: ['Groupes politiques', 'Membres', (a, b, d) => `${a} a siégé au groupe ${b}${d ? ` (${d})` : ''}`],
  rattachement: ['Rattachements à un parti', 'Parlementaires rattachés', (a, b) => `${a} s’est rattaché à ${b} pour l’aide publique aux partis`],
  client: ['Clients déclarés', 'Représentée par', (a, b, d) => `${a} déclare représenter ${b}${d ? ` (${d.toLowerCase()})` : ''}`],
  membre: ['Adhésions déclarées', 'Organisations adhérentes', (a, b) => `${a} déclare être membre de ${b}`],
  parrainage: ['Parrainages présidentiels', 'Parrainages de parlementaires', (a, b, d) => `${a} a parrainé ${b}${d ? ` (${d.toLowerCase()})` : ''}`],
  organisme: ['Organismes extraparlementaires', 'Membres', (a, b, d) => `${a} a siégé à : ${b}${d ? ` (${d})` : ''}`],
  enquete: ['Commissions d’enquête', 'Membres', (a, b, d) => `${a} a siégé à : ${b}${d ? ` (${d})` : ''}`],
  commission: ['Commissions et délégations', 'Membres', (a, b, d) => `${a} a siégé à : ${b}${d ? ` (${d})` : ''}`],
  etudes: ['Groupes d’études', 'Membres', (a, b, d) => `${a} a participé au groupe d’études ${b}${d ? ` (${d})` : ''}`],
  amitie: ['Groupes d’amitié', 'Membres', (a, b, d) => `${a} a participé au groupe d’amitié ${b}${d ? ` (${d})` : ''}`]
};
// barres horizontales : un vrai tableau, lisible au lecteur d'écran et sans style écrit dans le HTML
export const barres = (L, fmt = nb, titre = 'Année', haut = 0, vers = null) => { const m = haut || Math.max(...L.map(l => l[1])) || 1; return `<table class="barres${L.some(l => String(l[0]).length > 9) ? ' long' : ''}"><thead class="cache"><tr><th>${titre}</th><th></th><th>Valeur</th></tr></thead><tbody>${L.map(([n, v], i) => `<tr><th scope="row">${vers ? `<a href="${vers(i)}">${esc(n)}</a>` : esc(n)}</th><td><svg viewBox="0 0 100 10" preserveAspectRatio="none" aria-hidden="true"><rect width="${Math.max(.6, v / m * 100).toFixed(1)}" height="10"/></svg></td><td class="num">${fmt(v)}</td></tr>`).join('')}</tbody></table>`; };

// issues d'une affaire, dans le même ordre partout : les relaxes d'abord, pour qu'elles se voient autant que le reste
export const ISSUES = { favorable: ['Relaxe, non-lieu, classement, annulation', /relaxe|non-lieu|classement|annulée/], definitive: ['Condamnation définitive', /^condamnation définitive/], provisoire: ['Condamnation avec recours possible', /non définitive/], cours: ['Enquête ou procès en cours', /^enquête|information judiciaire|mise en examen|renvoi|témoin/], civile: ['Décision civile ou accord validé par un juge', /^responsabilité|^accord/], autorite: ['Sanction d’une autorité ou accord avec la justice', /^sanction administrative|convention/] };
