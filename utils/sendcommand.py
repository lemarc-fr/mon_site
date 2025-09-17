import asyncssh
import logging

logging.basicConfig(filename='log/sendcommand.log', level=logging.INFO, format='%(asctime)s %(levelname)s: %(message)s')

async def send_command(ip, port, username, password, command):
    try:
        async with asyncssh.connect(
            host=ip,
            port=port,
            username=username,
            password=password,
            known_hosts=None,
            client_keys=None
        ) as conn:
            result = await conn.run(command, check=True)
            logging.info(f"✅ Commande exécutée sur {ip}: {command} → {result.stdout.strip()}")
            return {"success": True, "output": result.stdout.strip()}
    except Exception as e:
        logging.error(f"❌ Erreur lors de l'exécution de la commande sur {ip}: {e}")
        return {"success": False, "error": str(e)}
