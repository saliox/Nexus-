// Affaires et enquêtes, en tête de fiche. Même présentation pour une personne, un parti ou une entreprise.
import { esc, lien, jour, nb, euros, symbole } from './outils.js';

export const SENS = { // ce que chaque étape veut dire, en une phrase
  'enquête': 'Des enquêteurs vérifient des faits. Personne n’est jugé.',
  'information judiciaire': 'Un juge enquête. Personne n’est encore jugé.',
  'témoin assisté': 'Entendu par le juge avec un avocat, sans être mis en examen.',
  'mise en examen': 'Le juge estime qu’il existe des indices sérieux. Ce n’est pas une condamnation.',
  'renvoi devant un tribunal': 'Un procès est prévu ou en cours. Rien n’est encore jugé.',
  'condamnation non définitive': 'Un recours est possible ou en cours : la présomption d’innocence s’applique toujours.',
  'condamnation définitive': 'Les recours ordinaires sont terminés.',
  'relaxe': 'La justice a jugé la personne non coupable.', 'non-lieu': 'Le juge a arrêté les poursuites, sans procès.',
  'classement sans suite': 'Le parquet a arrêté l’enquête, sans poursuites.',
  'prescription': 'Le délai pour juger est dépassé. La justice ne s’est pas prononcée sur la culpabilité.',
  'convention judiciaire d’intérêt public': 'Une amende payée pour éteindre les poursuites. Ce n’est pas une condamnation.',
  'sanction administrative contestée': 'Prononcée par une autorité, un recours est en cours.', 'sanction administrative définitive': 'Prononcée par une autorité, sans recours restant.',
  'sanction annulée': 'Un juge a annulé la sanction.', 'aucune procédure': 'Aucune procédure judiciaire connue.', 'suite inconnue': 'Nexus n’a pas retrouvé la suite de la procédure.',
  'responsabilité retenue, recours possible': 'Un juge civil ou administratif a retenu une responsabilité. Ce n’est pas une condamnation pénale.', 'accord homologué par un juge': 'Un juge a validé un accord entre les parties. Ce n’est pas une condamnation.',
  'partie plaignante': 'A porté plainte ou demande réparation.', 'autorité': 'A enquêté ou rendu la décision.'
};
const NEUTRES = new Set(['autorité', 'partie plaignante']), maj = s => s[0].toUpperCase() + s.slice(1);
const rejets = f => (f.camp || []).filter(c => c[9] === 'R');
// décision du Conseil constitutionnel rendue dans les trois ans qui suivent l'élection
const suite = (f, c) => (f.cc || []).find(d => /AN|SEN/.test(d[1]) && +d[0].slice(0, 4) - +c[0].slice(0, 4) >= 0 && +d[0].slice(0, 4) - +c[0].slice(0, 4) <= 3);
const JUGE = d => /^Non lieu/.test(d[3]) ? 'Le Conseil constitutionnel n’a pas prononcé d’inéligibilité' : /^In/.test(d[3]) ? `Le Conseil constitutionnel l’a déclaré inéligible${d[5] ? ` pendant ${d[5]}` : ''}` : `Conseil constitutionnel : ${d[3].toLowerCase()}`;

export function affaires(f) {
  const A = [...(f.aff || [])].sort((a, b) => NEUTRES.has(a[5]) - NEUTRES.has(b[5]) || b[3].localeCompare(a[3])), E = [...(f.fui || [])].sort((a, b) => b[3].localeCompare(a[3])), R = rejets(f), n = A.length + E.length + R.length;
  if (!n || (!E.length && !R.length && A.every(a => NEUTRES.has(a[5])))) return ''; // une autorité qui enquête n’est pas « dans une affaire »
  const pers = f.t === 'personne', carte = (onglet, titre, url, corps) => `<li class="affaire"><span class="onglet">${esc(onglet)}</span><div class="chemise"><h3><a href="${url}">${esc(titre)}</a></h3>${corps}</div></li>`;
  const cartes = [
    ...A.map(([id, t, dom, d, role, etape, montant, dit, ns, vu]) => carte(dom, t, '#/fiche/' + encodeURIComponent(id), `<p class="stade">${symbole(etape)}<b>${esc(maj(etape))}</b></p>${SENS[etape] ? `<p class="etiq">${SENS[etape]}</p>` : ''}<p>${esc(role)}.${montant && !/€|euro/.test(role) ? ` Montant : ${euros(montant)}.` : ''}</p>${dit.length ? `<p class="dit"><b>Réponse :</b> ${dit.map(esc).join(' ')}</p>` : ''}<p class="etiq">${jour(d)}. ${ns > 1 ? `${ns} sources consultées` : 'Une source consultée'} le ${jour(vu)}.</p>`)),
    ...E.map(([id, t, role, d, media]) => carte('Enquête de presse', t, '#/fuites?e=' + encodeURIComponent(id), `<p class="stade">${symbole('')}<b>Pas une procédure judiciaire</b></p><p>Rôle : ${esc(role)}.</p><p class="etiq">${jour(d)}. Révélé par ${esc(media)}. Être cité ne prouve aucune faute.</p>`)),
    ...R.map(c => carte('Compte de campagne', `${c[1]} ${c[0]} : compte rejeté par la commission de contrôle`, lien(c[10]), `${(d => d ? `<p class="stade">${symbole(/^Non lieu/.test(d[3]) ? 'non-lieu' : 'décision définitive')}<b>${esc(JUGE(d))}</b></p><p class="etiq">${jour(d[0])}. <a href="${lien(d[4])}" rel="noopener">Décision officielle</a></p>` : `<p class="stade">${symbole('en cours')}<b>Décision administrative</b></p><p class="etiq">Le juge de l’élection examine ensuite le compte et peut décider autrement. Nexus n’a pas retrouvé sa décision au nom de cette personne.</p>`)(suite(f, c))}`))
  ];
  const ouverte = pers && A.some(a => /enqu|information|examen|renvoi|non définitive|suite inconnue|témoin/.test(a[5]));
  return `<section class="affaires"><h2>Affaires et enquêtes <span class="note">${nb(n)}</span></h2>${ouverte ? '<p class="note">Toute personne est présumée innocente tant qu’elle n’est pas condamnée définitivement.</p>' : ''}<ul>${cartes.slice(0, 6).join('')}</ul>${cartes.length > 6 ? `<details><summary><b>Voir les ${cartes.length - 6} autres</b></summary><ul>${cartes.slice(6).join('')}</ul></details>` : ''}</section>`;
}
