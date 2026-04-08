# Documentação da API da Riot Games

## Visão Geral

A Riot Games oferece uma API REST para acessar dados de League of Legends. Este documento cobre os endpoints relevantes para nosso projeto de análise de winrate e builds.

## Autenticação

Toda requisição requer o header `X-Riot-Token`:

```python
headers = {
    "X-Riot-Token": "RGAPI-sua-api-key-aqui"
}
```

## Rate Limits

### ⚠️ CRÍTICO - Entenda antes de implementar

| Tipo de Key | Requests/segundo | Requests/2 minutos |
|-------------|------------------|---------------------|
| Development | 20 | 100 |
| Personal | Varia | Varia |

**O que acontece ao exceder:**
- Resposta HTTP 429 (Too Many Requests)
- Header `Retry-After` indica quando tentar novamente

**Estratégias de mitigação (você vai implementar):**
1. **Rate Limiter local**: Controlar requests no código
2. **Exponential Backoff**: Esperar tempo crescente em erros
3. **Queue de requests**: Fila com processamento controlado

## Regiões e Rotas

### Platform Routes (dados específicos de servidor)
| Região | Endpoint Base |
|--------|---------------|
| Brasil | `https://br1.api.riotgames.com` |
| NA | `https://na1.api.riotgames.com` |
| EUW | `https://euw1.api.riotgames.com` |
| Korea | `https://kr.api.riotgames.com` |

### Regional Routes (dados agregados)
| Região | Endpoint Base |
|--------|---------------|
| Americas | `https://americas.api.riotgames.com` |
| Europe | `https://europe.api.riotgames.com` |
| Asia | `https://asia.api.riotgames.com` |

## Endpoints Relevantes para o Projeto

---

### 1. Data Dragon (Estático - Sem API Key)

**O que é:** CDN com dados estáticos de campeões, itens, runas, etc.
**Vantagem:** Não consome rate limit!

```
Base URL: https://ddragon.leagueoflegends.com
```

#### Versões disponíveis
```
GET https://ddragon.leagueoflegends.com/api/versions.json

Resposta: ["14.6.1", "14.5.1", "14.4.1", ...]
```

#### Lista de Campeões
```
GET https://ddragon.leagueoflegends.com/cdn/{version}/data/pt_BR/champion.json

Resposta:
{
  "data": {
    "Aatrox": {
      "id": "Aatrox",
      "key": "266",
      "name": "Aatrox",
      "title": "a Espada Darkin",
      "stats": { ... }
    },
    ...
  }
}
```

#### Dados detalhados de um Campeão
```
GET https://ddragon.leagueoflegends.com/cdn/{version}/data/pt_BR/champion/{championName}.json
```

#### Lista de Itens
```
GET https://ddragon.leagueoflegends.com/cdn/{version}/data/pt_BR/item.json
```

---

### 2. SUMMONER-V4 - Buscar jogadores

**Endpoint:** `GET /lol/summoner/v4/summoners/by-name/{summonerName}`

```python
# Exemplo
url = "https://br1.api.riotgames.com/lol/summoner/v4/summoners/by-name/FakerBR"

# Resposta
{
  "id": "encrypted-summoner-id",
  "accountId": "encrypted-account-id", 
  "puuid": "encrypted-puuid",  # ← Usar este para buscar partidas
  "name": "FakerBR",
  "profileIconId": 4567,
  "summonerLevel": 350
}
```

**Importante:** O `puuid` é o identificador universal usado para buscar partidas.

---

### 3. LEAGUE-V4 - Ranking/Elo dos jogadores

**Endpoint:** `GET /lol/league/v4/entries/by-summoner/{encryptedSummonerId}`

```python
# Resposta
[
  {
    "queueType": "RANKED_SOLO_5x5",
    "tier": "DIAMOND",
    "rank": "II",
    "leaguePoints": 75,
    "wins": 150,
    "losses": 120
  }
]
```

**Tiers (Elos):**
- IRON, BRONZE, SILVER, GOLD, PLATINUM, EMERALD, DIAMOND, MASTER, GRANDMASTER, CHALLENGER

---

### 4. MATCH-V5 - Partidas (★ Principal para análise)

#### Listar IDs de partidas de um jogador

**Endpoint:** `GET /lol/match/v5/matches/by-puuid/{puuid}/ids`

**Query params:**
| Param | Descrição | Exemplo |
|-------|-----------|---------|
| `start` | Índice inicial | 0 |
| `count` | Quantidade (max 100) | 20 |
| `queue` | Tipo de fila | 420 (ranked solo) |
| `type` | Tipo de partida | ranked |
| `startTime` | Epoch timestamp | 1640000000 |
| `endTime` | Epoch timestamp | 1650000000 |

```python
# Exemplo: últimas 20 partidas ranked
url = "https://americas.api.riotgames.com/lol/match/v5/matches/by-puuid/{puuid}/ids"
params = {
    "queue": 420,      # Ranked Solo/Duo
    "type": "ranked",
    "count": 20
}

# Resposta
["BR1_2876543210", "BR1_2876543211", ...]
```

#### Detalhes de uma partida

**Endpoint:** `GET /lol/match/v5/matches/{matchId}`

```python
# Resposta (simplificada)
{
  "metadata": {
    "matchId": "BR1_2876543210",
    "participants": ["puuid1", "puuid2", ...]
  },
  "info": {
    "gameCreation": 1679500000000,
    "gameDuration": 1845,
    "gameMode": "CLASSIC",
    "gameVersion": "14.6.123.456",
    "queueId": 420,
    "participants": [
      {
        "puuid": "...",
        "summonerName": "Player1",
        "championId": 266,
        "championName": "Aatrox",
        "teamPosition": "TOP",
        "win": true,
        "kills": 8,
        "deaths": 3,
        "assists": 12,
        "item0": 3078,  # Trinity Force
        "item1": 3053,  # Sterak's
        "item2": 3156,  # Maw
        "item3": 3111,  # Mercury's
        "item4": 3065,  # Spirit Visage
        "item5": 6333,  # Death's Dance
        "item6": 3364,  # Ward
        "perks": {
          "styles": [
            {
              "style": 8100,  # Domination
              "selections": [...]
            }
          ]
        }
      },
      // ... outros 9 participantes
    ]
  }
}
```

---

### 5. Queue IDs Importantes

| Queue ID | Descrição |
|----------|-----------|
| 420 | Ranked Solo/Duo 5v5 |
| 440 | Ranked Flex 5v5 |
| 400 | Normal Draft 5v5 |
| 430 | Normal Blind 5v5 |
| 450 | ARAM |

---

## Fluxo de Extração Recomendado

```
1. Data Dragon (sem rate limit)
   └── Extrair campeões, itens, runas (batch diário/patch)

2. Obter lista de jogadores por Elo
   ├── LEAGUE-V4: /lol/league/v4/entries/{queue}/{tier}/{division}
   └── Retorna lista de summoners por rank

3. Para cada jogador
   ├── SUMMONER-V4: Obter puuid
   └── MATCH-V5: Listar match IDs (queue=420 para ranked)

4. Para cada partida
   └── MATCH-V5: Obter detalhes completos
```

## Armadilhas Comuns

### 1. Consumir rate limit rapidamente
**Problema:** Fazer loop sem controle
```python
# ❌ ERRADO
for summoner in summoners:
    data = requests.get(f"/summoner/{summoner}")
```

**Solução:** Implementar rate limiter
```python
# ✅ CERTO - você vai implementar algo assim
from ratelimit import limits, sleep_and_retry

@sleep_and_retry
@limits(calls=20, period=1)  # 20 calls/segundo
def get_summoner(name):
    return requests.get(f"/summoner/{name}")
```

### 2. Não tratar 429 (Rate Limit)
```python
# ✅ Implementar retry com backoff
if response.status_code == 429:
    retry_after = int(response.headers.get("Retry-After", 1))
    time.sleep(retry_after)
```

### 3. Usar região errada para Match-V5
```python
# ❌ ERRADO - Platform route
"https://br1.api.riotgames.com/lol/match/v5/matches/{matchId}"

# ✅ CERTO - Regional route
"https://americas.api.riotgames.com/lol/match/v5/matches/{matchId}"
```

---

## Próximos Passos

1. **Testar manualmente:** Use Postman ou `curl` para explorar cada endpoint
2. **Implementar `src/extractors/base.py`:** Classe com rate limiting e retry
3. **Começar pelo Data Dragon:** Não consome rate limit, bom para testar fluxo

---

## Referências

- [Documentação Oficial da API](https://developer.riotgames.com/docs/lol)
- [Data Dragon](https://developer.riotgames.com/docs/lol#data-dragon)
- [Rate Limiting](https://developer.riotgames.com/docs/portal#web-apis_rate-limiting)
