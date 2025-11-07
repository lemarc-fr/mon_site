import subprocess

def get_ip_from_mac_linux(mac_address="aa:bb:cc:dd:ee:ff", interface="eth0"):
    mac_address = mac_address.lower()
    try:
        # Appel à arp-scan avec options pour sortie épurée
        result = subprocess.run(
            ["sudo", "/usr/local/bin/arp-scan", "--localnet", "--interface", interface, "--plain", "--quiet"],
            capture_output=True,
            text=True,
            check=True
        )
        # Analyse ligne par ligne : chaque ligne = IP + MAC
        for line in result.stdout.splitlines():
            parts = line.strip().split()
            if len(parts) == 2:
                ip, mac = parts
                if mac.lower() == mac_address:
                    return ip
    except subprocess.CalledProcessError as e:
        print("Erreur lors de l'exécution de arp-scan :", e)
    return None
