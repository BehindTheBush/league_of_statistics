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
│   │   ├── airflow/
│   │   │   └── Dockerfile         # Imagem customizada do Airflow
│   │   └── spark/
│   │       └── Dockerfile         # Imagem customizada do Spark (com JARs S3A)
│   ├── init-scripts/              # Scripts de inicialização do PostgreSQL
│   └── .env.example               # Template de variáveis de ambiente
│
├── src/                           # Código fonte principal
│   ├── __init__.py
│   │
│   ├── extractors/                # Módulos de extração (API clients)
│   │   ├── __init__.py
│   │   └── DataDragonExtractor.py # Extrator do Data Dragon (campeões, itens, runas)
│   │
│   ├── transformers/              # Transformações Spark (scripts PySpark)
│   │   ├── bronze_to_silver/      # Jobs Bronze → Silver
│   │   │   └── ddragon_transformer.py  # Transforma dados estáticos do DDragon
│   │   └── silver_to_gold/        # Jobs Silver → Gold
│   │
│   ├── loaders/                   # Módulos de carga no storage
│   │   ├── __init__.py
│   │   └── MinIOLoader.py         # Upload para MinIO (S3-compatible)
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
│   ├── ingest_ddragon.py          # DAG: ingesta dados estáticos do Data Dragon → Bronze
│   └── transform_ddragon.py       # DAG: transforma DDragon Bronze → Silver (Asset-driven)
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
│   └── ddragon/
│       └── patch=16.8.1/              # Partição por patch (Hive-style)
│           ├── champions/
│           │   ├── _index.json        # Sumário de todos os campeões
│           │   ├── Aatrox.json        # Dados detalhados por campeão
│           │   └── ...                # Um arquivo por campeão
│           ├── items/
│           │   └── _index.json        # Dados de todos os itens
│           └── runes/
│               └── _index.json        # Dados de todas as runas
│
├── silver/
│   ├── _meta/
│   │   └── schema_versions.json       # Controle de versão de schemas
│   │
│   └── ddragon/
│       └── patch=16.8.1/
│           ├── dim_champions/         # Parquet: atributos base dos campeões
│           ├── dim_items/             # Parquet: atributos dos itens
│           └── dim_runes/             # Parquet: árvore de runas
│
└── gold/
    ├── winrate_by_champion/           # Agregações cross-patch
    ├── builds_analysis/
    └── regional_comparison/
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
