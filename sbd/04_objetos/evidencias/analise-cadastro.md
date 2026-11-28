# Análise da divergência cadastral · 28/11/2026

O diagnóstico local das cinco linhas da view mostrou uma única coluna divergente, `municipio_nome`, nas quatro ocorrências com CEP. Chaves, CNPJs, empresas usuárias, UF e os nulos do lead sem CEP coincidiam.

Os seeds oficiais conferem byte a byte com `cdfa393`. Em `seed_demo.sql`, o nome correto tem bytes UTF-8 `476F69C3A26E6961`. Interpretar esses bytes incorretamente como Latin-1 ou Windows-1252 e gravar o texto resultante em UTF-8 produz exatamente `476F69C383C2A26E6961`, os bytes observados no banco. O comando de importação original não foi registrado na evidência.

A retomada audita os nomes e descrições dos 15 registros dos dois seeds, registra outras divergências por chave e só corrige `municipio.nome` para IBGE `5208707`, UF `GO`, caso os bytes antigos coincidam com a evidência. Diferenças em outros cadastros são registradas para revisão. O preflight exige a massa previamente confirmada. O lote cadastral é separado da validação e a evidência efetiva será gerada em `cadastro-*.md`, com referência no arquivo `mysql-*.md` da mesma execução.

A auditoria no MySQL encontrou oito divergências entre 15 registros dos seeds. Uma transação separada corrigiu exclusivamente `municipio.nome` para o IBGE `5208707`. A comparação das 15 tabelas confirmou a preservação das outras colunas e registros. Permanecem sete divergências: município `5205109`, CNAEs `6204000` e `4520001`, situação cadastral `00`, naturezas jurídicas `0000` e `2062` e o nome da empresa usuária padrão. [Evidência cadastral](cadastro-20261128-204346-085579.md)

A validação da OBJ-02 à OBJ-08 ocorreu após a correção, com a massa existente. Na próxima carga, configure a conexão do cliente como `utf8mb4` e confira os nomes acentuados após importar os arquivos UTF-8. [Evidência da validação](mysql-20261128-204346-085579.md)
