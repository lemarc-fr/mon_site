import json
import os

def raz_json_status(file_path = os.path.abspath("../json/status.json")):
    with open(file_path, 'r') as file:
        data = json.load(file)
    for computer in data:
        computer['last_update'] = "N/A"
        computer["last_online"] = "N/A"
        computer["is_online"] = False
        computer["truth"] = True
    with open(file_path, 'w') as file:
        json.dump(data, file, indent=4)
    return True

if __name__ == "__main__":
    print(raz_json_status())
