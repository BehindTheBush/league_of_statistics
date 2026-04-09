# Dremio - Query Engine para Data Lakehouse

## O que é Dremio?

Dremio é um **SQL Query Engine** que consulta dados diretamente em Data Lakes (S3, MinIO) sem precisar movê-los. Funciona como uma camada de **virtualização de dados**.

## Por que usar Dremio neste projeto?

| Cenário | Sem Dremio | Com Dremio |
|---------|------------|------------|
| Explorar dados Bronze | Código Spark/Python | SQL direto na UI |
| Criar relatório ad-hoc | ETL → DB → BI Tool | SQL direto no S3 |
| Join entre camadas | Job Spark | Query SQL única |
| Cache de queries | Implementar manualmente | Reflexões automáticas |

**Benefícios específicos:**
- Suporte **nativo a Delta Lake**
- Conecta direto ao **MinIO** (S3-compatible)
- Interface SQL amigável para exploração
- Não duplica dados (virtualização)

## Acessando o Dremio

Após subir o docker-compose:

| Serviço | URL | Porta |
|---------|-----|-------|
| Web UI | http://localhost:9047 | 9047 |
| JDBC/ODBC | localhost:31010 | 31010 |
| Arrow Flight | localhost:32010 | 32010 |

## Setup Inicial

### 1. Primeiro Acesso

1. Acesse http://localhost:9047
2. Crie o usuário admin:
   - Username: `admin`
   - Password: `dremio123` (ou sua escolha)
   - First Name: `Admin`
   - Last Name: `User`

### 2. Conectar ao MinIO

**Passo a passo na UI:**

1. Clique em **"Add Source"** (canto inferior esquerdo)
2. Selecione **"Amazon S3"** (funciona com MinIO)
3. Configure:

```
General:
  Name: minio_lakehouse

Authentication:
  Authentication Type: AWS Access Key
  AWS Access Key: admin                    # Seu MINIO_ROOT_USER
  AWS Secret Key: supersecretpassword123   # Seu MINIO_ROOT_PASSWORD

Connection Properties (Avançado):
  fs.s3a.endpoint: minio:9000
  fs.s3a.path.style.access: true
  dremio.s3.compat: true
```

4. Clique **"Save"**

### 3. Habilitar Suporte a Delta Lake

Na configuração do source, adicione:

```
Advanced Options:
  Enable Delta Lake: true
```

## Explorando os Dados

### Navegação

Após conectar, você verá a estrutura particionada por patch:
```
Sources
└── minio_lakehouse
    ├── bronze/
    │   ├── _meta/
    │   │   └── versions.json
    │   └── patch=15.7.1/
    │       ├── static/
    │       │   └── ddragon/
    │       │       ├── champions.json
    │       │       ├── items.json
    │       │       └── runes.json
    │       └── matches/
    │           └── region=br1/
    │               └── tier=CHALLENGER/
    ├── silver/
    │   └── patch=15.7.1/
    │       ├── static/
    │       └── matches/ (Delta Lake)
    └── gold/
        ├── winrate_by_champion/
        └── builds_analysis/
```

### Queries de Exemplo

#### Explorar dados Bronze (JSON/Parquet)
```sql
-- Ver estrutura dos dados brutos (particionado por patch)
SELECT *
FROM minio_lakehouse.bronze."patch=15.7.1".matches
LIMIT 10;

-- Contar partidas por região e patch
SELECT
    patch,
    region,
    COUNT(*) as total_matches
FROM minio_lakehouse.bronze.matches
GROUP BY patch, region;
```

#### Consultar Delta Lake (Silver)
```sql
-- Dremio entende Delta Lake nativamente
SELECT
    championName,
    COUNT(*) as games,
    AVG(CASE WHEN win THEN 1 ELSE 0 END) * 100 as winrate
FROM minio_lakehouse.silver.matches
WHERE tier = 'DIAMOND'
GROUP BY championName
ORDER BY winrate DESC
LIMIT 20;
```

#### Análise Gold (Agregações prontas)
```sql
-- Winrate por campeão, elo e região
SELECT
    championName,
    tier,
    region,
    winrate,
    total_games
FROM minio_lakehouse.gold.winrate_by_champion
WHERE region = 'br1'
  AND tier IN ('DIAMOND', 'MASTER', 'GRANDMASTER')
ORDER BY winrate DESC;
```

#### Join entre camadas
```sql
-- Enriquecer partidas com dados de campeões
SELECT
    m.matchId,
    m.championName,
    c.title as champion_title,
    m.kills, m.deaths, m.assists,
    m.win
FROM minio_lakehouse.silver.matches m
JOIN minio_lakehouse.bronze.champions c
    ON m.championId = c.key
WHERE m.region = 'br1'
LIMIT 100;
```

## Virtual Datasets

Dremio permite criar **datasets virtuais** (views SQL salvas) sem duplicar dados.

### Criar um Virtual Dataset

1. Execute uma query
2. Clique em **"Save View As"**
3. Escolha o espaço (Space) e nome

**Exemplo:** Criar view de "Top Champions por Elo"

```sql
-- Salvar como: Spaces > Analytics > top_champions_by_tier
SELECT
    tier,
    championName,
    winrate,
    pickrate,
    total_games,
    RANK() OVER (PARTITION BY tier ORDER BY winrate DESC) as rank_in_tier
FROM minio_lakehouse.gold.winrate_by_champion
WHERE total_games >= 100  -- Filtrar amostra mínima
```

Agora você pode consultar:
```sql
SELECT * FROM Analytics.top_champions_by_tier
WHERE rank_in_tier <= 10;
```

## Reflexões (Caching Inteligente)

Reflexões são caches materializados que Dremio cria automaticamente para acelerar queries.

### Tipos de Reflexões

| Tipo | Descrição | Quando usar |
|------|-----------|-------------|
| Raw | Cópia dos dados | Acelerar scans completos |
| Aggregation | Pré-agregações | Acelerar GROUP BY, SUM, AVG |

### Criar Reflexão de Agregação

```sql
-- Na UI, vá em Dataset > Reflections

-- Ou via API/SQL:
ALTER DATASET minio_lakehouse.silver.matches
CREATE AGGREGATE REFLECTION agg_champion_stats
USING
  DIMENSIONS (championId, tier, region)
  MEASURES (
    COUNT(*) as games,
    SUM(CASE WHEN win THEN 1 ELSE 0 END) as wins,
    SUM(kills) as total_kills,
    SUM(deaths) as total_deaths,
    SUM(assists) as total_assists
  );
```

Depois disso, queries agregadas usam a reflexão automaticamente:
```sql
-- Esta query agora é muito mais rápida
SELECT championId, tier, COUNT(*)
FROM minio_lakehouse.silver.matches
GROUP BY championId, tier;
```

## Conectando BI Tools

### Tableau / Power BI
- Use ODBC driver do Dremio
- Connection: `localhost:31010`
- Database: nome do space/source

### Python (pandas/sqlalchemy)
```python
# pip install sqlalchemy dremio-connector
from sqlalchemy import create_engine
import pandas as pd

engine = create_engine(
    "dremio+flight://admin:dremio123@localhost:32010/dremio"
)

df = pd.read_sql("""
    SELECT championName, tier, winrate
    FROM minio_lakehouse.gold.winrate_by_champion
    WHERE region = 'br1'
""", engine)
```

### DBeaver / DataGrip
- Driver: PostgreSQL (compatível)
- Host: localhost
- Port: 31010
- Username: admin
- Password: dremio123

## Arquitetura com Dremio

```
┌──────────────────────────────────────────────────────────────┐
│                     USUÁRIOS / BI TOOLS                      │
│            (Tableau, Power BI, Python, SQL)                  │
└──────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌──────────────────────────────────────────────────────────────┐
│                         DREMIO                               │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │ SQL Engine  │  │ Reflexões   │  │ Virtual Datasets    │  │
│  │             │  │ (Cache)     │  │ (Views)             │  │
│  └─────────────┘  └─────────────┘  └─────────────────────┘  │
└──────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌──────────────────────────────────────────────────────────────┐
│                      MinIO (S3)                              │
│  ┌──────────┐      ┌──────────┐      ┌──────────────────┐   │
│  │  Bronze  │  →   │  Silver  │  →   │       Gold       │   │
│  │ (Parquet)│      │ (Delta)  │      │     (Delta)      │   │
│  └──────────┘      └──────────┘      └──────────────────┘   │
└──────────────────────────────────────────────────────────────┘
```

## Dremio vs Alternativas

| Aspecto | Dremio | Trino/Presto | Spark SQL |
|---------|--------|--------------|-----------|
| Virtualização | ✅ | ✅ | ❌ |
| Cache automático | ✅ (Reflexões) | ❌ | ❌ |
| UI SQL nativa | ✅ | ❌ | ❌ |
| Delta Lake | ✅ | ✅ | ✅ |
| Recursos | Médio-Alto | Médio | Alto |
| Complexidade | Baixa | Média | Alta |

## Troubleshooting

### Erro: "Unable to connect to MinIO"
```
# Verificar se está usando o host correto
# Dentro do Docker, use 'minio', não 'localhost'
fs.s3a.endpoint: minio:9000
```

### Erro: "Access Denied"
```
# Verificar credenciais no source config
AWS Access Key: seu_MINIO_ROOT_USER
AWS Secret Key: seu_MINIO_ROOT_PASSWORD
```

### Erro: "Delta Lake not recognized"
```
# Habilitar suporte a Delta Lake nas opções avançadas
Enable Delta Lake: true
```

### Performance lenta
```
# 1. Criar Reflexões para queries frequentes
# 2. Aumentar memória do container (4GB mínimo recomendado)
# 3. Verificar se arquivos Parquet estão bem particionados
```

## Checklist de Implementação

1. [ ] Subir Dremio: `docker compose up dremio -d`
2. [ ] Criar usuário admin na UI
3. [ ] Configurar source do MinIO
4. [ ] Testar query em dados Bronze
5. [ ] Habilitar Delta Lake
6. [ ] Criar Virtual Datasets úteis
7. [ ] Configurar Reflexões para queries frequentes

## Referências

- [Dremio Documentation](https://docs.dremio.com/)
- [Delta Lake + Dremio](https://docs.dremio.com/current/sonar/data-sources/delta-lake/)
- [S3/MinIO Configuration](https://docs.dremio.com/current/sonar/data-sources/amazon-s3/)
