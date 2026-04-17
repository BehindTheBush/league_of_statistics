"""Extrator de dados estáticos do Data Dragon (CDN da Riot Games)."""

import requests


class DataDragonExtractor:
    """Cliente para extrair dados estáticos do Data Dragon.

    O Data Dragon é uma CDN da Riot Games que disponibiliza dados estáticos
    de campeões, itens, runas e outras informações do jogo. Não requer
    autenticação e não possui rate limit.

    Attributes:
        language: Código do idioma para os dados (ex: "pt_BR", "en_US").
        base_url: URL base da CDN do Data Dragon.

    Example:
        >>> extractor = DataDragonExtractor(default_language="pt_BR")
        >>> version = extractor.get_latest_version()
        >>> champions = extractor.get_champions(version)
    """

    def __init__(self, default_language: str = "pt_BR"):
        """Inicializa o extrator com idioma padrão.

        Args:
            default_language: Código do idioma para os dados. Default: "pt_BR".
        """
        self.language = default_language
        self.base_url = "https://ddragon.leagueoflegends.com/"
        self.headers = {"User-Agent": "LeagueOfStatistics/1.0 (Data Engineering Project)"}

    def get_champions(self, version: str) -> dict:
        """Extrai dados de todos os campeões para uma versão específica.

        Args:
            version: Versão do patch (ex: "15.7.1").

        Returns:
            Dicionário com dados de todos os campeões, incluindo stats base,
            tags, título e informações básicas.

        Raises:
            requests.HTTPError: Se a requisição falhar.
        """
        url = self.base_url + f"cdn/{version}/data/{self.language}/champion.json"
        response = requests.get(url, headers=self.headers)
        response.raise_for_status()
        return response.json()

    def get_items(self, version: str) -> dict:
        """Extrai dados de todos os itens para uma versão específica.

        Args:
            version: Versão do patch (ex: "15.7.1").

        Returns:
            Dicionário com dados de todos os itens, incluindo stats,
            preço, receita e descrição.

        Raises:
            requests.HTTPError: Se a requisição falhar.
        """
        url = self.base_url + f"cdn/{version}/data/{self.language}/item.json"
        response = requests.get(url, headers=self.headers)
        response.raise_for_status()
        return response.json()

    def get_runes(self, version: str) -> list:
        """Extrai dados de todas as runas para uma versão específica.

        Args:
            version: Versão do patch (ex: "15.7.1").

        Returns:
            Lista com árvores de runas (Precision, Domination, etc.),
            cada uma contendo suas runas e keystones.

        Raises:
            requests.HTTPError: Se a requisição falhar.
        """
        url = self.base_url + f"cdn/{version}/data/{self.language}/runesReforged.json"
        response = requests.get(url, headers=self.headers)
        response.raise_for_status()
        return response.json()

    def get_versions(self) -> list[str]:
        """Extrai lista de todas as versões disponíveis.

        Returns:
            Lista de versões ordenada da mais recente para a mais antiga.
            Ex: ["15.7.1", "15.6.1", "15.5.1", ...]

        Raises:
            requests.HTTPError: Se a requisição falhar.
        """
        url = self.base_url + "api/versions.json"
        response = requests.get(url, headers=self.headers)
        response.raise_for_status()
        return response.json()

    def get_latest_version(self) -> str | None:
        """Retorna a versão mais recente disponível.

        Returns:
            String com a versão mais recente (ex: "15.7.1"),
            ou None se não houver versões disponíveis.
        """
        versions = self.get_versions()
        return versions[0] if versions else None

    def get_champion_detail(self, version: str, champion_id: str) -> dict:
        """Extrai dados detalhados de um campeão específico.

        Args:
            version: Versão do patch (ex: "15.7.1").
            champion_id: ID do campeão (ex: "Aatrox", "Ahri").

        Returns:
            Dicionário com dados detalhados do campeão, incluindo
            habilidades, lore e skins.

        Raises:
            requests.HTTPError: Se a requisição falhar.
            KeyError: Se o champion_id não for encontrado.
        """
        url = self.base_url + f"cdn/{version}/data/{self.language}/champion/{champion_id}.json"
        response = requests.get(url, headers=self.headers)
        response.raise_for_status()
        return response.json()

    def get_all_champion_details(self, version: str) -> dict:
        """Extrai dados detalhados de todos os campeões para uma versão específica.

        Args:
            version: Versão do patch (ex: "15.7.1").

        Returns:
            Dicionário onde as chaves são os IDs dos campeões e os valores
            são os dados detalhados de cada campeão, incluindo habilidades,
            lore e skins.

        Raises:
            requests.HTTPError: Se a requisição falhar.
        """
        champions = self.get_champions(version)
        champion_details = {}
        for champion_id in champions["data"]:
            champion_details[champion_id] = self.get_champion_detail(version, champion_id)
        return champion_details
