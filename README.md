# CineRecomenda — Sistema de Recomendação de Filmes

Projeto acadêmico de sistema de recomendação construído com Python e FastAPI. A API permite cadastrar usuários e filmes, registrar avaliações e consultar recomendações personalizadas. O catálogo de demonstração já vem incluído, então a aplicação funciona sem baixar bases externas.

## Requisitos

- Python 3.10 ou superior
- Docker e Docker Compose (opcional, para execução em contêiner)

## Instalação e execução no Windows

Abra o PowerShell na pasta do projeto e execute:

```powershell
.\scripts\install.ps1
.\scripts\run.ps1
```

Se o PowerShell bloquear a execução dos scripts, permita a execução apenas para o comando de instalação e execução:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\install.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\run.ps1
```

## Instalação e execução no Linux/macOS

No terminal, na pasta do projeto:

```bash
./scripts/install.sh
./scripts/run.sh
```

Também é possível instalar e iniciar manualmente:

```bash
python -m venv .venv
# Linux/macOS:
source .venv/bin/activate
# Windows PowerShell:
# .venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

A API fica disponível em <http://localhost:8000>. O Swagger interativo é gerado automaticamente em <http://localhost:8000/docs>, e a especificação OpenAPI em <http://localhost:8000/openapi.json>. O banco SQLite é criado em `data/recommendations.db` na primeira execução. Para escolher outro caminho, configure `DATABASE_PATH` antes de iniciar a API.

## Executar com Docker

```bash
docker compose up --build
```

A API fica em <http://localhost:8000>. O volume nomeado `recommendation-data` persiste o banco mesmo após reiniciar o contêiner. Para encerrar, execute `docker compose down`.

## Modelo de recomendação

O CineRecomenda combina filtragem baseada em conteúdo com popularidade, uma estratégia híbrida simples que funciona mesmo para usuários novos:

1. Cada filme é representado por título, gêneros e descrição. Os textos são normalizados (inclusive acentos) e transformados em vetores TF-IDF, que dão maior peso a termos informativos do catálogo.
2. O perfil do usuário é calculado a partir desses vetores. Avaliações acima de 3 fortalecem características do filme; avaliações abaixo de 3 as reduzem. As preferências declaradas também contribuem para o perfil.
3. A similaridade do cosseno mede a compatibilidade entre o perfil e cada filme ainda não avaliado. A pontuação final combina 75% de compatibilidade de conteúdo, 15% de nota média e 10% de popularidade normalizada.
4. Os filmes avaliados são excluídos das sugestões. Para usuários sem avaliações ou preferências, nota e popularidade fornecem recomendações iniciais.

O catálogo inicial é uma amostra fixa de filmes para demonstração e testes; ele não representa uma avaliação científica do algoritmo. Os dados enviados pelos endpoints são persistidos localmente em SQLite.

## Endpoints principais

| Método | Rota | Descrição |
| --- | --- | --- |
| `GET` | `/health` | Verifica se a API está ativa. |
| `GET` | `/items` | Lista o catálogo de filmes. |
| `POST` | `/items` | Adiciona um filme ao catálogo. |
| `POST` | `/users` | Cadastra um usuário. |
| `GET` | `/users/{user_id}` | Consulta os dados e as preferências do usuário. |
| `PUT` | `/users/{user_id}/preferences` | Atualiza as preferências de gêneros/temas. |
| `POST` | `/users/{user_id}/ratings` | Registra ou altera uma avaliação de 0,5 a 5. |
| `GET` | `/recommendations/{user_id}?limit=10` | Retorna até 50 recomendações ordenadas por pontuação. |

### Exemplo rápido com `curl`

```bash
curl -X POST http://localhost:8000/users \
  -H 'Content-Type: application/json' \
  -d '{"id":"ana","name":"Ana"}'

curl -X POST http://localhost:8000/users/ana/ratings \
  -H 'Content-Type: application/json' \
  -d '{"item_id":"filme-001","rating":5}'

curl -X PUT http://localhost:8000/users/ana/preferences \
  -H 'Content-Type: application/json' \
  -d '{"preferences":["fantasia","animacao"]}'

curl 'http://localhost:8000/recommendations/ana?limit=5'
```

Para criar um filme, envie `id`, `title`, uma lista `genres`, `description`, `year`, `average_rating` (0 a 5) e `popularity` (0 a 1) para `POST /items`. Os esquemas completos e exemplos também estão disponíveis no Swagger.

## Testes

Com as dependências instaladas, execute:

```bash
python -m pytest -q
```

Os testes unitários verificam normalização de texto, exclusão de filmes avaliados e ordenação por similaridade. Os testes de integração cobrem o fluxo de cadastro, avaliação e recomendação, atualização de preferências, inclusão de itens, validação de dados e respostas para recursos inexistentes. Cada teste de integração usa um banco temporário separado.

## Estrutura

```text
app/
  catalog.py           # Catálogo demonstrativo
  database.py          # Persistência SQLite
  main.py              # Rotas FastAPI e inicialização
  recommender.py       # TF-IDF, similaridade e pontuação híbrida
  schemas.py            # Esquemas de validação e resposta
tests/
  test_api.py           # Testes de integração dos endpoints
  test_recommender.py   # Testes unitários do algoritmo
scripts/
  install.ps1           # Instalação no Windows
  run.ps1               # Execução no Windows
  install.sh            # Instalação no Linux/macOS
  run.sh                # Execução no Linux/macOS
Dockerfile
docker-compose.yml
requirements.txt
```
