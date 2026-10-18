"""
Surveillance des ordinateurs : vérifie toutes les 10 minutes s'ils sont joignables en SSH
et met à jour json/status.json.

En production, start_monitor() est appelé par wgsi.py dans chaque worker Gunicorn ;
un verrou fichier garantit qu'un seul worker exécute la boucle.
En local : python -m mon_api.api_app
"""

import asyncio
import asyncssh
import threading
import time
import os
import logging
from .utils.json_ops import *
from .utils.get_ip import *
from .utils.time import *

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "json", "config.json")
STATUS_PATH = os.path.join(BASE_DIR, "json", "status.json")
LOG_DIR = os.path.join(BASE_DIR, "log")
LOCK_PATH = os.path.join(LOG_DIR, "monitor.lock")

os.makedirs(LOG_DIR, exist_ok=True)

# Logger dédié : le processus est partagé avec mon_site, on ne touche pas au logger racine
logger = logging.getLogger("mon_api.monitor")
logger.setLevel(logging.INFO)
logger.propagate = False
_handler = logging.FileHandler(os.path.join(LOG_DIR, "app.log"), encoding="utf-8")
_handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s: %(message)s"))
logger.addHandler(_handler)

async def try_connect(ip, port, username, password):
    try:
        async with asyncssh.connect(
            host=ip,
            port=port,
            username=username,
            password=password,
            known_hosts=None,
            client_keys=None,
            keepalive_interval=5,  # optionnel
        ) as _:
            logger.info(f"✅ Connexion réussie à {username}@{ip}:{port}")
            return True
    except Exception as e:
        logger.info(f"❌ Échec connexion SSH à {ip}:{port} — {e}")
        return False


async def check_if_online_async(config):
    macs = [config.get("ethernet_mac"), config.get("wifi_mac")]
    port = config["port"]
    username = config["username"]
    password = config["password"]

    for mac in macs:
        if not mac or mac == "N/A":
            continue
        ip = get_ip_from_mac_linux(mac)
        if ip:
            logger.info(f"🔎 IP trouvée {ip} pour MAC {mac}")
            if await try_connect(ip, port, username, password):
                return True
        else:
            logger.info(f"⚠️ Aucune IP trouvée pour MAC {mac}")
    return False

# Mise à jour asynchrone de l'état des ordinateurs
async def update_computers_status_async():
    while True:
        logger.info("🔁 Début du cycle de mise à jour des statuts")
        configs = load_config(CONFIG_PATH)
        tasks = [check_if_online_async(config) for config in configs]
        results = await asyncio.gather(*tasks)

        status = load_status(STATUS_PATH)

        for i, computer in enumerate(status):
            computer["last_update"] = get_time()
            if computer["truth"]:
                computer["is_online"] = results[i]
                if results[i]:
                    computer["last_online"] = get_time()
                logger.info(f"💾 Mise à jour de {computer.get('name', 'inconnu')} : {'en ligne' if results[i] else 'hors ligne'}")

        save_status(status, STATUS_PATH)
        logger.info("✅ Fin du cycle de mise à jour")
        await asyncio.sleep(600)

def _run_monitor():
    """Exécute la boucle tant que ce processus détient le verrou ; sinon réessaie chaque minute."""
    import fcntl

    with open(LOCK_PATH, "w") as lock:
        while True:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                time.sleep(60)  # un autre worker surveille déjà
                continue
            logger.info(f"🟢 Surveillance démarrée (pid {os.getpid()}).")
            loop = asyncio.new_event_loop()
            try:
                asyncio.set_event_loop(loop)
                loop.run_until_complete(update_computers_status_async())
            except Exception:
                logger.exception("❌ Boucle de surveillance interrompue")
            finally:
                loop.close()
                fcntl.flock(lock, fcntl.LOCK_UN)
            time.sleep(60)


# Lancer la boucle asynchrone dans un thread séparé
def start_monitor():
    if os.name != "posix":
        logger.info("Surveillance désactivée : verrou fcntl et arp-scan indisponibles hors Linux.")
        return
    threading.Thread(target=_run_monitor, daemon=True).start()
    logger.info("🚀 Thread de vérification lancé")


if __name__ == "__main__":
    start_monitor()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("🛑 Programme arrêté manuellement par l'utilisateur.")
        print("Programme arrêté manuellement.")
