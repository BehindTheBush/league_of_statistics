import requests


class DataDragonExtractor:
    def __init__(self, default_language="pt_BR"):
        self.language = default_language
        self.base_url = "https://ddragon.leagueoflegends.com/"

    def get_champions(self, version):
        url = self.base_url + f"cdn/{version}/data/{self.language}/champion.json"
        response = requests.get(url)
        response.raise_for_status()
        return response.json()

    def get_items(self, version):
        url = self.base_url + f"cdn/{version}/data/{self.language}/item.json"
        response = requests.get(url)
        response.raise_for_status()
        return response.json()

    def get_runes(self, version):
        url = self.base_url + f"cdn/{version}/data/{self.language}/runesReforged.json"
        response = requests.get(url)
        response.raise_for_status()
        return response.json()

    def get_versions(self):
        url = self.base_url + "versions.json"
        response = requests.get(url)
        response.raise_for_status()
        return response.json()

    def get_latest_version(self):
        versions = self.get_versions()
        return versions[0] if versions else None
