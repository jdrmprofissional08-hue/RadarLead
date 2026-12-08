# RadarLead — Demonstração Acadêmica Top 5

## 1. Objetivo

Demonstrar como o RadarLead identifica clientes comerciais potenciais com base em dados empresariais da Receita Federal e critérios definidos pelo usuário.

## 2. Introdução

Apresentar o problema da prospecção comercial:

Encontrar empresas com perfis compatíveis exige consultar cadastros, identificar atividades econômicas e organizar os possíveis clientes.

O RadarLead automatiza parte desse trabalho.

## 3. Tecnologias

- Python
- Flask
- React
- SQLite
- MySQL como alternativa acadêmica
- Git e GitHub

## 4. Origem dos dados

Explicar que o banco SQLite contém registros empresariais importados dos dados abertos da Receita Federal.

A base possui empresas reais, mas pode refletir uma competência anterior à data da apresentação.

## 5. Frontend

Demonstrar:

1. Empresa fictícia opcional.
2. Nome do perfil.
3. CNAEs desejados.
4. Porte empresarial.
5. Município-alvo.
6. Prioridade dos critérios.
7. Botão Buscar empresas.

## 6. Backend

Explicar o recebimento da requisição pela API Flask.

A API faz a integração entre o frontend, o serviço de prospecção, o banco de dados e o recomendador.

## 7. Banco de dados

Apresentar:

- Tabela de empresas.
- Relação entre CNPJ e CNAEs secundários.
- Índices para consulta.
- Separação entre base empresarial e base de perfis.
- Persistência do histórico de prospecções.

## 8. Algoritmo

Explicar a fórmula:

Score = 50*CNAE + 25*Porte + 25*Municipio

Cada critério recebe valor 0 ou 1.

Os pesos podem ser ajustados pelo usuário.

A empresa da mesma cidade recebe todos os pontos do critério municipal.

## 9. Desempate

Explicar que várias empresas podem alcançar 100 pontos.

A ordenação adicional considera:

1. CNAE principal versus secundário.
2. Ordem das atividades escolhidas.
3. Capital social declarado.
4. CNPJ.

Isso organiza o contato, mas não prevê conversão comercial.

## 10. Top 5

Executar a busca.

Exibir os cinco CNPJs priorizados.

Abrir as justificativas.

Mostrar por que cada empresa foi considerada compatível.

## 11. Programação Orientada a Objetos

Durante a apresentação, apontar exemplos de:

- Classes
- Objetos
- Herança
- Polimorfismo
- Encapsulamento
- Interfaces abstratas
- Tratamento de exceções
- Composição de serviços

## 12. Machine Learning

Explicar de forma correta:

O código do projeto possui componentes KNN e híbridos.

O modo municipal demonstrado utiliza heurística de pontuação ponderada.

O algoritmo não foi treinado para prever probabilidade de compra.

## 13. Limitações

- Dados empresariais podem estar desatualizados.
- O sistema não conhece o interesse comercial real.
- O Top 5 vem do conjunto de candidatas analisado.
- Os critérios de recomendação são explícitos e auditáveis.

## 14. Conclusão

O RadarLead demonstra a integração de POO, Banco de Dados, APIs e uma interface web para resolver um problema prático de prospecção comercial.

Seu diferencial acadêmico é transformar registros empresariais em recomendações transparentes e reproduzíveis.
