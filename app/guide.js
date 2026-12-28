// Deux pages d'aide : par où commencer, et le sens des mots. Chargé à la demande.
import { esc } from './outils.js';
import { norm } from './donnees.js';
import { SENS } from './affaires.js';

/* ---------- par où commencer ---------- */
const QUESTIONS = [
  ['Aujourd’hui', [
    ['Que s’est-il passé ces derniers jours ?', '#/nouveau', 'Affaires, votes, lois, sondages et sanctions des quinze derniers jours.']]],
  ['Là où tu habites', [
    ['Qui me représente ?', '#/commune', 'Écris le nom de ta commune : maire, député, sénateurs.'],
    ['L’eau du robinet est-elle conforme ?', '#/commune', 'Les contrôles officiels de l’année, commune par commune.'],
    ['Combien vaut un logement ici ?', '#/commune', 'Le prix du m² des appartements et des maisons vendus.'],
    ['La taxe foncière est-elle élevée ici ?', '#/commune', 'Le taux de ta commune, à côté du département et du pays.'],
    ['Manque-t-on de médecins ?', '#/sante', 'Médecins, lits et maternités, département par département.'],
    ['Quelles écoles, quels médecins ?', '#/commune', 'Les écoles et leurs résultats, et vingt services comptés par l’Insee.'],
    ['Où trouver le carburant le moins cher ?', '#/commune', 'Les prix déclarés par les stations de ta commune.'],
    ['Combien coûte une maison de retraite ?', '#/commune', 'Le prix par jour de chaque Ehpad de ta commune.'],
    ['Les restaurants d’ici sont-ils propres ?', '#/commune', 'Le résultat des contrôles d’hygiène sur un an.'],
    ['Quels délits sont enregistrés ici ?', '#/commune', 'Les chiffres de la police et de la gendarmerie, avec leurs limites.']]],
  ['La vie de tous les jours', [
    ['Qu’est-ce qui a le plus augmenté ?', '#/prix', 'Électricité, œufs, essence, loyers : la hausse depuis la date de ton choix.'],
    ['Mon train est-il souvent en retard ?', '#/trains', 'Trains régionaux, TGV et lignes d’Île-de-France.'],
    ['Combien de morts sur la route ?', '#/route', 'Année par année, mois par mois et par département.'],
    ['Combien de personnes arrivent en France ?', '#/immigration', 'Titres de séjour, asile, départs, naturalisations.']]],
  ['Un élu ou un candidat', [
    ['Que possèdent les ministres ?', '#/ministres', 'Leurs biens et leurs dettes déclarés, et leurs réponses aux députés.'],
    ['Combien gagnent-ils ?', '#/salaires', 'Président, ministres, députés, maires : montants officiels.'],
    ['Qui conseille les ministres ?', '#/nominations?v=cabinets', 'Chaque arrivée et chaque départ depuis 2012.'],
    ['Qui vient d’être nommé à un poste public ?', '#/nominations', 'Préfets, ambassadeurs, présidents d’organismes.'],
    ['Qui sont nos élus ?', '#/portrait', 'Leur âge, leur métier, la part des femmes, leur expérience.'],
    ['Qui est mon député ? Que vote-t-il ?', '#/carte', 'Touche ton département, puis un nom.'],
    ['De quel parti vote-t-il le plus proche ?', '#/duel', 'Écris son nom : ses votes sont comparés à ceux de chaque parti.'],
    ['Quels intérêts a-t-il déclarés ?', '#/interets', 'Actions, autres métiers, fonctions dans des entreprises.'],
    ['Qui lui a payé un voyage ou un cadeau ?', '#/etranger', 'Avec le pays, la date et le payeur.'],
    ['Qui se présente en 2027 ?', '#/presidentielle', 'Les mêmes informations pour chaque candidat.']]],
  ['Les lois et les partis', [
    ['Quels partis votent ensemble ?', '#/partis', 'Choisis-en deux : tu vois les textes où ils s’opposent.'],
    ['Comment ma commune a-t-elle voté ?', '#/commune', 'Présidentielle de 2022 et législatives de 2024.'],
    ['Qui a voté cette loi ?', '#/votes', 'Cherche un sujet : retraites, immigration, logement…'],
    ['Les votes suivent-ils les programmes ?', '#/programmes', 'Ce qui était écrit en 2024, à côté des votes depuis.'],
    ['Cette loi est-elle vraiment appliquée ?', '#/application', 'Les décrets publiés, et ceux qui manquent encore.'],
    ['Comment passer une loi sans vote ?', '#/49-3', 'L’article 49.3, expliqué, avec chaque utilisation.'],
    ['Qui peut annuler une loi ?', '#/sages', 'Les membres du Conseil constitutionnel, et qui les a choisis.'],
    ['Que permettent les lois de surveillance ?', '#/libertes', 'Treize lois depuis 2015, en phrases simples.']]],
  ['L’argent', [
    ['Où vont mes impôts ?', '#/depenses', 'Sur 1 000 € d’argent public, la part des retraites, de la santé, de l’école…'],
    ['Que coûtent les niches fiscales ?', '#/niches', 'Chaque avantage d’impôt, avec son coût.'],
    ['Combien dépense ma commune ?', '#/commune', 'Budget, dette, impôts et logements sociaux.'],
    ['Que reçoivent les grandes entreprises ?', '#/aides-entreprises', 'Les montants donnés au Sénat par leurs dirigeants.'],
    ['À quelles associations l’État donne-t-il ?', '#/subventions', 'Les plus aidées, ministère par ministère.'],
    ['D’où vient l’argent des syndicats et du patronat ?', '#/syndicats', 'Ce que le fonds commun verse à chaque organisation.'],
    ['Combien gagnent les mieux payés des agences publiques ?', '#/operateurs', 'Le total des dix plus hauts salaires de chaque agence.'],
    ['Que doit la France ?', '#/economie', 'La dette, le chômage et la croissance, année après année.'],
    ['Est-ce différent chez nos voisins ?', '#/voisins', '33 chiffres : impôts, salaires, santé, sécurité, immigration, école…'],
    ['Qui fait du lobbying sur les retraites, le tabac, les pesticides ?', '#/sujets', 'Choisis un sujet : organisations, demandes et décideurs contactés.'],
    ['Avec qui la France vote-t-elle à l’ONU ?', '#/onu', 'Chaque vote depuis 2012, et les pays les plus proches.'],
    ['Quelles entreprises font du lobbying ?', '#/entreprises', 'Leurs comptes, leurs dépenses de lobbying et les aides reçues.']]],
  ['La justice', [
    ['Quelles affaires concernent un parti ?', '#/dossiers', 'Choisis le parti dans la liste. Les relaxes y sont aussi.'],
    ['La France respecte-t-elle les droits de l’homme ?', '#/cedh', 'Les arrêts de la Cour européenne, droit par droit.'],
    ['Combien de condamnations par parti ?', '#/condamnations', 'Des totaux depuis 2000, et pourquoi ils ne suffisent pas.'],
    ['La corruption est-elle souvent jugée ?', '#/probite', 'Les chiffres officiels, et les peines.'],
    ['Qui a payé après une pollution ?', '#/autorites?a=cjipe', 'Les accords signés avec la justice, et ce qui s’est passé.'],
    ['Qui est en prison, et pourquoi ?', '#/prisons', 'Nombre de détenus, faits, durée des peines, et chaque prison.'],
    ['Que montrent les chiffres sur l’usage de la force ?', '#/force', 'Police, gendarmerie, médias et associations, côte à côte.'],
    ['Que veut dire « mise en examen » ?', '#/lexique', 'Les mots de la justice et du Parlement, en une phrase.']]],
  ['Les médias et les sondages', [
    ['À qui appartient ce média ?', '#/medias', 'Le propriétaire, et ce que le régulateur a décidé.'],
    ['Qui a payé ce sondage ?', '#/sondages', 'Le commanditaire, les questions et les candidats absents.'],
    ['Cette phrase est-elle vraie ?', '#/verifications', 'Ce que des journalistes ont vérifié, avec l’article.']]]
];
export async function guide(o) {
  o.poser(`<h1 tabindex="-1">Par où commencer ?</h1><p class="intro">Nexus rassemble ce que des sources officielles et des enquêtes de presse disent des élus, des partis, des entreprises et des médias. Chaque information a sa source.</p>
    <p>Pour trouver quelqu’un, écris son nom dans la barre du haut. Sinon, choisis une question.</p>
    ${QUESTIONS.map(([t, L]) => `<h2>${t}</h2><ul class="liste">${L.map(([q, h, d]) => `<li class="act"><p><a href="${h}"><b>${q}</b></a></p><p class="etiq">${d}</p></li>`).join('')}</ul>`).join('')}
    <h2>Trois choses à savoir</h2><ul><li>Un lien montre un fait. Il ne prouve ni complicité ni faute.</li><li>Une information absente n’est pas une information cachée : elle peut simplement manquer dans les sources suivies.</li><li>Nexus ne donne pas de note et ne dit pas pour qui voter.</li></ul>
    <p class="actions"><a class="bouton creux" href="#/methode">Comment les informations sont vérifiées</a><a class="bouton creux" href="#/lexique">Le sens des mots</a></p>`);
}

/* ---------- lexique ---------- */
const MOTS = {
  'La justice': [
    ...['enquête', 'information judiciaire', 'témoin assisté', 'mise en examen', 'renvoi devant un tribunal', 'condamnation non définitive', 'condamnation définitive', 'relaxe', 'non-lieu', 'classement sans suite', 'prescription', 'convention judiciaire d’intérêt public'].map(k => [k, SENS[k]]),
    ['appel', 'Demander qu’une cour rejuge toute l’affaire.'], ['pourvoi en cassation', 'Demander à la plus haute cour de vérifier que la loi a été bien appliquée. Elle ne rejuge pas les faits.'], ['sursis', 'Une peine de prison qui n’est pas exécutée, sauf nouvelle condamnation.'], ['inéligibilité', 'Interdiction d’être candidat à une élection pendant une durée fixée.'], ['partie civile', 'La victime qui demande réparation pendant le procès.'], ['parquet', 'Les magistrats qui décident de poursuivre et demandent une peine. Ils ne jugent pas.'], ['parquet national financier', 'Le parquet spécialisé dans la corruption et la grande fraude fiscale.'],
    ['prise illégale d’intérêts', 'Décider, comme élu ou agent public, d’une affaire où l’on a un intérêt personnel.'], ['favoritisme', 'Donner un marché public sans respecter l’égalité entre les entreprises.'], ['détournement de fonds publics', 'Utiliser l’argent public pour autre chose que ce qui était prévu.'], ['plaider-coupable', 'La personne reconnaît les faits et accepte une peine, qu’un juge valide.']],
  'Le Parlement': [
    ['amendement', 'Une proposition pour modifier un texte pendant sa discussion.'], ['vote public', 'Un vote où le choix de chaque député est enregistré. On dit aussi « scrutin public ». Beaucoup de votes se font à main levée, sans trace individuelle.'], ['motion de censure', 'Un vote pour renverser le gouvernement. Seuls les votes pour sont comptés.'], ['49.3', 'L’article qui permet au gouvernement de faire passer un texte sans vote, sauf si une motion de censure est adoptée.'], ['ordonnance', 'Une règle écrite par le gouvernement, avec l’autorisation du Parlement.'], ['groupe politique', 'Des députés ou des sénateurs qui siègent ensemble. Un groupe peut réunir plusieurs partis.'], ['commission mixte paritaire', 'Sept députés et sept sénateurs qui cherchent un texte commun quand les deux assemblées ne sont pas d’accord.'], ['commission d’enquête', 'Des parlementaires qui enquêtent sur un sujet pendant six mois au plus. Elle ne juge personne.'], ['déport', 'Un élu se retire d’un débat, parce qu’il a un lien avec le sujet.']],
  'L’argent et l’influence': [
    ['représentant d’intérêts', 'Une personne ou une organisation qui cherche à influencer une décision publique. On dit aussi « lobbyiste ». C’est légal et déclaré.'], ['HATVP', 'La Haute Autorité pour la transparence de la vie publique. Elle reçoit les déclarations des élus et le registre du lobbying.'], ['subvention', 'De l’argent public donné, sans remboursement.'], ['marché public', 'Un contrat payé par une administration pour acheter un travail, un produit ou un service.'], ['opérateur de l’État', 'Un organisme public financé surtout par l’État : université, musée, agence.'], ['dette publique', 'Ce que doivent l’État, la Sécurité sociale et les collectivités.'], ['SIREN', 'Le numéro officiel à neuf chiffres d’une entreprise ou d’une association. Il évite de confondre deux noms proches.'], ['commanditaire', 'Celui qui demande et paie un sondage.']]
};
export async function lexique(o, p) {
  const q = p.get('q') || '', m = norm(q).split(' ').filter(Boolean), ok = ([k, d]) => m.every(w => norm(`${k} ${d}`).includes(w)), n = Object.values(MOTS).flat().filter(ok).length, maj = s => s[0].toUpperCase() + s.slice(1);
  o.poser(`<h1 tabindex="-1">Le sens des mots</h1><p class="intro">Les mots de la justice, du Parlement et de l’argent public, en une phrase.</p>
    <form class="filtres" data-filtres><label>Chercher un mot<input class="texte" name="q" value="${esc(q)}" autocomplete="off"></label></form>${q ? `<p class="note" role="status">${n ? o.plusieurs(n, 'mot trouvé', 'mots trouvés') : 'Aucun mot trouvé. Essaie un mot plus court.'}</p>` : ''}
    ${Object.entries(MOTS).map(([t, L]) => L.filter(ok).length ? `<h2>${t}</h2><dl class="lexique">${L.filter(ok).map(([k, d]) => `<dt>${esc(maj(k))}</dt><dd>${esc(d)}</dd>`).join('')}</dl>` : '').join('')}
    <p class="src">Phrases simplifiées par Nexus. Pour les définitions officielles : <a href="https://www.justice.fr/lexique" rel="noopener">lexique du ministère de la Justice</a>.</p>`);
}
