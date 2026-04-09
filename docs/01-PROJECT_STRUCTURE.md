# Estrutura do Projeto - League of Statistics

## Visão Geral

Este documento descreve a estrutura de pastas recomendada para um projeto de Data Engineering com arquitetura Medallion (Bronze/Silver/Gold).

## Estrutura de Diretórios

```
league_of_statistics/
│
├── docs/                          # Documentação do projeto
│   ├── 01-PROJECT_STRUCTURE.md    # Este arquivo
│   ├── 02-SETUP_GUIDE.md          # Guia de setup do ambiente
│   ├── 03-RIOT_API.md             # Documentação da API da Riot
│   ├── 04-DATA_QUALITY.md         # Validação com Great Expectations
│   ├── 05-DREMIO.md               # Query Engine e exploração
│   └── architecture/              # Diagramas e decisões arquiteturais
│
├── docker/                        # Configurações Docker
│   ├── docker-compose.yml         # Orquestração dos containers
│   ├── infra/
│   │   └── airflow/
│   │       └── Dockerfile         # Imagem customizada do Airflow
│   ├── init-scripts/              # Scripts de inicialização do PostgreSQL
│   └── .env.example               # Template de variáveis de ambiente
│
├── src/                           # Código fonte principal
│   ├── __init__.py
│   │
│   ├── extractors/                # Módulos de extração (API clients)
│   │   ├── __init__.py
│   │   ├── base.py                # Classe base com rate limiting
│   │   ├── match_extractor.py     # Extrator de partidas
│   │   ├── champion_extractor.py  # Extrator de campeões
│   │   └── item_extractor.py      # Extrator de itens
│   │
│   ├── transformers/              # Transformações Spark
│   │   ├── __init__.py
│   │   ├── bronze_to_silver/      # Jobs Bronze → Silver
│   │   │   ├── matches.py
│   │   │   ├── champions.py
│   │   │   └── items.py
│   │   └── silver_to_gold/        # Jobs Silver → Gold
│   │       ├── winrate_by_champion.py
│   │       ├── builds_analysis.py
│   │       └── regional_stats.py
│   │
│   ├── loaders/                   # Módulos de carga no storage
│   │   ├── __init__.py
│   │   ├── minio_loader.py        # Upload para MinIO
│   │   └── delta_writer.py        # Escrita em Delta Lake
│   │
│   ├── utils/                     # Utilitários compartilhados
│   │   ├── __init__.py
│   │   ├── config.py              # Gerenciamento de configurações
│   │   ├── logging.py             # Setup de logs
│   │   └── spark_session.py       # Factory de SparkSession
│   │
│   └── schemas/                   # Definições de schema
│       ├── __init__.py
│       ├── bronze.py              # Schemas da camada Bronze
│       ├── silver.py              # Schemas da camada Silver
│       └── gold.py                # Schemas da camada Gold
│
├── dags/                          # DAGs do Airflow
│   ├── __init__.py
│   ├── ingest_static_data.py      # DAG: campeões, itens (batch diário)
│   ├── ingest_matches.py          # DAG: partidas históricas
│   └── transform_pipeline.py      # DAG: Bronze → Silver → Gold
│
├── tests/                         # Testes automatizados
│   ├── __init__.py
│   ├── unit/                      # Testes unitários
│   │   ├── test_extractors.py
│   │   └── test_transformers.py
│   ├── integration/               # Testes de integração
│   │   └── test_pipeline.py
│   └── fixtures/                  # Dados de teste (mock)
│       └── sample_match.json
│
├── notebooks/                     # Jupyter notebooks para exploração
│   └── exploration.ipynb
│
├── scripts/                       # Scripts auxiliares
│   ├── setup_minio_buckets.py     # Cria buckets iniciais
│   └── seed_test_data.py          # Popula dados de teste
│
├── config/                        # Arquivos de configuração
│   ├── settings.yaml              # Configurações do projeto
│   └── regions.yaml               # Mapeamento de regiões Riot
│
├── great_expectations/            # Validação de dados
│   ├── great_expectations.yml     # Configuração principal
│   ├── expectations/              # Suites de validação
│   │   ├── bronze_matches_suite.json
│   │   ├── silver_matches_suite.json
│   │   └── gold_winrate_suite.json
│   ├── checkpoints/               # Configurações de execução
│   └── uncommitted/               # Relatórios (não versionar)
│
├── .venv/                         # Ambiente virtual Python (não versionar)
├── .gitignore
├── .pre-commit-config.yaml        # Hooks de qualidade (ruff, formatação)
├── pyproject.toml                 # Dependências e configuração do projeto
├── Makefile                       # Comandos úteis (make up, make test)
└── README.md                      # Documentação principal
```

## Explicação das Camadas

### `/src/extractors/` - Extração
Responsável por consumir a API da Riot Games. Cada extrator:
- Herda de uma classe base que implementa rate limiting
- Retorna dados no formato bruto (JSON)
- Lida com erros e retries

### `/src/transformers/` - Transformação
Jobs Spark organizados por transição de camada:
- `bronze_to_silver/`: Limpeza, tipagem, deduplicação
- `silver_to_gold/`: Agregações, métricas de negócio

### `/src/loaders/` - Carga
Módulos que escrevem dados no MinIO:
- Suporte a Delta Lake (ACID transactions)
- Particionamento por data/região

### `/dags/` - Orquestração
DAGs do Airflow que conectam extração, transformação e carga.

## Buckets no MinIO (S3)

A estrutura utiliza **patch como partição primária**, garantindo que partidas sejam sempre correlacionadas com os dados estáticos corretos (campeões, itens, runas daquela versão do jogo).

```
league-of-statistics/
│
├── bronze/
│   ├── _meta/
│   │   └── versions.json              # Lista de todas as versões disponíveis
│   │
│   └── patch=15.7.1/                  # Partição por patch (Hive-style)
│       ├── static/
│       │   └── ddragon/
│       │       ├── champions.json     # Dados de campeões deste patch
│       │       ├── items.json         # Dados de itens deste patch
│       │       └── runes.json         # Dados de runas deste patch
│       │
│       └── matches/
│           └── region=br1/            # Partição por região
│               └── tier=CHALLENGER/   # Partição por elo
│                   └── 2026-04-09/    # Partição por data
│                       └── BR1_123456789.json
│
├── silver/
│   ├── _meta/
│   │   └── schema_versions.json       # Controle de versão de schemas
│   │
│   └── patch=15.7.1/
│       ├── static/                    # Delta Lake tables
│       │   ├── champions/
│       │   ├── items/
│       │   └── runes/
│       │
│       └── matches/                   # Delta Lake table particionada
│           └── region=br1/
│               └── tier=CHALLENGER/
│
└── gold/
    ├── winrate_by_champion/           # Agregações cross-patch
    │   └── patch=15.7.1/
    │       └── region=br1/
    │
    ├── builds_analysis/
    │   └── patch=15.7.1/
    │       └── champion=Aatrox/
    │
    └── regional_comparison/
        └── patch=15.7.1/
```

### Vantagens desta estrutura

1. **Correlação direta**: Dados de partida sempre vinculados aos dados estáticos corretos
2. **Particionamento Hive-style**: Spark/Dremio detectam partições automaticamente (`patch=`, `region=`, `tier=`)
3. **Análise temporal**: Fácil comparar winrates e builds entre patches
4. **Manutenção simplificada**: Para limpar dados antigos, basta deletar a pasta do patch
    └── regional_stats/
```

## Próximo Passo

Agora você deve:
1. Criar as pastas na raiz do projeto
2. Ler o documento `02-SETUP_GUIDE.md` para configurar o ambiente Docker
3. Ler `04-DATA_QUALITY.md` para entender a validação de dados
4. Ler `05-DREMIO.md` para configurar o query engine

---

## Arquivos de Configuração do Projeto

### `pyproject.toml` - Gerenciamento de Dependências

O `pyproject.toml` é o arquivo central de configuração do projeto Python. Ele substitui os antigos `requirements.txt`, `setup.py` e arquivos de configuração separados.

**O que ele contém:**
- **Metadados do projeto**: nome, versão, descrição
- **Dependências**: bibliotecas necessárias (pyspark, boto3, etc)
- **Dependências de dev**: ferramentas só para desenvolvimento (pytest, ruff)
- **Configurações de ferramentas**: ruff, pytest, mypy em um lugar só

**Comandos úteis:**
```powershell
# Instalar dependências de produção + dev + airflow
pip install -e ".[dev,airflow]"

# Instalar só produção (como o container faz)
pip install .
```

### `.pre-commit-config.yaml` - Qualidade de Código

O pre-commit é um "porteiro" que roda antes de cada `git commit`. Ele:
- **Formata código** automaticamente com ruff
- **Detecta erros** de sintaxe antes de commitar
- **Padroniza arquivos** (remove espaços em branco, etc)

**Comandos úteis:**
```powershell
# Instalar os hooks (fazer uma vez)
pre-commit install

# Rodar manualmente em todos os arquivos
pre-commit run --all-files
```

---

> **Dica**: Use o comando abaixo para criar a estrutura básica de pastas:
> ```powershell
> # No PowerShell, execute na raiz do projeto
> mkdir docs, docker, src, dags, tests, notebooks, scripts, config
> mkdir src/extractors, src/transformers, src/loaders, src/utils, src/schemas
> mkdir src/transformers/bronze_to_silver, src/transformers/silver_to_gold
> mkdir tests/unit, tests/integration, tests/fixtures
> mkdir docs/architecture
> mkdir great_expectations, great_expectations/expectations, great_expectations/checkpoints
> ```
