import asyncio
import asyncssh
import threading
import time
import os
import logging
from utils.json_ops import *
from utils.get_ip import *

CONFIG_PATH = os.path.abspath("json/config.json")
STATUS_PATH = os.path.abspath("json/status.json")

logging.basicConfig(filename='log/app.log', level=logging.INFO, format='%(asctime)s %(levelname)s: %(message)s')
logging.info("🟢 Programme démarré.")

async def try_connect(ip, port, username, password):
    try:
        await asyncio.wait_for(
            asyncssh.connect(
                host=ip,
                port=port,
                username=username,
                password=password,
                known_hosts=None,
                client_keys=None,  # ⬅️ Ne pas utiliser de clés
            ),
            timeout=10
        )
        logging.info(f"✅ Connexion réussie à {username}@{ip}:{port}")
        return True
    except Exception as e:
        logging.info(f"❌ Échec connexion SSH à {ip}:{port} — {e}")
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
            logging.info(f"🔎 IP trouvée {ip} pour MAC {mac}")
            if await try_connect(ip, port, username, password):
                return True
        else:
            logging.info(f"⚠️ Aucune IP trouvée pour MAC {mac}")
    return False

# Mise à jour asynchrone de l'état des ordinateurs
async def update_computers_status_async():
    while True:
        logging.info("🔁 Début du cycle de mise à jour des statuts")
        configs = load_config(CONFIG_PATH)
        tasks = [check_if_online_async(config) for config in configs]
        results = await asyncio.gather(*tasks)

        status = load_status(STATUS_PATH)

        for i, computer in enumerate(status):
            computer["last_update"] = time.strftime("%H:%M")
            if computer["truth"]:
                computer["is_online"] = results[i]
                if results[i]:
                    computer["last_online"] = time.asctime(time.localtime())
                logging.info(f"💾 Mise à jour de {computer.get('name', 'inconnu')} : {'en ligne' if results[i] else 'hors ligne'}")

        save_status(STATUS_PATH, status)
        logging.info("✅ Fin du cycle de mise à jour")
        await asyncio.sleep(60)

# Lancer la boucle asynchrone dans un thread séparé
def start_async_loop(loop):
    asyncio.set_event_loop(loop)
    loop.run_until_complete(update_computers_status_async())

threading.Thread(target=start_async_loop, args=(asyncio.new_event_loop(),), daemon=True).start()
logging.info("🚀 Thread de vérification lancé")

try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    logging.info("🛑 Programme arrêté manuellement par l'utilisateur.")
    print("Programme arrêté manuellement.")
