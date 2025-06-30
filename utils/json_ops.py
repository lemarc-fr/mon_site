import json

def load_config(file_path):
    with open(file_path, 'r') as file:
        return json.load(file)

def load_status(file_path):
    with open(file_path, 'r') as file:
        return json.load(file)

def save_status(file_path, status):
    with open(file_path, 'w') as file:
        json.dump(status, file, indent=4)