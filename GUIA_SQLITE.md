# RadarLead — Banco de Dados SQLite

## 1. Visão geral

O RadarLead utiliza SQLite como solução de persistência local
para a demonstração de prospecção comercial.

O sistema integra dados empresariais da Receita Federal,
perfis de prospecção e um algoritmo de classificação por
CNAE, porte empresarial e município.

## 2. Organização dos bancos

O projeto utiliza dois arquivos SQLite independentes.

### Base empresarial

`dados_local/receita_real.sqlite3`

Armazena dados de empresas importados da Receita Federal.

Principais tabelas:

- empresa_receita
- empresa_receita_cnae
- receita_metadados
- receita_cep_cache

Os registros incluem CNPJ, razão social, CNAE principal,
CNAEs secundários, porte, município e situação cadastral.

### Base operacional

`dados_local/radarlead_perfis_reais.sqlite3`

Armazena informações operacionais, incluindo:

- Perfis comerciais
- Dados de empresas usuárias
- Produtos e serviços
- Histórico de prospecções
- Leads recomendados

Os dois bancos são mantidos localmente e não são incluídos
no repositório Git.

## 3. Importação dos dados

Os registros empresariais são obtidos dos dados abertos
do Cadastro Nacional da Pessoa Jurídica da Receita Federal.

O módulo responsável pela importação está em:

`scripts/receita_importar.py`

A importação processa os dados empresariais,
aplica filtros e armazena os registros selecionados no SQLite.

A atualização dos dados depende da competência dos arquivos
oficiais utilizados.

## 4. Consulta e classificação

A prospecção utiliza os seguintes critérios:

- CNAE principal ou secundário compatível
- Porte empresarial desejado
- Município-alvo identificado pelo código IBGE

Os pesos padrão são:

| Critério | Pontuação |
|---|---:|
| CNAE | 50 |
| Porte | 25 |
| Município | 25 |
| Total | 100 |

Os pesos podem ser personalizados, respeitando o total de 100.

Empresas do mesmo município recebem a pontuação integral
do critério municipal.

O modo principal de demonstração não utiliza geolocalização,
distância ou consulta de coordenadas por CEP.

## 5. Ranking comercial

O recomendador organiza as empresas por compatibilidade.

Em caso de empate, considera:

1. CNAE principal antes do secundário.
2. Ordem dos CNAEs selecionados.
3. Presença e valor do capital social declarado.
4. CNPJ como critério final de desempate.

O sistema apresenta até cinco empresas por prospecção.

A pontuação mede compatibilidade cadastral e não
probabilidade de conversão comercial.

## 6. Inicialização do backend

No PowerShell, a partir da raiz do projeto:

    Remove-Item Env:RADARLEAD_MYSQL_URL -ErrorAction SilentlyContinue

    $env:RADARLEAD_SQLITE_PATH = "dados_local/radarlead_perfis_reais.sqlite3"
    $env:RADARLEAD_RECEITA_SQLITE_PATH = "dados_local/receita_real.sqlite3"
    $env:RADARLEAD_LOCALIZACAO = "municipio"
    $env:RADARLEAD_MODELO = "conteudo"
    $env:RADARLEAD_CEP_V2_POR_BUSCA = "0"

    python -m src.api

O backend é disponibilizado normalmente na porta 8000.

## 7. Inicialização do frontend

Em outro terminal:

    cd frontend
    npm.cmd ci
    npm.cmd run dev

O endereço local é informado pelo Vite.

## 8. Testes

Na raiz do projeto:

    python -m compileall -q src scripts tests

    python -m unittest discover -s tests -p "testes_repositorio_sqlite.py" -v

    python -m unittest discover -s tests -p "testes_receita_importacao.py" -v

    python -m unittest discover -s tests -p "testes_segmentos_principais.py" -v

Para verificar a compilação do frontend:

    npm.cmd --prefix frontend run build

## 9. Integração com Programação Orientada a Objetos

O backend utiliza classes e interfaces responsáveis
pela separação das regras de negócio e persistência.

Arquivos principais:

- src/persistencia/repositorio.py
- src/persistencia/repositorio_sqlite.py
- src/persistencia/repositorio_sqlite_receita.py
- src/servicos/servico_prospeccao.py
- src/Recomendadores/recomendador_municipal.py
- src/dominio/empresa.py
- src/dominio/perfil.py
- src/dominio/lead.py

A arquitetura permite utilizar diferentes implementações
de persistência sem alterar toda a lógica de negócio.

## 10. MySQL e PostgreSQL

O projeto também possui implementações de persistência
com MySQL e PostgreSQL.

O MySQL permanece disponível para a disciplina de
Sistemas de Banco de Dados e sua documentação específica
está em `docs/banco_mysql.md`.

O SQLite é utilizado na demonstração local atual.

## 11. Limitações

- Os cadastros podem estar desatualizados.
- A base local depende dos dados importados.
- O ranking considera o conjunto de candidatas consultado.
- Capital social não representa faturamento.
- A pontuação não estima a probabilidade de contratação.
- O modo atual é uma heurística baseada em regras.
- O KNN não participa da classificação municipal apresentada.

## 12. Documentação complementar

- docs/MODO_MUNICIPAL_ATUAL.md
- docs/testes/VALIDACAO_MODO_MUNICIPAL.md
- docs/apresentacao/DEMONSTRACAO_TOP5.md
- docs/contrato_api.md
- docs/banco_mysql.md
