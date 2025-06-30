def get_ip_from_mac_linux(mac_address="aa:bb:cc:dd:ee:ff"):
    mac_address = mac_address.lower()
    try:
        with open('/proc/net/arp') as f:
            next(f)  # sauter l'en-tête
            for line in f:
                parts = line.split()
                if len(parts) >= 4:
                    ip = parts[0]
                    mac = parts[3].lower()
                    if mac == mac_address:
                        return ip
    except:
        return None
    return None