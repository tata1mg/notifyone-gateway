import json


def load_config(path: str = "./config.json") -> dict:
    with open(path) as config_file:
        return json.load(config_file)


CONFIG = load_config()
