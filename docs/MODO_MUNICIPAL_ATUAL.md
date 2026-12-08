# RadarLead — Documentação do Sistema Atual

Atualização: dezembro de 2026.

## 1. Apresentação do projeto

O RadarLead é um sistema acadêmico de prospecção comercial desenvolvido em Python, Flask, React e bancos de dados relacionais.

Seu objetivo é identificar empresas que apresentem compatibilidade com um perfil comercial definido pelo usuário.

O projeto utiliza conceitos de Programação Orientada a Objetos, Sistemas de Banco de Dados, integração por API e algoritmos de classificação.

## 2. Tecnologias utilizadas

| Tecnologia | Aplicação |
|---|---|
| Python | Backend, serviços e classificação |
| Flask | API HTTP |
| React | Interface |
| Vite | Ambiente de desenvolvimento do frontend |
| SQLite | Banco local de perfis e empresas reais |
| MySQL | Implementação alternativa e banco da disciplina de SBD |
| Git/GitHub | Versionamento e colaboração |

## 3. Arquitetura

O funcionamento principal segue estas etapas:

1. O usuário define o perfil comercial no frontend.
2. O React envia os critérios para a API Flask.
3. A API valida os dados e aciona o serviço de prospecção.
4. O repositório SQLite consulta as empresas importadas da Receita Federal.
5. O classificador calcula a compatibilidade.
6. As empresas são ordenadas por pontuação e desempates.
7. Os cinco melhores resultados são devolvidos à interface.
8. A prospecção é persistida no histórico.

Fluxo:

Frontend React
    |
    v
API Flask
    |
    v
ServicoProspeccao
    |
    +-- RepositorioSQLiteReceita
    |       |
    |       +-- SQLite da Receita Federal
    |
    +-- RecomendadorTreinado
            |
            +-- Recomendador Municipal
                    |
                    +-- Top 5

## 4. Estrutura de bancos de dados

O modo de demonstração utiliza dois arquivos distintos.

### 4.1 Base empresarial

dados_local/receita_real.sqlite3

Contém empresas reais importadas dos dados abertos da Receita Federal.

Principais tabelas:

- empresa_receita
- empresa_receita_cnae
- receita_metadados
- receita_cep_cache

O modo municipal não depende do cache de geolocalização.

### 4.2 Base operacional

dados_local/radarlead_perfis_reais.sqlite3

Armazena os registros operacionais do sistema, incluindo perfis e histórico de prospecções.

Os arquivos SQLite locais não devem ser enviados ao GitHub.

## 5. Classificação municipal

O sistema utiliza atualmente uma heurística baseada em regras.

Os critérios são:

- Compatibilidade de CNAE
- Compatibilidade de porte
- Correspondência do município IBGE

Pesos padrão:

CNAE = 50
Porte = 25
Município = 25

Fórmula:

Score = 50*CNAE + 25*Porte + 25*Municipio

Cada critério assume valor 1 quando existe correspondência e 0 caso contrário.

Os pesos podem ser alterados no frontend, desde que somem 100.

A empresa recebe a pontuação integral do critério municipal quando seu código IBGE corresponde ao município-alvo.

Não é necessário consultar CEP, latitude, longitude ou distância.

O CNAE pode ser compatível pela atividade principal ou secundária.

## 6. Desempate

Quando empresas possuem a mesma pontuação, o recomendador municipal aplica critérios adicionais.

Ordem:

1. Maior pontuação de compatibilidade.
2. CNAE principal compatível antes de CNAE secundário.
3. Ordem dos CNAEs escolhidos no perfil.
4. Presença e valor do capital social declarado.
5. CNPJ como último desempate determinístico.

Capital social não representa faturamento ou intenção de compra.

A posição no ranking é uma prioridade heurística de contato, não uma estimativa da probabilidade de conversão.

## 7. Top 5

O algoritmo devolve no máximo cinco empresas.

A pré-seleção atual do serviço municipal consulta até 1.500 candidatas, conforme o limite configurado no código.

Portanto, o Top 5 representa os melhores resultados dentro da amostra analisada, não necessariamente de todas as empresas do Brasil.

Os resultados contêm:

- Razão social
- CNPJ
- CNAE principal
- Porte empresarial
- Município
- Pontuação
- Justificativas da classificação
- Critérios de desempate

## 8. Machine Learning

O projeto contém componentes de KNN e recomendação híbrida.

Entretanto, no modo municipal atual, o ranking apresentado é calculado por uma heurística de pontuação ponderada.

Não se deve afirmar que esse Top 5 é produzido por um KNN treinado ou que prevê conversão comercial.

Para previsão de conversão seriam necessários exemplos históricos reais e rotulados.

## 9. Programação Orientada a Objetos

O projeto utiliza:

- Classes de domínio
- Classes abstratas
- Herança
- Encapsulamento
- Polimorfismo
- Interfaces e contratos
- Tratamento de exceções
- Composição entre serviços
- Serialização de entidades

Exemplos:

src/dominio/empresa.py
src/dominio/perfil.py
src/dominio/lead.py
src/persistencia/repositorio.py
src/servicos/servico_prospeccao.py
src/api/recomendador_treinado.py

## 10. Executar o backend

No PowerShell, na raiz do RadarLead:

    Remove-Item Env:RADARLEAD_MYSQL_URL -ErrorAction SilentlyContinue
    Remove-Item Env:RADARLEAD_GEO_DEMO_MUNICIPIO -ErrorAction SilentlyContinue

    $env:RADARLEAD_SQLITE_PATH = "dados_local/radarlead_perfis_reais.sqlite3"
    $env:RADARLEAD_RECEITA_SQLITE_PATH = "dados_local/receita_real.sqlite3"
    $env:RADARLEAD_LOCALIZACAO = "municipio"
    $env:RADARLEAD_MODELO = "conteudo"
    $env:RADARLEAD_CEP_V2_POR_BUSCA = "0"

    python -m src.api

A API utiliza normalmente a porta 8000.

## 11. Executar o frontend

Em outro terminal:

    cd frontend
    npm.cmd ci
    npm.cmd run dev

Acesse o endereço fornecido pelo Vite.

Caso a porta do frontend mude, configure o CORS do backend para a nova origem.

## 12. Exemplo de requisição

Endpoint:

POST /api/prospeccoes

JSON:

    {
      "nome": "Frutaria - Restaurantes",
      "cnaes_desejados": ["5611201", "5611203"],
      "porte_desejado": 1,
      "municipio_alvo_ibge": "5208707",
      "peso_cnae": 50,
      "peso_porte": 25,
      "peso_localizacao": 25
    }

A resposta deve apresentar o perfil, os metadados e uma lista de até cinco leads.

## 13. Limitações conhecidas

- Empresas podem ter dados cadastrais desatualizados.
- A qualidade depende da competência da importação da Receita.
- Compatibilidade cadastral não garante contratação.
- O sistema não calcula distância entre estabelecimentos no modo municipal.
- Empates de 100 pontos podem ser matematicamente corretos.
- A classificação municipal não utiliza treinamento supervisionado.

## 14. Referências técnicas

Receita Federal — Dados abertos do CNPJ.
IBGE — Códigos e cadastro de municípios.
Documentação oficial de Python, Flask, React e SQLite.
