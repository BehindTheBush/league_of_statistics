# OpenMetadata - Catálogo e Observabilidade de Dados

## O que é OpenMetadata?

OpenMetadata é uma plataforma open-source de descoberta, observabilidade e governança de dados. Ela serve como ponto central para documentar, monitorar e entender seu data lake.

## Por que usar no projeto?

```
┌─────────────────────────────────────────────────────────────────────┐
│                        OPENMETADATA                                  │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐ │
│  │  CATÁLOGO   │  │  LINEAGE    │  │  PROFILING  │  │   ALERTAS   │ │
│  │  DE DADOS   │  │  (Fluxo)    │  │(Estatísticas)│  │(Notificações)│
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘ │
│        │                │                │                │         │
│        ▼                ▼                ▼                ▼         │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │  Documenta    Visualiza      Analisa        Notifica sobre   │   │
│  │  tabelas,     fluxo dos      distribuição   mudanças de      │   │
│  │  colunas e    dados entre    de valores,    schema, dados    │   │
│  │  schemas      sistemas       nulls, tipos   faltantes, etc   │   │
│  └──────────────────────────────────────────────────────────────┘   │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

## Acesso

- **URL**: http://localhost:8585
- **Login inicial**: admin / admin
- **Mudar senha**: Recomendado no primeiro acesso

## Funcionalidades Principais

### 1. Catálogo de Dados (Data Catalog)

O catálogo permite documentar e descobrir seus assets de dados:

```
┌─────────────────────────────────────────────────────┐
│                  DATA CATALOG                        │
├─────────────────────────────────────────────────────┤
│                                                      │
│  Bronze Layer                                        │
│  ├── raw_matches         📊 Partidas brutas         │
│  ├── raw_champions       📊 Campeões                │
│  └── raw_items           📊 Itens                   │
│                                                      │
│  Silver Layer                                        │
│  ├── matches_cleaned     📊 Partidas limpas         │
│  ├── match_participants  📊 Participantes           │
│  └── builds              📊 Builds por partida      │
│                                                      │
│  Gold Layer                                          │
│  ├── champion_winrates   📊 Winrate por campeão     │
│  ├── popular_builds      📊 Builds mais usadas      │
│  └── elo_statistics      📊 Stats por elo           │
│                                                      │
└─────────────────────────────────────────────────────┘
```

**O que documentar em cada tabela:**
- Descrição do propósito
- Owner (responsável)
- Tags (elo, camadas, tipo de dado)
- Descrição de cada coluna
- Glossário de termos de negócio

### 2. Data Lineage (Linhagem de Dados)

Visualize como os dados fluem pelo pipeline:

```
┌────────────┐    ┌────────────┐    ┌────────────┐
│  Riot API  │───▶│   Bronze   │───▶│   Silver   │───▶ Gold
│ (matches)  │    │raw_matches │    │  cleaned   │    (agregado)
└────────────┘    └────────────┘    └────────────┘
       │                                   │
       │                                   ▼
       │          ┌────────────┐    ┌────────────┐
       └─────────▶│   Bronze   │───▶│   Silver   │───▶ Gold
                  │raw_champions│   │ champions  │    (joinado)
                  └────────────┘    └────────────┘
```

**Como funciona:**
- OpenMetadata pode extrair lineage automaticamente de queries SQL
- Também via API durante execução das DAGs
- Útil para impact analysis: "se mudar esta tabela, quem é afetado?"

### 3. Data Profiling

Estatísticas automáticas das suas colunas:

```
┌─────────────────────────────────────────────────────────────────┐
│  Tabela: gold.champion_winrates                                  │
├─────────────────────────────────────────────────────────────────┤
│  Coluna          │ Tipo    │ Nulls % │ Distintos │ Exemplo      │
├──────────────────┼─────────┼─────────┼───────────┼──────────────│
│  champion_id     │ INT     │   0%    │    167    │ 1, 2, 3...   │
│  champion_name   │ STRING  │   0%    │    167    │ Aatrox, Ahri │
│  elo             │ STRING  │   0%    │      9    │ IRON, BRONZE │
│  region          │ STRING  │   0%    │     11    │ BR1, NA1     │
│  winrate         │ FLOAT   │   0%    │    N/A    │ 0.45 - 0.58  │
│  pick_rate       │ FLOAT   │   0%    │    N/A    │ 0.01 - 0.15  │
│  total_matches   │ INT     │   0%    │    N/A    │ 100 - 50000  │
└─────────────────────────────────────────────────────────────────┘
```

**Benefícios:**
- Detecta mudanças na distribuição de dados
- Identifica problemas de qualidade (muitos nulls, valores únicos inesperados)
- Baseline para comparação ao longo do tempo

### 4. Alertas e Notificações

Configure alertas para:

| Evento | Exemplo | Ação |
|--------|---------|------|
| Schema Change | Nova coluna adicionada | Slack/Email |
| Data Freshness | Tabela não atualizada há 24h | Alerta crítico |
| Data Quality | Null % aumentou 10% | Warning |
| Owner Change | Novo responsável | Notificação |

## Configuração Inicial

### Passo 1: Primeiro Acesso

```bash
# Suba os serviços necessários
docker compose up -d postgres elasticsearch openmetadata

# Aguarde OpenMetadata inicializar (pode levar 2-3 min)
docker compose logs -f openmetadata
# Procure por: "Started OpenMetadataApplication"

# Acesse: http://localhost:8585
```

### Passo 2: Conectar ao MinIO (S3)

1. Vá em **Settings** → **Services** → **Databases** → **Add New Service**
2. Selecione **S3** ou **Custom Database**
3. Configure:

```yaml
Service Name: minio-datalake
Service Type: S3

Connection:
  AWS Access Key ID: minioadmin
  AWS Secret Access Key: minioadmin
  AWS Region: us-east-1
  Endpoint URL: http://minio:9000
```

### Passo 3: Conectar ao Dremio

1. **Settings** → **Services** → **Databases** → **Add New Service**
2. Selecione **Dremio**
3. Configure:

```yaml
Service Name: dremio
Host: dremio
Port: 31010
Username: <seu_usuario_dremio>
Password: <sua_senha_dremio>
```

### Passo 4: Ingestão de Metadados

Após conectar os serviços, crie um **Ingestion Pipeline**:

1. Vá no serviço criado → **Ingestion**
2. Clique **Add Ingestion**
3. Configure frequência (ex: diária)
4. OpenMetadata vai descobrir automaticamente:
   - Buckets/schemas
   - Tabelas
   - Colunas e tipos

## Integração com Airflow

Registre lineage automaticamente nas suas DAGs:

```python
# dags/exemplo_com_lineage.py
from airflow import DAG
from airflow.operators.python import PythonOperator
from datetime import datetime

# OpenMetadata SDK
from metadata.ingestion.api.source import SourceStatus
from metadata.ingestion.ometa.ometa_api import OpenMetadata
from metadata.generated.schema.entity.services.connections.metadata.openMetadataConnection import OpenMetadataConnection

def transform_with_lineage(**context):
    """
    Exemplo de task que registra lineage no OpenMetadata
    """
    # Conexão com OpenMetadata
    server_config = OpenMetadataConnection(
        hostPort="http://openmetadata:8585/api",
        authProvider="openmetadata",
        securityConfig={"jwtToken": "seu_token_jwt"}
    )
    
    metadata = OpenMetadata(server_config)
    
    # Seu código de transformação aqui
    # ...
    
    # Registrar lineage
    # (em produção, use o SDK completo para criar LineageEdge)
    
with DAG(
    dag_id='exemplo_lineage',
    start_date=datetime(2024, 1, 1),
    schedule_interval='@daily',
    catchup=False
) as dag:
    
    transform = PythonOperator(
        task_id='transform_silver',
        python_callable=transform_with_lineage
    )
```

## Estrutura de Tags Sugerida

Organize seus dados com tags consistentes:

```
Tags
├── Camadas
│   ├── bronze
│   ├── silver
│   └── gold
│
├── Domínios
│   ├── matches
│   ├── champions
│   ├── items
│   └── builds
│
├── Elos
│   ├── iron
│   ├── bronze
│   ├── silver
│   ├── gold
│   ├── platinum
│   ├── emerald
│   ├── diamond
│   ├── master
│   ├── grandmaster
│   └── challenger
│
└── Regiões
    ├── br1
    ├── na1
    ├── euw1
    └── ...
```

## Glossário de Termos

Configure um glossário de negócio:

| Termo | Definição |
|-------|-----------|
| Winrate | Percentual de vitórias de um campeão (wins / total_matches) |
| Pick Rate | Frequência com que um campeão é escolhido |
| Ban Rate | Frequência com que um campeão é banido |
| Build | Combinação de itens comprados durante uma partida |
| Elo | Sistema de classificação de habilidade do jogador |
| Match | Uma partida completa de League of Legends |

## Boas Práticas

### 1. Documentação

✅ **Faça:**
- Descreva TODAS as tabelas e colunas
- Defina owners para cada asset
- Use tags consistentes
- Mantenha glossário atualizado

❌ **Evite:**
- Tabelas sem descrição
- Colunas com nomes crípticos não documentados
- Assets órfãos (sem owner)

### 2. Profiling

```
Frequência Sugerida por Camada:
┌─────────┬────────────┬────────────────────────────┐
│ Camada  │ Frequência │ Motivo                     │
├─────────┼────────────┼────────────────────────────┤
│ Bronze  │ Semanal    │ Dados brutos, menos crítico│
│ Silver  │ Diário     │ Transformações frequentes  │
│ Gold    │ Diário     │ Dados consumidos, crítico  │
└─────────┴────────────┴────────────────────────────┘
```

### 3. Alertas

Configure alertas graduais:

```
┌────────────────────────────────────────────────────────┐
│  Nível    │ Condição              │ Ação Sugerida      │
├───────────┼───────────────────────┼────────────────────┤
│ INFO      │ Schema alterado       │ Log                │
│ WARNING   │ Null % > 20%          │ Slack              │
│ HIGH      │ Tabela não atualizada │ Email              │
│ CRITICAL  │ Tabela vazia          │ PagerDuty/Chamada  │
└────────────────────────────────────────────────────────┘
```

## Troubleshooting

### OpenMetadata não inicia

```bash
# Verifique se Elasticsearch está rodando
docker compose logs elasticsearch

# OpenMetadata precisa do ES healthy antes de iniciar
docker compose ps elasticsearch

# Se ES não está healthy, pode precisar de mais memória
# Verifique: vm.max_map_count (Linux) ou Docker Desktop memory
```

### Erro de conexão com PostgreSQL

```bash
# Verifique se o database foi criado
docker compose exec postgres psql -U airflow -l

# Deve mostrar: openmetadata_db
```

### Ingestão falha

```bash
# Verifique logs detalhados
docker compose exec openmetadata cat /opt/openmetadata/logs/openmetadata.log

# Teste conectividade
docker compose exec openmetadata curl -v http://minio:9000
docker compose exec openmetadata curl -v http://dremio:31010
```

## Recursos

- [Documentação Oficial](https://docs.open-metadata.org/)
- [GitHub](https://github.com/open-metadata/OpenMetadata)
- [Slack Community](https://slack.open-metadata.org/)
- [YouTube Tutorials](https://www.youtube.com/c/OpenMetadata)

## Próximos Passos

1. [ ] Acessar http://localhost:8585 e mudar senha inicial
2. [ ] Conectar MinIO como serviço de storage
3. [ ] Conectar Dremio como database
4. [ ] Criar primeiro pipeline de ingestão
5. [ ] Documentar tabelas Bronze existentes
6. [ ] Configurar alertas de freshness
7. [ ] Definir glossário de termos do projeto
