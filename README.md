# Vortex API

Backend do MVP do Vortex ("Live in Motion"): autenticação, treinos, suplementos com
**calculadora de suplementação** e **lembretes de horário de ingestão**.

Stack: Python 3.11+, FastAPI, SQLAlchemy 2, SQLite (dev) / PostgreSQL (produção), JWT, pytest.

## Rodando localmente

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

- Documentação interativa: http://localhost:8000/docs (use o botão **Authorize** após registrar)
- Testes: `python -m pytest -q`

## Variáveis de ambiente

| Variável | Para quê | Padrão |
|---|---|---|
| `SECRET_KEY` | Assina os tokens JWT. **Obrigatória em produção** (`python -c "import secrets;print(secrets.token_urlsafe(32))"`) | chave temporária |
| `DATABASE_URL` | Banco de dados | `sqlite:///./vortex.db` |
| `CORS_ORIGINS` | Origens do frontend, separadas por vírgula (ex.: `https://vortex.vercel.app`) | localhost:5173 e :3000 |
| `ACCESS_TOKEN_MINUTES` | Validade do token | `120` |

## Endpoints

| Área | Rotas |
|---|---|
| Auth | `POST /auth/register`, `POST /auth/login` (form: `username` = e-mail, `password`), `GET/PATCH /auth/me` |
| Treinos | `POST/GET /workouts`, `GET/PATCH/DELETE /workouts/{id}` (exercícios aninhados) |
| Suplementos | `POST/GET /supplements`, `GET/PATCH/DELETE /supplements/{id}` |
| Estoque e custo | `GET /supplements/{id}/stock` (dias restantes, data em que acaba, quando repor, custo por dia) |
| Tomadas | `POST/GET /supplements/{id}/intake` (confirma a tomada e baixa o estoque) |
| Lembretes | `POST/GET /reminders`, `PATCH/DELETE /reminders/{id}`, `GET /reminders/upcoming?hours=24` |
| Calculadora | `GET /calculator/references`, `GET /calculator/dose?supplement=creatine&weight_kg=80` |

### Como os lembretes funcionam

O backend **não envia notificações**: ele guarda os horários (no fuso do usuário) e responde
`GET /reminders/upcoming`. O frontend consulta esse endpoint (polling) e avisa o usuário.
A tomada só é registrada quando o usuário confirma (`POST /supplements/{id}/intake`), o que
combina com a ideia de autonomia assistida do Vortex. Notificações push reais ficam para uma próxima etapa.

### Sobre a calculadora

Devolve faixas de **referência** por peso corporal (creatina, cafeína, proteína) e sempre
inclui um aviso para consultar médico ou nutricionista. Não é prescrição.
Os valores estão em `app/calculator.py`; confira e ajuste conforme suas fontes.

## Deploy (backend no Render + banco no Neon)

O plano gratuito do Render derruba o serviço após 15 minutos parado (a primeira requisição demora
cerca de 1 minuto), apaga arquivos locais a cada reinício (**por isso não use SQLite em produção**)
e o PostgreSQL gratuito do próprio Render expira 30 dias após a criação. Por isso o banco fica
num serviço à parte (exemplo: Neon ou Supabase; confira os termos atuais do plano gratuito).

1. Crie um banco PostgreSQL gratuito (Neon/Supabase) e copie a *connection string*.
2. No Render: **New, Blueprint**, aponte para este repositório (ele lê o `render.yaml`).
   Ou crie um *Web Service* manual:
   - Build: `pip install -r requirements.txt`
   - Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Health check: `/health`
3. Preencha as variáveis: `DATABASE_URL` (a string do passo 1), `CORS_ORIGINS` (URL do frontend,
   ex.: `https://vortex.vercel.app`) e `SECRET_KEY` (o Blueprint gera uma automaticamente).
4. Abra `https://SEU-SERVICO.onrender.com/docs` para testar.

## Próximos passos

- Migrações com Alembic (hoje as tabelas são criadas na subida do app)
- Rate limit no login
- Etapa 2: endpoint da Lyra (chave da API só no servidor)
