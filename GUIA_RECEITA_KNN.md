# RadarLead — Classificação e KNN

## Objetivo

O RadarLead recomenda empresas com base em critérios comerciais definidos pelo usuário. O projeto contém classificadores por conteúdo, KNN e recomendação híbrida.

A demonstração atual utiliza uma heurística ponderada por CNAE, porte e município.

## Classificação municipal

O modo municipal é ativado por `RADARLEAD_LOCALIZACAO=municipio`.

A pontuação utiliza a fórmula:

Score = peso_CNAE*C + peso_porte*P + peso_municipio*M

C, P e M assumem valores 0 ou 1 conforme a correspondência.

Pesos padrão: CNAE 50, porte 25 e município 25.

A correspondência de CNAE pode ser principal ou secundária. Empresas do mesmo município recebem o peso municipal integral.

## Ordenação

Empresas empatadas são ordenadas por:

1. CNAE principal antes do secundário.
2. Ordem dos CNAEs desejados.
3. Presença e valor do capital social.
4. CNPJ.

O sistema retorna até cinco empresas do conjunto pré-selecionado.

## KNN

KNN significa K-Nearest Neighbors (K vizinhos mais próximos).

O algoritmo utiliza distância ou similaridade entre exemplos para identificar vizinhos relevantes.

O projeto contém implementações de KNN e recomendação híbrida, mas elas não são executadas no fluxo municipal atual.

Para classificação supervisionada de conversões, são necessários históricos comerciais rotulados.

A Receita Federal fornece dados cadastrais, não resultados de vendas.

## Código principal

- `src/Recomendadores/classificador.py`
- `src/Recomendadores/recomendador_municipal.py`
- `src/Recomendadores/hibrido.py`
- `src/api/recomendador_treinado.py`
- `src/servicos/servico_prospeccao.py`

## Integração com SQLite

Os dados reais são consultados em `dados_local/receita_real.sqlite3`.

Os perfis e o histórico são persistidos em `dados_local/radarlead_perfis_reais.sqlite3`.

A importação da Receita utiliza `scripts/receita_importar.py`.

## Execução

Na raiz do projeto, configure:

    $env:RADARLEAD_LOCALIZACAO = "municipio"
    $env:RADARLEAD_MODELO = "conteudo"

Configure também os caminhos SQLite conforme `GUIA_SQLITE.md`.

## Limitações

- A nota indica compatibilidade cadastral.
- Empresas podem obter a mesma pontuação.
- O capital social não representa faturamento.
- A classificação não prevê probabilidade de compra.
- O modo municipal não utiliza geolocalização nem KNN treinado.
