# Evidências dos Testes Automatizados — RadarLead

Este documento registra os resultados reais observados após as alterações finais da base de código.

## 1. Suíte Python (`unittest`)

Comando executado (ambiente virtual Python 3.14.7):

```powershell
python -m unittest discover -s tests -p "test*.py"
```

- **Resultado:** `Ran 589 tests in 45.165s — OK (skipped=205)`
- **Testes aprovados:** **384** testes executados e aprovados, cobrindo:
  - Domínio, encapsulamento, objetos de valor e polimorfismo (`tests/testes_dominio.py`: 64 testes).
  - Recomendador por conteúdo, KNN próprio em Python puro, recomendador híbrido, filtro de elegibilidade e pipeline (`tests/testes_knn.py`, `testes_hibrido.py`, `testes_recomendador.py`, `testes_pipeline.py`, `testes_filtro_elegibilidade.py`, `test_integracao_pipeline.py`: 54 testes).
  - Integração BrasilAPI com `Barrier` e threads, normalizador, serviço de consulta com origem/precisão geográfica e importação (`tests/test_brasilapi.py`, `test_normalizador.py`, `test_servico_empresa.py`, `test_servico_importacao.py`, `test_integracao_api.py`: 59 testes).
  - API Flask, serviços e repositórios em memória/JSON (`tests/testes_api.py`, `testes_servicos.py`, `testes_repositorio.py`, `testes_repositorio_json.py`: 172 executados, 51 pulados de MySQL/Postgres).

### Motivo dos 205 testes ignorados (`skipped=205`)

Todos os 205 casos ignorados pertencem às suítes de integração real com banco de dados:
- `tests/testes_conexao_mysql.py`, `tests/testes_repositorio_mysql.py` e classes MySQL em `tests/testes_repositorio.py`: exigem `RADARLEAD_TEST_MYSQL_URL` apontando para um servidor MySQL de teste isolado (`radarlead_teste`).
- `tests/testes_conexao.py`, `tests/testes_repositorio_postgres.py` e classes Postgres em `tests/testes_repositorio.py`: exigem `RADARLEAD_TEST_DSN` apontando para um PostgreSQL de teste isolado (`radarlead_teste`).

Sem essas variáveis configuradas, os testes são pulados automaticamente para proteger bancos de produção/compartilhados.

## 2. Testes do Gerador de Coordenadas (`frontend/tests`)

```powershell
python -m unittest discover -s frontend/tests -p "test_gerar_coordenadas.py" -v
```

- **Resultado:** `Ran 7 tests in 0.014s — OK`

## 3. Suíte React (`Vitest`) e Build (`Vite`)

```powershell
cd frontend
npm test -- --run
npm run build
```

- **Vitest:** `Test Files 15 passed (15) | Tests 248 passed (248)` em `15.42s`.
- **Vite Build:** `dist/assets/index-CE7IwLsm.js` gerado com sucesso em `898ms`.

## 4. Validação Ponta a Ponta da API (`--demo`)

Com `python -m src.api --demo --porta 8019`:
- `GET /api/saude` -> `{"status":"ok","modo":"demonstracao","empresa_usuaria_cadastrada":false}`
- `PUT /api/empresa-usuaria` -> `id=1`
- `POST /api/produtos` -> `id=1`
- `POST /api/prospeccoes` -> `total_empresas_avaliadas=7`, `total_leads=3` (`100`, `75`, `50` pontos; distâncias `1.3km`, `3.71km`, `215.99km`).
- `GET /api/perfis` e `GET /api/prospeccoes` -> `count=1` em ambos.
