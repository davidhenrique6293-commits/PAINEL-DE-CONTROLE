# Painel de Controle

Aplicação web em Flask para gerenciamento de conteúdo e informações escolares, com telas de login, divulgação, provas, eventos, atividades, trabalhos e reuniões.

## Estrutura

- `painel.py` - arquivo principal da aplicação Flask
- `models.py` - definições e acesso ao banco de dados
- `content_handlers.py` - lógica de tratamento de conteúdo
- `templates/` - páginas HTML do front-end
- `static/` - arquivos JavaScript e CSS
- `requirements.txt` - dependências Python

## Dependências

```bash
pip install -r requirements.txt
```

## Variáveis de ambiente

Use um arquivo `.env` na raiz do projeto para definir os valores locais. Exemplo mínimo:

```env
SECRET_KEY=troque_essa_chave_para_producao
ADMIN_KEY=alguma_chave_de_admin
ADMIN_KEY_PROFESSOR=alguma_chave_de_professor
ADMIN_KEY_COORDENACAO=alguma_chave_de_coordenacao
ADMIN_KEY_MODERADOR=alguma_chave_de_moderador
```

## Executando localmente

```bash
python painel.py
```

A aplicação deve ficar disponível em `http://127.0.0.1:5000`.

## Ignorar no Git

O projeto já possui um `.gitignore` configurado para ignorar:

- ambientes virtuais (`.venv/`, `venv/`, `env/`, `ENV/`)
- configurações do editor (`.vscode/`)
- arquivos de ambiente local (`.env`)
- bancos de dados e backups (`*.db`, `db_backups/`, `backups/`, `*.sqlite3`)
- caches e arquivos temporários (`__pycache__/`, `.pytest_cache/`, `*.log`, etc.)

## Observações

- `scripts/` foi adicionado ao `.gitignore` para não incluir utilitários de manutenção no repositório principal.
- Se precisar subir para o GitHub, mantenha somente o código-fonte, templates, estáticos e `requirements.txt`.
