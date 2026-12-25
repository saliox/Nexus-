"""Faut-il lancer la collecte ? GitHub déclenche les tâches planifiées en retard ou pas du tout : elles sont donc nombreuses, et celle-ci ne fait rien quand tout est à jour."""
import json, os, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ATTENTE = timedelta(hours=6)  # délai avant de retenter une source en panne
ESSAIS = 3  # après trois échecs dans la journée, on attend une correction
DEBUT = timedelta(hours=4)  # la journée de collecte commence à 4 h UTC : les registres sont mis à jour dans la nuit


def lire(s): return datetime.strptime(s, '%Y-%m-%dT%H:%MZ').replace(tzinfo=timezone.utc)


def jour(s): return (lire(s) - DEBUT).date().isoformat()


def decider(etat, maintenant, evenement, echecs=0):
    """(vrai s'il faut collecter, raison)"""
    if evenement != 'schedule': return True, 'demandée ou code modifié'
    if echecs >= ESSAIS: return False, f'{echecs} échecs en vingt heures : une correction est nécessaire'
    if not etat: return True, 'aucun relevé'
    fait, la = lire(etat['construit']), lire(maintenant)
    if jour(etat['construit']) < jour(maintenant): return True, f"dernier relevé le {etat['construit'][:10]}"
    absentes = []
    for s in etat.get('sources', []):
        fin = s.get('fin') and datetime.strptime(s['fin'], '%Y-%m-%dT%H:%M').replace(tzinfo=ZoneInfo('Europe/Paris'))
        if s['etat'] == 'maintenance' and fin:
            if fait < fin <= la: return True, f"{s['nom']} a rouvert"
        elif s['etat'] != 'ok': absentes.append(s['nom'])
    if absentes and la - fait >= ATTENTE: return True, 'nouvel essai : ' + ', '.join(absentes)
    return False, 'tout est à jour' + (f", en attente : {', '.join(absentes)}" if absentes else '')


if __name__ == '__main__':
    f = Path('donnees/etat.json'); E = json.loads(f.read_text(encoding='utf-8')) if f.exists() else None; m = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%MZ')
    oui, raison = decider(E, m, os.environ.get('EVENEMENT') or os.environ.get('GITHUB_EVENT_NAME', 'schedule'), int(os.environ.get('ECHECS') or 0))
    print(f"Il est {m}. Créneau : {os.environ.get('CRENEAU') or 'aucun'}. Dernier relevé : {E['construit'] if E else 'jamais'}. Collecte : {'oui' if oui else 'non'} ({raison})")
    if (s := os.environ.get('GITHUB_OUTPUT')): open(s, 'a').write(f"faire={'oui' if oui else 'non'}\n")
