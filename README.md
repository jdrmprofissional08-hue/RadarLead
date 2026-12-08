<!-- DOCUMENTACAO_MUNICIPAL_RADARLEAD -->

## Modo atual de demonstração — Top 5 municipal

O RadarLead utiliza classificação heurística por CNAE, porte e município para recomendar até cinco empresas reais importadas da Receita Federal.

Este é o fluxo principal da demonstração local. O KNN e a geolocalização permanecem como componentes alternativos ou históricos do projeto.

Documentação atualizada:

- [Arquitetura e funcionamento](docs/MODO_MUNICIPAL_ATUAL.md)
- [Plano de testes](docs/testes/VALIDACAO_MODO_MUNICIPAL.md)
- [Roteiro de apresentação](docs/apresentacao/DEMONSTRACAO_TOP5.md)

---

<!-- RADARLEAD_README_ATUAL_2026 -->
## Funcionamento atual do RadarLead

O RadarLead utiliza dados reais de CNPJ importados da Receita Federal para um banco SQLite local.

A demonstracao principal utiliza classificacao heuristica por CNAE, porte e municipio IBGE, com pesos configuraveis.

| Componente | Implementacao atual |
|---|---|
| Frontend | React e Vite |
| API | Flask |
| Dados empresariais | SQLite da Receita Federal |
| Perfis e historico | SQLite operacional |
| Classificacao | Heuristica ponderada |
| Resultados | Top 5 empresas |
| Localizacao | Municipio IBGE, sem GPS |
| KNN | Implementacao alternativa |
| MySQL e PostgreSQL | Persistencia alternativa |

### Pontuacao

Score = peso_CNAE*C + peso_porte*P + peso_municipio*M

Os pesos padrao sao 50, 25 e 25. Empates sao resolvidos por CNAE principal, ordem dos CNAEs, capital social cadastrado e CNPJ.

A pontuacao indica compatibilidade cadastral, nao probabilidade de conversao.

### Inicializacao

Configure RADARLEAD_SQLITE_PATH e RADARLEAD_RECEITA_SQLITE_PATH conforme GUIA_SQLITE.md.
Defina RADARLEAD_LOCALIZACAO=municipio e RADARLEAD_MODELO=conteudo.

Backend: python -m src.api

Frontend: npm.cmd --prefix frontend run dev

### Documentacao complementar

- [SQLite](GUIA_SQLITE.md)
- [KNN e classificacao](GUIA_RECEITA_KNN.md)
- [Contrato da API](docs/contrato_api.md)
- [MySQL](docs/banco_mysql.md)

As secoes seguintes descrevem a arquitetura completa, incluindo componentes e modos alternativos.

---

# RadarLead

Sistema inteligente de prospecção comercial B2B desenvolvido na disciplina de **Programação Orientada a Objetos** do Bacharelado em Inteligência Artificial da **Universidade Federal de Catalão (UFCAT)**, sob orientação do Prof. Dr. Márcio de Souza Dias.

O **RadarLead** identifica empresas potencialmente interessadas nos produtos ou serviços de uma empresa usuária, combinando dados cadastrais da Receita Federal / BrasilAPI, normalização rigorosa, filtros de elegibilidade cadastral e geográfica, persistência polimórfica (Memória, JSON, MySQL e PostgreSQL) e algoritmos de recomendação em Python (Conteúdo, **KNN próprio em Python puro** e Híbrido).

---

## Sumário

1. [Objetivo e Problema Resolvido](#1-objetivo-e-problema-resolvido)
2. [Integrantes e Contribuições](#2-integrantes-e-contribuições)
3. [Tecnologias Utilizadas](#3-tecnologias-utilizadas)
4. [Arquitetura e Estrutura de Diretórios](#4-arquitetura-e-estrutura-de-diretórios)
5. [Modelagem Orientada a Objetos](#5-modelagem-orientada-a-objetos)
6. [Machine Learning e Recomendação](#6-machine-learning-e-recomendação)
7. [Integrações, Normalização e Concorrência](#7-integrações-normalização-e-concorrência)
8. [Persistência e Banco de Dados](#8-persistência-e-banco-de-dados)
9. [Instalação e Execução (Windows / PowerShell)](#9-instalação-e-execução-windows--powershell)
10. [Testes Automatizados](#10-testes-automatizados)
11. [Exemplo Completo de Prospecção](#11-exemplo-completo-de-prospecção)
12. [Erros Comuns, Limitações e Documentação Complementar](#12-erros-comuns-limitações-e-documentação-complementar)

---

## 1. Objetivo e Problema Resolvido

Empresas B2B frequentemente perdem tempo prospectando contatos frios sem aderência ao seu produto, fora da área de atendimento ou com situação cadastral inativa. O RadarLead resolve esse problema oferecendo:

- **Público-alvo:** pequenas e médias empresas, consultorias e equipes comerciais que buscam leads B2B qualificados por segmento (CNAE), porte e proximidade geográfica.
- **Solução:** dado um perfil de cliente ideal (CNAEs desejados, porte, município-alvo e pesos configuráveis), o sistema filtra empresas elegíveis e ranqueia leads de 0 a 100 com justificativas explicáveis.

---

## 2. Integrantes e Contribuições

| Integrante | Matrícula | Área | Responsabilidades |
|---|---|---|---|
| **José Daniel Rodrigues de Melo** | 202600420 | Machine Learning | `ClassificadorPorConteudo`, `RecomendadorKNN` (Python puro), `RecomendadorHibrido`, `FiltroElegibilidade`, `RecomendadorComFiltro` |
| **Mateus Mendes da Paz** | 202600424 | Backend e Banco | Domínio POO, encapsulamento, repositórios (`Memoria`, `Json`, `MySQL`, `Postgres`), gerenciadores de contexto, serviços e API Flask |
| **Mouhamed Jamal Jomaa** | 202600430 | Integrações | `ClienteBrasilAPI` (HTTP + `ThreadPoolExecutor`/`Lock`), `Normalizador`, `ServicoConsultaEmpresa`, `ServicoImportacaoEmpresas` |
| **Eduardo Pereira Silva** | 202601009 | Frontend | Interface React + Vite, cadastros, pesquisa de CNAE/município, pesos, origem geográfica, resultados e histórico |

---

## 3. Tecnologias Utilizadas

- **Backend:** Python 3.10+ (validado em Python 3.14.7), Flask 3.x, `urllib.request`, `concurrent.futures`, `threading`, `unittest`.
- **Machine Learning:** Python puro (`math`, `RecomendadorKNN`, `ClassificadorPorConteudo`, `RecomendadorHibrido` — sem dependência de `numpy` ou `scikit-learn`).
- **Frontend:** React, Vite, JavaScript, Vitest + Testing Library.
- **Banco de Dados:** MySQL 8.0.19+ (`PyMySQL`), PostgreSQL (`psycopg2-binary`), persistência em memória e JSON.

---

## 4. Arquitetura e Estrutura de Diretórios

O sistema segue arquitetura em camadas com baixo acoplamento via abstrações (`EntidadeDominio`, `Recomendador`, `Repositorio`):

```text
RadarLead/
├── main.py                              # Demonstração rápida via CLI
├── requirements.txt                     # Dependências Python (Flask, PyMySQL, psycopg2-binary)
├── docs/
│   ├── contrato_api.md                  # Contrato HTTP v1.1 da API
│   ├── banco_mysql.md                   # Guia de configuração e importação MySQL
│   ├── RELATORIO_FINAL_DE_VALIDACAO.md  # Evidências de validação final
│   ├── uml/                             # Diagramas UML inicial e finais (.mmd)
│   ├── testes/                          # Evidências detalhadas das suítes de teste
│   └── apresentacao/                    # Roteiro de defesa oral (12–15 min)
├── sql/                                 # Scripts DDL/DML MySQL e PostgreSQL
├── src/
│   ├── excecoes.py                      # Hierarquia RadarLeadError
│   ├── dominio/                         # Entidades, objetos de valor e validações
│   ├── Recomendadores/                  # Estratégias de ML e filtro de elegibilidade
│   ├── integracoes/                     # BrasilAPI, normalizador e importação paralela
│   ├── persistencia/                    # Repositórios e gerenciadores de conexão
│   ├── servicos/                        # Casos de uso (ServicoPerfil, ServicoProspeccao)
│   └── api/                             # Servidor Flask, dados_exemplo e adaptador de pipeline
├── tests/                               # Suíte unittest Python (589 testes)
└── frontend/                            # Aplicação React + Vite + Vitest (248 testes)
```

---

## 5. Modelagem Orientada a Objetos

### Hierarquia de Domínio (`src/dominio/`)

- **Classes abstratas:** `EntidadeDominio` (contrato `to_dict()`, `identidade`, `resumo()`, `__str__()`) e `EntidadePersistida` (gerencia `id` e `foi_salva`).
- **8 classes concretas de domínio:**
  1. `Empresa` — empresa prospectada (identidade = CNPJ, dados cadastrais da Receita, propriedade `localizacao`).
  2. `EmpresaUsuaria` — empresa que utiliza o sistema (validação de dígitos verificadores de CNPJ e e-mail).
  3. `Produto` — produto/serviço ofertado pela empresa usuária.
  4. `Perfil` — critérios de cliente ideal, com `atualizar_pesos()` e propriedade `pesos`.
  5. `Lead` — empresa recomendada com `pontuacao` (0–100), `justificativas`, `StatusLead` e `__lt__` para ordenação.
  6. `Prospeccao` — registro de uma execução de busca, com `StatusProspeccao` e lista de `Lead`.
  7. `LocalizacaoGeografica` — objeto de valor para coordenadas (`latitude`, `longitude`), `origem` (`cep`, `municipio_centroide`, `informada`, `nao_informada`), `precisao` (`exata`, `aproximada_municipio`, `desconhecida`) e cálculo Haversine (`distancia_km_ate()`).
  8. `PesosClassificacao` — objeto de valor que garante pesos finitos de 0 a 100 (até 2 casas decimais) com soma exata igual a 100.

### Encapsulamento, Exceções e Gerenciadores de Contexto

- **Encapsulamento:** todas as classes de domínio validam mutações pós-construção via `__setattr__`. Alterar diretamente `perfil.peso_segmento = -1` ou `lead.pontuacao = 150` levanta `PerfilInvalidoError` / `DadosInvalidosError`, impedindo estados inválidos.
- **Exceções (`src/excecoes.py`):** hierarquia derivada de `RadarLeadError` (`DadosInvalidosError`, `RegistroNaoEncontradoError`, `DuplicadoError`, `RecomendadorError`, `PersistenciaError`, `ReferenciaInexistenteError`), sempre propagadas com `raise ... from erro`.
- **Gerenciadores de contexto:** `GerenciadorConexao` (PostgreSQL) e `GerenciadorConexaoMySQL` (MySQL) implementam `__enter__` e `__exit__`, realizando `commit()` ao sair sem erro e `rollback()` em caso de exceção.

---

## 6. Machine Learning e Recomendação

O pacote `src/Recomendadores/` implementa o padrão **Strategy** sobre a interface abstrata `Recomendador`:

- **`ClassificadorPorConteudo` (`classificador.py`):** avalia aderência direta de CNAE (principal ou secundários), porte e município IBGE contra o perfil, somando os pesos configurados (0 a 100).
- **`RecomendadorKNN` (`similaridade.py`):** implementação própria em **Python puro** (sem `sklearn`/`numpy`). Utiliza distância categórica ponderada (Hamming ponderada) sobre `(cnae_principal, porte, municipio_ibge)`:
  $$d(a, b) = w_{\text{cnae}}\mathbb{I}(a_{\text{cnae}} \neq b_{\text{cnae}}) + w_{\text{porte}}\mathbb{I}(a_{\text{porte}} \neq b_{\text{porte}}) + w_{\text{loc}}\mathbb{I}(a_{\text{ibge}} \neq b_{\text{ibge}})$$
  Seleciona os $K$ vizinhos históricos mais próximos (excluindo o próprio CNPJ candidato), desempata deterministicamente por `(distancia, cnpj)` e pontua pela taxa de conversão dos vizinhos ($0$ a $100$).
- **`RecomendadorHibrido` (`hibrido.py`):** combina a pontuação por conteúdo ($\alpha = \text{peso\_conteudo}$, padrão 0,7) e a pontuação KNN ($1 - \alpha = 0,3$). Quando não há histórico de conversões, utiliza integralmente a pontuação por conteúdo e registra a justificativa.
- **`FiltroElegibilidade` e `RecomendadorComFiltro`:** exigem situação cadastral ativa (`2`), CNAE compatível (principal ou secundário), CEP válido, coordenadas válidas e distância Haversine dentro do raio máximo (`<= 350 km`).

---

## 7. Integrações, Normalização e Concorrência

- **`ClienteBrasilAPI` (`src/integracoes/brasilapi.py`):** consulta `/cnpj/v1/{cnpj}` e `/cep/v2/{cep}`. O método `consultar_cnpjs()` usa `ThreadPoolExecutor` com `Lock` para sincronizar a coleta de resultados preservando a ordem original da lista, mesmo em falhas parciais.
- **`Normalizador` (`src/integracoes/normalizador.py`):** converte respostas da BrasilAPI para o formato padrão do domínio.
- **`ServicoConsultaEmpresa` e `ServicoImportacaoEmpresas` (Padrão Adapter):** integram consulta de CNPJ + CEP e registram explicitamente `origem_localizacao` e `precisao_localizacao` (suportando provedor opcional de centróide municipal sem jamais mascarar aproximações como coordenadas exatas).

---

## 8. Persistência e Banco de Dados

A interface abstrata `Repositorio` (`src/persistencia/repositorio.py`) possui quatro implementações intercambiáveis:

| Implementação | Classe | Uso |
|---|---|---|
| Memória | `RepositorioMemoria` | Testes rápidos e modo `--demo` |
| JSON | `RepositorioJson` (herda de `RepositorioMemoria`) | Persistência local atômica em arquivo |
| MySQL 8.0.19+ | `RepositorioMySQL` | Banco principal do projeto (15 tabelas, view, triggers) |
| PostgreSQL | `RepositorioPostgres` | Alternativa compatível com o esquema |

Consulte [`docs/banco_mysql.md`](docs/banco_mysql.md) para detalhes de configuração do MySQL e [`docs/contrato_api.md`](docs/contrato_api.md) para o contrato completo das rotas HTTP.

---

## 9. Instalação e Execução (Windows / PowerShell)

### Pré-requisitos
- **Python 3.10+** (validado em Python 3.14.7)
- **Node.js 20+** e **npm** (validado em Node v22.23.2 / npm 10.9.8)
- **MySQL 8.0.19+** *(opcional — dispensado no modo `--demo`)*

### Passo 1 — Clonar e configurar o ambiente Python

```powershell
git clone https://github.com/jdrmprofissional08-hue/RadarLead.git
cd RadarLead

# Criar e ativar o ambiente virtual
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Instalar dependências (Flask, PyMySQL, psycopg2-binary)
pip install -r requirements.txt
```

> Caso o PowerShell bloqueie a ativação do `.venv`, execute antes: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

### Passo 2 — Iniciar o Backend

**Opção A — Modo demonstração (sem banco de dados, ideal para testar rapidamente):**

```powershell
python -m src.api --demo
```

A API sobe em `http://127.0.0.1:8000` com 7 empresas fictícias carregadas em memória. Verifique em `http://127.0.0.1:8000/api/saude`.

**Opção B — Demonstração rápida via terminal (sem servidor HTTP):**

```powershell
python main.py
```

**Opção C — Com MySQL (persistência real):**

1. Importe o esquema completo no MySQL (`sql/mysql/radarlead_completo.sql`):
   ```powershell
   mysql -u root -p < sql/mysql/radarlead_completo.sql
   ```
2. Defina a variável de ambiente e inicie a API:
   ```powershell
   $env:RADARLEAD_MYSQL_URL = "mysql://USUARIO:SENHA@localhost:3306/radarlead"
   python -m src.api
   ```

> Nunca versione senhas ou arquivos `.env` com credenciais reais.

### Passo 3 — Iniciar o Frontend React (em outro terminal)

```powershell
cd frontend
npm ci
npm run dev
```

Acesse `http://localhost:5173` no navegador.

### Variáveis de Ambiente e Opções da API

| Variável / Opção | Padrão | Finalidade |
|---|---|---|
| `--demo` | desligado | Carrega 7 empresas fictícias em memória |
| `--host`, `--porta` | `127.0.0.1`, `8000` | Endereço e porta do servidor Flask |
| `RADARLEAD_MYSQL_URL` | vazio (memória) | URL de conexão MySQL (`mysql://user:pass@host:3306/radarlead`) |
| `RADARLEAD_EMPRESA_USUARIA_ID` | primeira do banco | ID da empresa usuária atual no modo MySQL |
| `RADARLEAD_CORS_ORIGENS` | `http://localhost:5173,http://127.0.0.1:5173` | Origens liberadas para o frontend (`*` libera todas) |
| `RADARLEAD_FORNECEDOR_LAT` / `_LON` | `-16.6799` / `-49.2550` | Coordenadas padrão de origem (Goiânia) |
| `RADARLEAD_RAIO_KM` | `350` | Raio máximo padrão da busca (até 350 km) |

### Principais Rotas HTTP

| Método e Rota | Descrição |
|---|---|
| `GET /api/saude` | Verifica se a API está ativa e o modo de operação |
| `GET` / `PUT /api/empresa-usuaria` | Consulta ou cadastra/atualiza a empresa usuária atual |
| `GET` / `POST /api/produtos` | Lista ou cadastra produtos da empresa usuária |
| `POST /api/prospeccoes` | Salva/atualiza o perfil, executa a prospecção e devolve os leads |
| `GET /api/prospeccoes` e `GET /api/prospeccoes/<id>` | Consulta histórico e detalhes de uma prospecção |
| `GET /api/perfis` | Lista os perfis salvos da empresa usuária |

---

## 10. Testes Automatizados

```powershell
# Suíte completa Python
python -m unittest discover -s tests -p "test*.py" -v

# Testes do gerador de coordenadas do frontend
python -m unittest discover -s frontend/tests -p "test_gerar_coordenadas.py" -v

# Testes React (Vitest) e build de produção
cd frontend
npm test -- --run
npm run build
```

Os testes de banco real (`testes_repositorio_mysql.py`, `testes_conexao_mysql.py`, `testes_repositorio_postgres.py`, `testes_conexao.py`) são executados somente quando `RADARLEAD_TEST_MYSQL_URL` ou `RADARLEAD_TEST_DSN` apontam para um servidor de **teste** isolado (`radarlead_teste`); sem essas variáveis, são pulados com segurança.

---

## 11. Exemplo Completo de Prospecção

Com a API rodando em `--demo`:

```powershell
$corpo = @{
  nome = "TI em Goiânia"
  cnaes_desejados = @("6204000")
  porte_desejado = 3
  municipio_alvo_ibge = "5208707"
  peso_cnae = 50
  peso_porte = 25
  peso_localizacao = 25
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/prospeccoes" `
  -Method Post -Body $corpo -ContentType "application/json; charset=utf-8"
```

---

## 12. Erros Comuns, Limitações e Documentação Complementar

- **Pesos não somam 100:** a API retorna HTTP `400` (`dados_invalidos`). Garanta que `peso_cnae + peso_porte + peso_localizacao = 100`.
- **Erro ao ativar `.venv` no PowerShell:** execute `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` e tente novamente.
- **Porta `8000` ocupada:** inicie a API em outra porta com `python -m src.api --demo --porta 8010`.
- **Banco indisponível (HTTP `503`):** verifique se o serviço MySQL está ativo e se `RADARLEAD_MYSQL_URL` está correta (ou use `--demo` para rodar sem banco).
- **Empresa sem coordenadas no CEP:** caso não haja centróide configurado, a empresa é descartada pelo `FiltroElegibilidade` (`Geolocalização indisponível ou inválida`), preservando a integridade do filtro geográfico.
- **Modo demonstração:** a API opera com uma única empresa usuária atual, sem autenticação multiusuário.
- **Documentação complementar:** [`docs/contrato_api.md`](docs/contrato_api.md), [`docs/banco_mysql.md`](docs/banco_mysql.md), [`docs/uml/README.md`](docs/uml/README.md), [`docs/testes/evidencias_testes.md`](docs/testes/evidencias_testes.md) e [`docs/apresentacao/roteiro_apresentacao.md`](docs/apresentacao/roteiro_apresentacao.md).
- **Declaração de assistência por IA:** este projeto contou com apoio de ferramentas de inteligência artificial para revisão arquitetural, consolidação de testes, documentação e diagramação, mantendo autoria e compreensão integral pelos quatro integrantes da equipe.
