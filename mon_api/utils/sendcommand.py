import asyncssh
import logging
from .json_ops import *
from .get_ip import *
import os
import  asyncio

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(BASE_DIR, "json", "config.json")
logging.basicConfig(filename=os.path.join(BASE_DIR, 'log', 'sendcommand.log'), level=logging.INFO, format='%(asctime)s %(levelname)s: %(message)s')

async def _send_command_async(ip, port, username, password, command):
    try:
        async with asyncssh.connect(
            host=ip,
            port=port,
            username=username,
            password=password,
            known_hosts=None,
            client_keys=None,
            keepalive_interval=5
        ) as conn:
            result = await conn.run(command, check=True)
            logging.info(f"✅ Commande exécutée sur {ip}: {command} → {result.stdout.strip()}")
            return result.stdout.strip()
    except Exception as e:
        logging.error(f"❌ Erreur en exécutant la commande sur {ip}: {e}")
        return f"Erreur : {e}"

def sendcommand(computer_name, command):
    configs = load_config(CONFIG_PATH)
    config = next((c for c in configs if c.get("name") == computer_name), None)
    if not config:
        return f"Erreur : ordinateur '{computer_name}' non trouvé dans la configuration"
    macs = [config.get("ethernet_mac"), config.get("wifi_mac")]
    ip = None
    for mac in macs:
        if mac and mac != "N/A":
            ip = get_ip_from_mac_linux(mac)
            if ip:
                break
    if not ip:
        return f"Erreur : IP introuvable pour '{computer_name}'"
    return asyncio.run(_send_command_async(ip, config["port"], config["username"], config["password"], command))
