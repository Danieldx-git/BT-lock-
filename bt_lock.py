#!/usr/bin/env python3
"""
bt_lock.py — Verrouillage par code pour ton casque Bluetooth.

Principe :
  - Le script surveille les connexions Bluetooth via `bluetoothctl`.
  - Dès que TON casque (identifié par son adresse MAC) se connecte,
    le son est immédiatement coupé (mute) via PulseAudio/PipeWire.
  - Un code est demandé dans le terminal. Si correct -> son réactivé.
    Si incorrect (ou après 3 essais) -> le casque est déconnecté.

Important :
  - Ceci protège l'UTILISATION du casque depuis CE PC, pas le casque
    lui-même (impossible de modifier le firmware d'un casque du commerce).
  - Fonctionne sur Linux avec BlueZ (bluetoothctl) + PulseAudio ou
    PipeWire-Pulse (pactl). Pensé pour Zorin OS.

Configuration : voir config.json (créé automatiquement au 1er lancement).
"""

import subprocess
import threading
import queue
import time
import json
import hashlib
import getpass
import sys
import os
import re

CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")

MAX_ATTEMPTS = 3
CONNECT_RE = re.compile(r"Device ([0-9A-F:]{17}) Connected: (yes|no)", re.IGNORECASE)


# ----------------------------- Configuration ----------------------------- #

def load_or_create_config():
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, "r") as f:
            return json.load(f)

    print("=== Première configuration de bt_lock ===")
    print("Lance `bluetoothctl devices` dans un autre terminal si tu ne")
    print("connais pas l'adresse MAC de ton casque.\n")

    mac = input("Adresse MAC du casque (format XX:XX:XX:XX:XX:XX) : ").strip().upper()
    pwd = getpass.getpass("Choisis un code de verrouillage : ")
    pwd_confirm = getpass.getpass("Confirme le code : ")

    if pwd != pwd_confirm:
        print("Les deux codes ne correspondent pas. Relance le script.")
        sys.exit(1)

    config = {
        "headset_mac": mac,
        "password_hash": hashlib.sha256(pwd.encode()).hexdigest(),
    }

    with open(CONFIG_PATH, "w") as f:
        json.dump(config, f, indent=2)
    os.chmod(CONFIG_PATH, 0o600)  # lisible seulement par toi

    print(f"Config enregistrée dans {CONFIG_PATH}\n")
    return config


def check_password(config):
    for attempt in range(1, MAX_ATTEMPTS + 1):
        pwd = getpass.getpass(f"Code requis pour activer le casque (essai {attempt}/{MAX_ATTEMPTS}) : ")
        if hashlib.sha256(pwd.encode()).hexdigest() == config["password_hash"]:
            return True
        print("Code incorrect.")
    return False


# ----------------------------- Audio (pactl) ----------------------------- #

def find_bluetooth_sink():
    """Retourne le nom du sink PulseAudio/PipeWire correspondant au casque BT."""
    try:
        out = subprocess.check_output(["pactl", "list", "short", "sinks"], text=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None
    for line in out.splitlines():
        if "bluez" in line.lower():
            return line.split("\t")[1]
    return None


def set_sink_mute(sink_name, mute: bool):
    if not sink_name:
        return
    subprocess.run(["pactl", "set-sink-mute", sink_name, "1" if mute else "0"],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# --------------------------- Bluetooth control --------------------------- #

def disconnect_device(mac):
    subprocess.run(["bluetoothctl", "disconnect", mac],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def monitor_bluetoothctl(event_queue):
    """Lance bluetoothctl en mode écoute et pousse les events dans la queue."""
    proc = subprocess.Popen(
        ["bluetoothctl"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    proc.stdin.write("agent on\n")
    proc.stdin.write("default-agent\n")
    proc.stdin.flush()

    for line in proc.stdout:
        match = CONNECT_RE.search(line)
        if match:
            mac, state = match.group(1).upper(), match.group(2)
            event_queue.put((mac, state))


# --------------------------------- Main ----------------------------------- #

def main():
    config = load_or_create_config()
    target_mac = config["headset_mac"]

    print(f"Surveillance active pour le casque {target_mac}. (Ctrl+C pour quitter)\n")

    event_queue = queue.Queue()
    t = threading.Thread(target=monitor_bluetoothctl, args=(event_queue,), daemon=True)
    t.start()

    try:
        while True:
            mac, state = event_queue.get()
            if mac != target_mac or state != "yes":
                continue

            print(f"\n[+] Ton casque ({mac}) vient de se connecter.")
            time.sleep(1.5)  # laisser le sink audio apparaître
            sink = find_bluetooth_sink()
            set_sink_mute(sink, True)
            print("[!] Son coupé en attendant le code.")

            if check_password(config):
                set_sink_mute(sink, False)
                print("[+] Code correct. Son activé.\n")
            else:
                print("[x] Trop d'essais incorrects. Déconnexion du casque.\n")
                disconnect_device(mac)

    except KeyboardInterrupt:
        print("\nArrêt du script.")


if __name__ == "__main__":
    main()
