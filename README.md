# League of Statistics 📊

Projeto de Data Engineering para análise de dados de League of Legends usando APIs da Riot Games.

## Objetivo

Construir um Data Lakehouse com arquitetura Medallion (Bronze → Silver → Gold) para:

- Analisar **winrate** de campeões por elo e região
- Identificar **builds mais usadas** (itens, runas)
- Comparar estatísticas entre regiões do mundo

## Tech Stack

| Componente | Tecnologia |
|------------|------------|
| Linguagem | Python 3.11+ |
| Orquestrador | Apache Airflow 3 (CeleryExecutor) |
| Processamento | Apache Spark 3.5 |
| Storage | MinIO (S3-compatible) |
| Formato | Delta Lake |
| Query Engine | Dremio |
| Data Quality | Great Expectations |
| Data Catalog | OpenMetadata |
| Ambiente | Docker Compose |

## Quick Start

```powershell
# 1. Clone o repositório
git clone <repo-url>
cd league_of_statistics

# 2. Configure as variáveis de ambiente
cp docker/.env.example docker/.env
# Edite docker/.env e adicione sua RIOT_API_KEY

# 3. Suba o ambiente Docker
cd docker
docker compose up -d

# 4. Configure o ambiente de desenvolvimento local
cd ..
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev,airflow]"
pre-commit install

# 5. Acesse os serviços
# MinIO: http://localhost:9001 (admin/admin123)
# Airflow: http://localhost:8080 (admin/admin)
# Spark: http://localhost:8081
# Dremio: http://localhost:9047
# OpenMetadata: http://localhost:8585 (admin/admin)
```

## Documentação

| Documento | Descrição |
|-----------|-----------|
| [01-PROJECT_STRUCTURE.md](docs/01-PROJECT_STRUCTURE.md) | Estrutura de pastas |
| [02-SETUP_GUIDE.md](docs/02-SETUP_GUIDE.md) | Guia de configuração |
| [03-RIOT_API.md](docs/03-RIOT_API.md) | Documentação da API |
| [04-DATA_QUALITY.md](docs/04-DATA_QUALITY.md) | Validação com Great Expectations |
| [05-DREMIO.md](docs/05-DREMIO.md) | Query Engine e exploração |
| [06-OPENMETADATA.md](docs/06-OPENMETADATA.md) | Catálogo e observabilidade |

## Arquitetura

```
[Riot API] → [Extractors] → [Airflow DAGs]
                                  ↓
                          [MinIO - Bronze]
                                  ↓
                    [Great Expectations - Validação]
                                  ↓
                          [Spark Jobs]
                                  ↓
                          [MinIO - Silver]  ←──── [OpenMetadata]
                                  ↓                    │
                    [Great Expectations - Validação]   │ Catálogo
                                  ↓                    │ Lineage
                          [Spark Jobs]                 │ Profiling
                                  ↓                    │ Alertas
                          [MinIO - Gold]  ←────────────┘
                                  ↓
                          [Dremio - Queries/BI]
```

## Estrutura de Dados

### Bronze (Raw)
- Dados brutos da API em JSON/Parquet
- Sem transformação, apenas persistência

### Silver (Cleaned)
- Dados limpos e tipados
- Schema validado com Delta Lake
- Deduplicação aplicada

### Gold (Aggregated)
- Métricas de negócio calculadas
- Prontas para visualização
- Particionadas por elo/região

## Ambiente de Desenvolvimento

O projeto usa `pyproject.toml` como fonte única de dependências:

```powershell
# Criar e ativar venv
python -m venv .venv
.venv\Scripts\activate

# Instalar dependências (produção + dev + airflow base)
pip install -e ".[dev,airflow]"

# Configurar pre-commit (qualidade de código)
pre-commit install
```

### Adicionar novas dependências

1. Edite `pyproject.toml` → seção `dependencies`
2. Reinstale localmente: `pip install -e ".[dev,airflow]"`
3. Rebuild do container: `docker compose up -d --build`

## Status do Projeto

- [ ] Setup do ambiente Docker
- [ ] Extratores da API
- [ ] Pipeline Bronze
- [ ] Pipeline Silver
- [ ] Pipeline Gold
- [ ] Dashboard

---

**Autor:** Eduardo Luis Hosda  
**Última atualização:** Abril 2026
