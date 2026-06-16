# Power-Bye-ESA

Script para conectar no **Power BI** via linha de comando (Python) e listar:

- Workspaces
- Datasets
- Reports
- Dashboards
- Dataflows

## Requisitos

- Python 3.9+ (funciona sem dependências externas)
- App Registration no Entra ID com Service Principal habilitado no Power BI
- Permissões da app no workspace (Member/Admin)

## Como usar

### 1) Defina as credenciais (recomendado por variáveis de ambiente)

```bash
export POWERBI_TENANT_ID="seu-tenant-id"
export POWERBI_CLIENT_ID="seu-client-id"
export POWERBI_CLIENT_SECRET="seu-client-secret"
```

### 2) Liste workspaces

```bash
python3 powerbi_cli.py
```

### 3) Liste também os ativos de um workspace

```bash
python3 powerbi_cli.py --workspace-id "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
```

### 4) Saída em JSON (opcional)

```bash
python3 powerbi_cli.py --workspace-id "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx" --json
```