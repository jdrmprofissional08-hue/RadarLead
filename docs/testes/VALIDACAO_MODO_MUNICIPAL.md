# RadarLead — Plano de Testes e Validação

## 1. Objetivo

Verificar o funcionamento do sistema no modo municipal, desde a consulta ao SQLite até a apresentação das cinco empresas recomendadas.

Este documento define o plano de testes. Ele não declara resultados como aprovados antes da execução.

## 2. Compilação Python

Na raiz:

    python -m compileall -q src scripts tests

Resultado esperado:

Nenhum erro de sintaxe Python.

## 3. Testes automatizados

Executar:

    python -m unittest discover -s tests -p "testes_repositorio_sqlite.py" -v

    python -m unittest discover -s tests -p "testes_receita_importacao.py" -v

    python -m unittest discover -s tests -p "testes_segmentos_principais.py" -v

Os testes devem finalizar sem falhas.

## 4. Frontend

Dentro da pasta frontend:

    npm.cmd run build

Resultado esperado:

Compilação concluída sem erros.

## 5. API

Iniciar backend:

    python -m src.api

Testar saúde:

    Invoke-RestMethod http://127.0.0.1:8000/api/saude

A resposta deve indicar que a API está funcionando.

## 6. Teste do modo municipal

Configuração:

- RADARLEAD_LOCALIZACAO=municipio
- RADARLEAD_MODELO=conteudo

Resultados esperados:

- A busca não exige coordenadas.
- A fonte utiliza empresas do SQLite.
- Apenas empresas com CNAE compatível entram na classificação.
- A resposta contém até cinco empresas.
- A pontuação fica entre 0 e 100.
- Empresas com o mesmo município recebem o peso municipal integral.
- CNPJs não são duplicados.

## 7. Cenário Frutaria

Perfil:

Nome: Frutaria Teste
CNAEs: 5611201 e 5611203
Município: Goiânia ou Catalão
Porte: Microempresa ou EPP
Pesos: 50 / 25 / 25

Verificar restaurantes e lanchonetes.

## 8. Cenário Marketing

Perfil com clientes potenciais do comércio e serviços.

Exemplos de CNAEs:

- 4511101
- 4530703
- 9313100

Verificar se a atividade principal ou secundária explica a inclusão da empresa.

## 9. Cenário Tecnologia da Informação

Perfil de clientes potenciais para soluções tecnológicas.

Exemplos:

- 6110803
- 2621300
- 4652400

A existência do CNAE compatível não comprova intenção de comprar serviços de TI.

## 10. Validação visual

Conferir:

- Textos em português sem caracteres quebrados.
- Seleção de CNAEs.
- Seleção de porte.
- Seleção de município.
- Configurações de pesos.
- Indicadores de carregamento.
- Top 5 com CNPJ formatado.
- Cartões sem sobreposição.
- Justificativas recolhíveis.
- Tratamento de erros sem tela branca.

## 11. Validação cadastral

Comparar amostras dos CNPJs apresentados com fontes cadastrais atualizadas.

Conferir:

- Razão social
- Município
- CNAE principal
- Porte
- Situação cadastral
- Competência da base de origem

Registrar divergências e evitar tratar cadastros desatualizados como informações atuais.

## 12. Registro de evidências

Para cada execução, registrar:

- Data e horário
- Branch e commit
- Ambiente
- Comando executado
- Resultado obtido
- Eventuais erros
- Captura ou log quando necessário

Os testes só devem ser registrados como aprovados após sua execução real.
