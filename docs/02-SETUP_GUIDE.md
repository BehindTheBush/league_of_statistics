# Guia de Setup - Ambiente de Desenvolvimento

## Pré-requisitos

Antes de começar, certifique-se de ter instalado:

| Ferramenta | Versão Mínima | Verificar Instalação |
|------------|---------------|----------------------|
| Docker Desktop | 4.0+ | `docker --version` |
| Docker Compose | 2.0+ | `docker compose version` |
| Python | 3.11+ | `python --version` |
| Git | 2.30+ | `git --version` |

## Passo 1: Criar API Key da Riot Games

1. Acesse [Riot Developer Portal](https://developer.riotgames.com/)
2. Faça login com sua conta Riot
3. Aceite os termos de uso
4. Na dashboard, você verá sua **Development API Key**

### ⚠️ Importante sobre API Keys

| Tipo | Rate Limit | Validade | Uso |
|------|------------|----------|-----|
| Development | 20 requests/sec, 100 requests/2min | 24 horas | Testes e desenvolvimento |
| Personal | Varia por endpoint | Permanente | Projetos pessoais (requer aprovação) |
| Production | Alto | Permanente | Apps públicos (requer aprovação) |

**Recomendação**: Para este projeto, comece com a Development Key. Quando tiver o MVP funcionando, solicite uma Personal Key.

## Passo 2: Configurar Variáveis de Ambiente

Crie o arquivo `.env` na pasta `docker/`:

```bash
# docker/.env

# ========================================
# Riot Games API
# ========================================
RIOT_API_KEY=RGAPI-xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx

# ========================================
# MinIO (S3-compatible storage)
# ========================================
MINIO_ROOT_USER=admin
MINIO_ROOT_PASSWORD=admin123
MINIO_ENDPOINT=http://minio:9000

# ========================================
# Airflow 3 (CeleryExecutor)
# ========================================
AIRFLOW_UID=50000
AIRFLOW_PROJ_DIR=..
AIRFLOW_PORT=8080

# Database do Airflow
AIRFLOW_DB_USER=airflow
AIRFLOW_DB_PASSWORD=airflow123

# Gere uma Fernet key com: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
AIRFLOW_FERNET_KEY=sua-fernet-key-aqui

# Admin user
AIRFLOW_ADMIN_USER=admin
AIRFLOW_ADMIN_PASSWORD=admin

# Redis (broker do Celery)
REDIS_PORT=6379

# Workers Resources (ajuste conforme sua máquina)
WORKER_BRONZE_CPUS=2.0
WORLER_BRONZE_RAM=4G
WORKER_SILVER_CPUS=2.0
WORLER_SILVER_RAM=4G
WORKER_GOLD_CPUS=2.0
WORLER_GOLD_RAM=4G

# ========================================
# Postgres (OpenMetadata)
# ========================================
POSTGRES_USER=openmetadata
POSTGRES_PASSWORD=openmetadata123
POSTGRES_DB=openmetadata_db

# ========================================
# Spark
# ========================================
SPARK_MASTER_URL=spark://spark-master:7077
```

## Passo 3: Criar o Docker Compose

O arquivo `docker-compose.yml` deve ser criado em `docker/`. Veja o documento `docker-compose.example.yml` com explicações detalhadas de cada serviço.

## Passo 4: Subir o Ambiente

```powershell
# Navegue até a pasta docker
cd docker

# Suba todos os serviços
docker compose up -d

# Verifique se estão rodando
docker compose ps
```

### URLs dos Serviços

| Serviço | URL | Credenciais |
|---------|-----|-------------|
| MinIO Console | http://localhost:9001 | admin / admin123 |
| Airflow | http://localhost:8080 | admin / admin |
| Spark Master UI | http://localhost:8081 | - |
| Dremio | http://localhost:9047 | Criar no primeiro acesso |
| OpenMetadata | http://localhost:8585 | admin / admin |

## Passo 5: Criar Buckets no MinIO

Após o MinIO subir, acesse o console e crie os buckets manualmente, ou execute o script:

```python
# scripts/setup_minio_buckets.py
# Você vai implementar este script

# Buckets necessários:
# - bronze
# - silver  
# - gold
```

## Verificação do Setup

Execute esta checklist para garantir que tudo está funcionando:

- [ ] `docker compose ps` mostra todos os containers "healthy"
- [ ] MinIO Console acessível em http://localhost:9001
- [ ] Airflow UI acessível em http://localhost:8080
- [ ] Spark Master UI acessível em http://localhost:8081
- [ ] API Key da Riot testada com curl:

```powershell
# Teste sua API Key (substitua pela sua)
$headers = @{ "X-Riot-Token" = "RGAPI-sua-key-aqui" }
Invoke-RestMethod -Uri "https://br1.api.riotgames.com/lol/status/v4/platform-data" -Headers $headers
```

## Troubleshooting Comum

### Erro: "port already in use"
```powershell
# Encontre o processo usando a porta
netstat -ano | findstr :8080
# Mate o processo ou mude a porta no docker-compose
```

### Erro: "insufficient memory"
O Spark pode consumir muita RAM. No Docker Desktop:
- Settings → Resources → Memory → Aumente para 8GB+

### Erro: "permission denied" no Airflow
```powershell
# No Linux/Mac, ajuste o UID
echo -e "AIRFLOW_UID=$(id -u)" >> .env
```

## Passo 6: Configurar Ambiente de Desenvolvimento Local

O ambiente Docker roda as DAGs, mas você precisa de um **venv local** para:
- IntelliSense/autocompletion no VS Code
- Rodar linters e formatadores
- Executar testes

### Criar venv e instalar dependências

```powershell
# Na raiz do projeto (E:\league_of_statistics)
python -m venv .venv

# Ativar o venv
.venv\Scripts\activate

# Instalar todas as dependências (produção + dev + airflow)
pip install -e ".[dev,airflow]"
```

### Configurar VS Code

1. Abra o VS Code no projeto
2. Pressione `Ctrl+Shift+P`
3. Digite "Python: Select Interpreter"
4. Escolha `.venv\Scripts\python.exe`

### Instalar Pre-commit (qualidade de código)

O pre-commit é um "porteiro" que verifica seu código antes de cada commit:

```powershell
# Com o venv ativado
pre-commit install
```

Agora, toda vez que você fizer `git commit`:
- O código será formatado automaticamente (ruff)
- Erros de sintaxe serão detectados
- Arquivos serão padronizados (trailing whitespace, etc)

### Estrutura de dependências

| Grupo | O que instala | Onde roda |
|-------|---------------|-----------|
| `dependencies` | pyspark, boto3, great-expectations... | Container + Local |
| `dev` | pytest, ruff, pre-commit, mypy | Só local |
| `airflow` | apache-airflow base | Só local (container já tem) |

### Adicionar novas dependências

Edite o `pyproject.toml` na raiz do projeto:

```toml
# Para dependências de produção (vão pro container)
dependencies = [
    "nova-biblioteca>=1.0.0",
]

# Para dependências só de desenvolvimento
[project.optional-dependencies]
dev = [
    "nova-lib-dev>=1.0.0",
]
```

Depois:
```powershell
# Atualizar venv local
pip install -e ".[dev,airflow]"

# Rebuild do container
cd docker
docker compose up -d --build
```

## Próximo Passo

Após o ambiente estar rodando:
1. Leia `03-RIOT_API.md` para entender os endpoints
2. Comece implementando `src/extractors/base.py` com rate limiting
3. Teste a extração manualmente antes de criar DAGs

---

> **Dica de Estudo**: Antes de implementar, explore manualmente cada serviço:
> - Faça upload de um arquivo no MinIO
> - Crie uma DAG simples no Airflow (print "hello")
> - Execute um job Spark básico (count de um CSV)
