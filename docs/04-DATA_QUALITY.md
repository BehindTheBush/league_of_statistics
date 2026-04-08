# Qualidade de Dados com Great Expectations

## Por que Validar Dados?

Dados ruins propagados para camadas superiores causam:
- Métricas de winrate incorretas (ex: > 100%)
- Duplicatas inflando contagens
- Joins falhando por IDs nulos
- Decisões erradas baseadas em dados corrompidos

**Regra de ouro:** Valide ANTES de transformar, não depois.

```
Bronze → [Validação] → Silver → [Validação] → Gold
           ↓                        ↓
      Quarentena              Quarentena
```

## O que é Great Expectations?

Framework Python para definir, documentar e validar dados através de "expectations" (expectativas/regras).

**Benefícios:**
- Regras em código (versionável no Git)
- Relatórios HTML automáticos
- Integração nativa com Airflow, Spark, Pandas
- Documentação automática dos dados

## Instalação

```bash
pip install great_expectations
```

Ou adicione ao `requirements.txt`:
```
great_expectations>=0.18.0
```

## Setup Inicial

```powershell
# Na raiz do projeto
cd e:\league_of_statistics
great_expectations init
```

Isso cria a estrutura:
```
great_expectations/
├── great_expectations.yml    # Configuração principal
├── expectations/             # Suas regras de validação
├── checkpoints/              # Configuração de execução
├── plugins/                  # Customizações
└── uncommitted/              # Relatórios (não versionar)
    └── data_docs/            # HTML gerado
```

## Conceitos Fundamentais

### 1. Data Source
Onde os dados estão (Pandas DataFrame, Spark, S3, etc.)

### 2. Expectation
Uma regra que os dados devem satisfazer

### 3. Expectation Suite
Conjunto de expectations para um dataset

### 4. Checkpoint
Configuração que une Data Source + Suite + Actions

### 5. Data Docs
Documentação HTML gerada automaticamente

## Expectations para League of Statistics

### Bronze → Silver: Validação de Partidas

```python
# great_expectations/expectations/bronze_matches_suite.py

# Criar suite programaticamente
from great_expectations.core import ExpectationSuite, ExpectationConfiguration

suite = ExpectationSuite(expectation_suite_name="bronze_matches_suite")

# ========================================
# Validações de Schema
# ========================================

# matchId nunca pode ser nulo (é nossa chave)
suite.add_expectation(
    ExpectationConfiguration(
        expectation_type="expect_column_values_to_not_be_null",
        kwargs={"column": "matchId"}
    )
)

# championId deve existir
suite.add_expectation(
    ExpectationConfiguration(
        expectation_type="expect_column_values_to_not_be_null",
        kwargs={"column": "championId"}
    )
)

# ========================================
# Validações de Domínio (Regras de Negócio)
# ========================================

# gameDuration deve ser positivo (em segundos)
suite.add_expectation(
    ExpectationConfiguration(
        expectation_type="expect_column_values_to_be_between",
        kwargs={
            "column": "gameDuration",
            "min_value": 300,    # Mínimo 5 minutos (surrender)
            "max_value": 7200    # Máximo 2 horas
        }
    )
)

# queueId deve ser um dos valores válidos
suite.add_expectation(
    ExpectationConfiguration(
        expectation_type="expect_column_values_to_be_in_set",
        kwargs={
            "column": "queueId",
            "value_set": [420, 440, 400, 430, 450]  # Ranked, Flex, Normal, Blind, ARAM
        }
    )
)

# kills, deaths, assists não podem ser negativos
for col in ["kills", "deaths", "assists"]:
    suite.add_expectation(
        ExpectationConfiguration(
            expectation_type="expect_column_values_to_be_between",
            kwargs={"column": col, "min_value": 0, "max_value": 100}
        )
    )

# win deve ser booleano (true/false)
suite.add_expectation(
    ExpectationConfiguration(
        expectation_type="expect_column_values_to_be_in_set",
        kwargs={"column": "win", "value_set": [True, False, "true", "false", 1, 0]}
    )
)
```

### Silver → Gold: Validação de Agregações

```python
# great_expectations/expectations/silver_matches_suite.py

suite = ExpectationSuite(expectation_suite_name="silver_matches_suite")

# Sem duplicatas de matchId
suite.add_expectation(
    ExpectationConfiguration(
        expectation_type="expect_column_values_to_be_unique",
        kwargs={"column": "matchId"}
    )
)

# Colunas obrigatórias devem existir
required_columns = [
    "matchId", "championId", "championName", "win", 
    "kills", "deaths", "assists", "region", "tier"
]
suite.add_expectation(
    ExpectationConfiguration(
        expectation_type="expect_table_columns_to_match_set",
        kwargs={"column_set": required_columns, "exact_match": False}
    )
)

# tier deve ser um elo válido
suite.add_expectation(
    ExpectationConfiguration(
        expectation_type="expect_column_values_to_be_in_set",
        kwargs={
            "column": "tier",
            "value_set": [
                "IRON", "BRONZE", "SILVER", "GOLD", "PLATINUM",
                "EMERALD", "DIAMOND", "MASTER", "GRANDMASTER", "CHALLENGER"
            ]
        }
    )
)
```

### Gold: Validação de Métricas Finais

```python
# great_expectations/expectations/gold_winrate_suite.py

suite = ExpectationSuite(expectation_suite_name="gold_winrate_suite")

# Winrate deve estar entre 0 e 100
suite.add_expectation(
    ExpectationConfiguration(
        expectation_type="expect_column_values_to_be_between",
        kwargs={"column": "winrate", "min_value": 0, "max_value": 100}
    )
)

# total_games deve ser positivo
suite.add_expectation(
    ExpectationConfiguration(
        expectation_type="expect_column_values_to_be_between",
        kwargs={"column": "total_games", "min_value": 1}
    )
)

# Combinação champion + tier + region deve ser única
suite.add_expectation(
    ExpectationConfiguration(
        expectation_type="expect_compound_columns_to_be_unique",
        kwargs={"column_list": ["championId", "tier", "region"]}
    )
)
```

## Executando Validações

### Método 1: Script Python

```python
# scripts/validate_bronze.py

import great_expectations as gx

# Conectar ao contexto
context = gx.get_context()

# Carregar dados (exemplo com Pandas)
import pandas as pd
df = pd.read_parquet("s3://bronze/matches/region=br1/date=2026-03-28/")

# Executar validação
result = context.run_checkpoint(
    checkpoint_name="bronze_matches_checkpoint",
    batch_request={
        "runtime_parameters": {"batch_data": df},
        "batch_identifiers": {"default_identifier_name": "bronze_matches"}
    }
)

# Verificar resultado
if not result.success:
    print("❌ Validação falhou! Verifique Data Docs.")
    # Mover para quarentena ou abortar pipeline
else:
    print("✅ Dados válidos, prosseguindo...")
```

### Método 2: Integração com Airflow

```python
# dags/validate_and_transform.py

from airflow import DAG
from airflow.operators.python import PythonOperator, BranchPythonOperator
from datetime import datetime

def validate_bronze(**context):
    """Valida dados bronze antes de transformar"""
    import great_expectations as gx
    
    gx_context = gx.get_context()
    result = gx_context.run_checkpoint(checkpoint_name="bronze_matches_checkpoint")
    
    if result.success:
        return "transform_to_silver"  # Próxima task
    else:
        return "quarantine_data"  # Task de quarentena

def quarantine_data(**context):
    """Move dados inválidos para bucket de quarentena"""
    # Implementar lógica de quarentena
    pass

def transform_to_silver(**context):
    """Transforma Bronze → Silver"""
    # Spark job aqui
    pass

with DAG(
    "validate_and_transform",
    start_date=datetime(2026, 3, 28),
    schedule_interval="@daily"
) as dag:
    
    validate = BranchPythonOperator(
        task_id="validate_bronze",
        python_callable=validate_bronze
    )
    
    quarantine = PythonOperator(
        task_id="quarantine_data",
        python_callable=quarantine_data
    )
    
    transform = PythonOperator(
        task_id="transform_to_silver",
        python_callable=transform_to_silver
    )
    
    validate >> [quarantine, transform]
```

## Estrutura de Pastas Recomendada

```
league_of_statistics/
├── great_expectations/
│   ├── great_expectations.yml
│   ├── expectations/
│   │   ├── bronze_matches_suite.json
│   │   ├── silver_matches_suite.json
│   │   └── gold_winrate_suite.json
│   ├── checkpoints/
│   │   ├── bronze_checkpoint.yml
│   │   ├── silver_checkpoint.yml
│   │   └── gold_checkpoint.yml
│   └── uncommitted/           # .gitignore
│       └── data_docs/
└── src/
    └── validators/            # Helpers de validação
        ├── __init__.py
        └── expectations.py
```

## Visualizando Resultados

Após executar validações, acesse os Data Docs:

```bash
great_expectations docs build
# Abre no navegador automaticamente
```

O relatório HTML mostra:
- ✅ Expectations que passaram
- ❌ Expectations que falharam (com amostras dos dados problemáticos)
- 📊 Estatísticas dos dados

## Checklist de Implementação

Para você implementar:

1. [ ] Instalar Great Expectations: `pip install great_expectations`
2. [ ] Inicializar projeto: `great_expectations init`
3. [ ] Criar suite para Bronze: `bronze_matches_suite`
4. [ ] Criar suite para Silver: `silver_matches_suite`
5. [ ] Criar checkpoint para cada suite
6. [ ] Integrar validação nas DAGs do Airflow
7. [ ] Configurar bucket de quarentena no MinIO

## Expectations Mais Usadas

| Expectation | Descrição |
|-------------|-----------|
| `expect_column_values_to_not_be_null` | Coluna não tem nulos |
| `expect_column_values_to_be_unique` | Valores únicos |
| `expect_column_values_to_be_between` | Valor em range |
| `expect_column_values_to_be_in_set` | Valor em lista |
| `expect_table_row_count_to_be_between` | Quantidade de linhas |
| `expect_column_to_exist` | Coluna existe |
| `expect_table_columns_to_match_set` | Schema esperado |

## Referências

- [Great Expectations Docs](https://docs.greatexpectations.io/)
- [Expectation Gallery](https://greatexpectations.io/expectations/)
- [Airflow Integration](https://docs.greatexpectations.io/docs/deployment_patterns/how_to_use_great_expectations_with_airflow)
