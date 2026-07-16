# bt_lock — Verrouillage par code pour ton casque Bluetooth

## Ce que ça fait
Dès que ton casque se connecte à ce PC, le son est coupé automatiquement.
Il faut saisir ton code dans le terminal pour réactiver le son.
Après 3 échecs, le casque est déconnecté.

## Limite importante
Le firmware du casque n'est pas modifiable — le "verrou" se fait côté PC,
pas dans le casque. Si quelqu'un connecte le casque à un autre appareil,
cette protection ne s'applique pas.

## Prérequis (Zorin OS / Ubuntu / Debian)

```bash
sudo apt update
sudo apt install bluez pulseaudio-utils python3
```

(Si tu utilises PipeWire, `pactl` fonctionne aussi grâce à pipewire-pulse,
généralement déjà installé sur Zorin OS récent.)

## Installation

```bash
cd bt_lock
python3 bt_lock.py
```

Au premier lancement, il te demande :
1. L'adresse MAC de ton casque (trouve-la avec `bluetoothctl devices`
   pendant qu'il est appairé).
2. Le code que tu veux utiliser.

Ces infos sont stockées dans `config.json` (le code est haché en SHA-256,
jamais stocké en clair). Le fichier est mis en lecture seule pour toi
(`chmod 600`).

## Utilisation au quotidien

Lance simplement :
```bash
python3 bt_lock.py
```
et laisse-le tourner en arrière-plan (ou dans un terminal dédié) pendant
que tu utilises ton PC. Dès que le casque se connecte, il te demandera
le code automatiquement.

### Astuce : lancement automatique
Pour qu'il démarre avec ta session, tu peux l'ajouter aux applications
au démarrage de Zorin OS (Paramètres > Applications au démarrage), en
pointant vers :
```
python3 /chemin/vers/bt_lock/bt_lock.py
```
(ouvre-le dans un terminal, pas en arrière-plan silencieux, sinon tu ne
verras pas la demande de code).

## Réinitialiser le code
Supprime `config.json` et relance le script — il te redemandera de tout
configurer.
