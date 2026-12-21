# Automação Python + Bash

Kit de scripts para tarefas repetitivas de quem mantém sites e servidores: backup com rotação, health check de sites e disco, organização de arquivos e relatório de logs de acesso. Sem dependências externas (só a biblioteca padrão do Python e utilitários comuns do Linux).

| Ferramenta | Linguagem | O que faz |
|---|---|---|
| `scripts/backup.sh` | Bash | Compacta uma pasta em `.tar.gz`, grava o SHA-256 e mantém só os N backups mais recentes |
| `scripts/healthcheck.sh` | Bash | Testa se URLs respondem 2xx/3xx e se algum disco passou do limite; sai com código 1 em falha |
| `organizar` | Python | Separa os arquivos de uma pasta em `Imagens/`, `Documentos/`, `Videos/`... sem sobrescrever nada |
| `relatorio-logs` | Python | Resume logs do Nginx/Apache (também `.gz`) em Markdown ou JSON, com alerta de taxa de erro 5xx |

## Instalação

```bash
git clone https://github.com/murillorctdev/automacao-python-bash.git
cd automacao-python-bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

Requer Python 3.10+, Bash 4+, `curl`, `tar` e `sha256sum`.

## Uso

### Backup com rotação

```bash
./scripts/backup.sh -s /var/www/meusite -d /backups -k 7     # mantém os 7 mais recentes
./scripts/backup.sh -s /var/www/meusite -d /backups -n       # simulação
sha256sum -c /backups/meusite-20261221-030000.tar.gz.sha256  # conferir integridade
```

### Health check

```bash
./scripts/healthcheck.sh -u https://exemplo.com -u https://exemplo.com/api/health -l 85
./scripts/healthcheck.sh -f urls.txt   # uma URL por linha, # para comentários
```

```
OK    https://exemplo.com (200)
FALHA https://exemplo.com/api/health (503)
OK    disco / em 42%
```

### Organizar uma pasta

```bash
organizar ~/Downloads --simular   # mostra o que faria
organizar ~/Downloads
```

Arquivos com o mesmo nome viram `foto (1).png`, `foto (2).png`. Arquivos ocultos e subpastas não são tocados.

### Relatório de logs

```bash
relatorio-logs exemplos/access.log
relatorio-logs /var/log/nginx/access.log* -f json -o relatorio.json
cat access.log | relatorio-logs --max-erro 0.05   # código 2 se 5xx > 5%
```

## Agendando com cron

```cron
# backup todo dia às 3h, mantendo 14
0 3 * * *  /opt/automacao/scripts/backup.sh -s /var/www/site -d /backups -k 14 >> /var/log/backup.log 2>&1
# health check a cada 5 minutos
*/5 * * * * /opt/automacao/scripts/healthcheck.sh -f /opt/automacao/urls.txt || echo "site fora" | mail -s ALERTA voce@exemplo.com
# relatório semanal às segundas
0 8 * * 1  /opt/automacao/.venv/bin/relatorio-logs /var/log/nginx/access.log.1 -o /srv/relatorios/semana.md
```

## Estrutura

```
scripts/            scripts Bash (set -euo pipefail, validados com shellcheck)
src/automacao/      pacote Python com as ferramentas de linha de comando
tests/              testes com pytest (inclusive dos scripts Bash)
exemplos/           log de exemplo para testar o relatório
.github/workflows/  CI: ruff, shellcheck e pytest em Python 3.10 e 3.13
```

## Testes

```bash
pytest -v
ruff check .
shellcheck scripts/*.sh
```

## Licença

MIT
