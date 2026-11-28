# RadarLead · SBD · Objetos SQL e transações

A OBJ-01 registra o planejamento aprovado. Os arquivos deste diretório implementam a OBJ-02 à OBJ-08. A execução consolidada de 28/11/2026 passou no MySQL 8.0.46, com 15 tabelas InnoDB.

## Base de trabalho

- SGBD previsto para a entrega: MySQL 8. O schema indica MySQL 8.0.19 ou superior. A adoção na disciplina segue pendente de confirmação com a professora.
- Schema de referência: [`sql/mysql/schema.sql`](../../sql/mysql/schema.sql), no commit-base `cdfa39385daac17ca5bfff38b212d79be99a4019` (`cdfa393`), obtido de `origin/feature_backend`.
- Branch de trabalho: `feature/sbd-objetos`. A equipe criará a branch de integração posteriormente.

## Escopo aprovado da OBJ-02 à OBJ-08

| Tarefa | Entrega |
|---|---|
| OBJ-02 | `vw_perfil_desempenho` resume execuções concluídas, empresas avaliadas e leads por perfil, preservando perfis sem execução. A razão entre leads e avaliadas fica nula quando o total avaliado é zero. `vw_lead_contexto` apresenta uma linha por prospecção e CNPJ de estabelecimento, com pontuação histórica, status de contato e dados cadastrais atuais, incluindo leads sem CEP. |
| OBJ-03 | `trg_lead_validar_transicao_contato` valida mudanças de `status_contato` em `BEFORE UPDATE`, conforme o fluxo abaixo. |
| OBJ-04 | `sp_listar_leads_prioritarios` recebe empresa usuária, prospecção, pontuação mínima e limite. Retorna leads `novo` de uma execução concluída da empresa informada, por pontuação decrescente e CNPJ crescente no desempate. |
| OBJ-05 | Demonstrar o registro de contatos em lote. Confirmar dois `UPDATE` válidos com `COMMIT`. Em outro cenário, provocar uma transição inválida no segundo `UPDATE` e executar `ROLLBACK` explícito para desfazer o primeiro. Conferir os estados persistidos em outra conexão. |
| OBJ-06 | Consultar perfis sem execução concluída, execuções com maior razão leads/avaliadas, os três melhores leads da última execução concluída por perfil, estabelecimentos recorrentes no mesmo perfil e a concentração de leads novos por município. |
| OBJ-07 | Demonstrar em Python uma consulta parametrizada à view de desempenho, uma chamada à procedure e o lote transacional com `GerenciadorConexaoMySQL`. |
| OBJ-08 | Preparar a massa de demonstração e o roteiro do Workbench. Registrar versão do servidor, commit-base, entradas, resultados esperados e resultados observados. |

## Dependências e convenções

- Carregar o schema compartilhado e, nessa ordem, [`seed_dominios.sql`](../../sql/mysql/seed_dominios.sql) e [`seed_demo.sql`](../../sql/mysql/seed_demo.sql). Os seeds fornecem referências mínimas. A massa do módulo deverá incluir perfis, empresas, estabelecimentos, prospecções e leads para os cenários previstos.
- Reaproveitar `vw_prospeccao_resumo` e `prospeccao.total_empresas_avaliadas` na view de desempenho. A procedure depende de `vw_lead_contexto`. O cenário de rollback depende da trigger e de tabelas transacionais.
- Usar nomes próprios para os novos objetos SQL e preservar `vw_prospeccao_resumo`, `fn_cnpj_valido`, `trg_empresa_usuaria_cnpj_ins` e `trg_empresa_usuaria_cnpj_upd` como dependências ou objetos compartilhados, conforme o caso.
- Escrever sempre `` `lead` `` entre crases nas instruções SQL, pois `lead` é palavra reservada no MySQL 8.
- A demonstração de contato usa `UPDATE` sobre leads existentes. O repositório atual reinsere leads ao regravar uma prospecção, operação que fica fora do evento `BEFORE UPDATE`. A adoção da regra nesse fluxo depende de alinhamento com Mateus sobre a preservação dos status.

## Regra aprovada de `status_contato`

| Estado atual | Estados permitidos após a atualização |
|---|---|
| `novo` | `novo`, `contatado`, `descartado` |
| `contatado` | `contatado`, `convertido`, `descartado` |
| `convertido` | `convertido` |
| `descartado` | `descartado` |

`convertido` e `descartado` são estados finais. Qualquer estado pode permanecer igual. Toda outra transição deve ser recusada com `SIGNAL SQLSTATE '45000'`.

## Arquivos e ordem de execução

| Arquivo | Função |
|---|---|
| `07_massa_demonstracao.sql` | Insere a massa sintética após os dois seeds. Execute uma única vez. O validador verifica a massa antes de inseri-la. |
| `01_views.sql` | Cria ou substitui as duas views. |
| `01_validar_views.sql` | Mostra as definições, consulta as views e compara os resultados com as tabelas de origem. |
| `02_trigger_contato.sql` | Instala a trigger de atualização do contato comercial. |
| `03_procedure_leads.sql` | Instala a fila parametrizada. Depende de `vw_lead_contexto`. |
| `04_transacao_contatos.sql` | Demonstra o lote SQL confirmado e o lote desfeito após a rejeição da trigger. |
| `05_consultas_individuais.sql` | Responde às cinco perguntas de negócio. Os recortes fixos usam junho de 2025 para incluir a massa. |
| `06_exemplos_integracao.py` | Usa o gerenciador MySQL do projeto para consultas vinculadas, `CALL` e um lote com tratamento transacional. |
| `08_validar_sbd.py` | Identifica o ambiente, prepara a massa se necessário e valida os objetos SQL e a integração Python. |
| `evidencias/` | Contém a situação da revisão e os arquivos de resultados gerados por execução. |

Em um banco de demonstração novo, aplique `sql/mysql/schema.sql`, `seed_dominios.sql` e `seed_demo.sql`. No ambiente já preparado, comece pelo validador abaixo. A sequência que ele usa é massa, views, validação das views, trigger, procedure, cinco consultas e transações. As consultas de leads novos e o primeiro exemplo de `CALL` devem ser executados antes do `COMMIT` da OBJ-05 para observar a fila original.

## Validação consolidada no terminal

Use o Python que contém `PyMySQL[rsa]`, dependência já declarada em `requirements.txt`. A conta de teste precisa ler as 15 tabelas e os metadados e ter permissões de `INSERT`, `UPDATE`, `CREATE VIEW`, `SHOW VIEW`, `DROP` para substituir as duas views de SBD, `TRIGGER`, `CREATE ROUTINE` e `EXECUTE` no schema de teste. O validador não emite um comando de exclusão. Execute em uma sessão exclusiva de SBD, sem outros clientes alterando o banco em paralelo.

```bash
cd /home/eduardopereirasilva/RadarLead
python3 -B sbd/04_objetos/08_validar_sbd.py
```

Se o seu usuário só puder consultar o Docker com sudo, obtenha você mesmo os metadados com o comando abaixo. Somente o `docker inspect` usa sudo. O validador e a conexão com o MySQL usam a conta normal.

```bash
cd /home/eduardopereirasilva/RadarLead
RADARLEAD_SBD_DOCKER_IDENTIDADE="$(sudo docker inspect --type container --format '{{json .Name}} {{json .State.Running}} {{json .Config.Hostname}} {{json .NetworkSettings.Ports}}' radarlead-mysql)" \
  python3 -B sbd/04_objetos/08_validar_sbd.py
```

Usuário e senha do MySQL são solicitados sem eco. O validador confere o mapeamento de porta e cruza o hostname do contêiner com a sessão em `127.0.0.1:3307`, banco `radarlead_sbd_teste`, MySQL 8.0.46. O arquivo `evidencias/mysql-*.md` registra etapas, contagens e resultados sem credenciais ou valores de registros anteriores. Em caso de falha, os testes dependentes são interrompidos. A massa já confirmada e os DDLs já aplicados podem persistir, pois MySQL confirma DDL implicitamente.

O primeiro `COMMIT` bem-sucedido deixa apenas dois leads sintéticos da execução `9101` como `contatado`. Rodadas posteriores aceitam esses dois estados já confirmados e testam o rollback de novo. O validador informa quando o commit de escrita e os casos que exigem a fila original deixam de ser repetidos.

## Workbench e exemplos

Conecte-se ao ambiente de teste em `127.0.0.1:3307` e selecione `radarlead_sbd_teste` como schema padrão. Abra cada arquivo com **File > Run SQL Script** na ordem da tabela. Para a OBJ-05, use uma aba na mesma sessão para executar os comandos do lote e selecione separadamente o `UPDATE` que deve falhar e o `ROLLBACK`. Consulte o estado final em uma segunda conexão. Se os objetos já foram instalados pelo validador, use as consultas de validação. A trigger e a procedure são scripts de instalação individual.

A assinatura da procedure é `sp_listar_leads_prioritarios(empresa_usuaria_id INT, prospeccao_id INT, pontuacao_minima DECIMAL(10,4), limite INT)`. IDs devem ser positivos, a nota fica entre 0 e 100 e o limite entre 1 e 100. Parâmetro inválido gera `SQLSTATE '45000'`. Outra empresa, execução incompleta ou ausência de leads correspondentes resulta em conjunto vazio. A nota gravada é usada como está. A empresa é um filtro de escopo. Uma chamada futura pela API deverá obter esse ID do contexto autorizado.

```sql
CALL sp_listar_leads_prioritarios(9101, 9101, 50, 10);
CALL sp_listar_leads_prioritarios(9102, 9106, 100, 1);
CALL sp_listar_leads_prioritarios(9102, 9101, 0, 10);
```

Com a massa original, as chamadas retornam respectivamente dois leads, um lead e zero leads. Depois do commit da OBJ-05, a primeira chamada retorna zero. O exemplo Python de leitura pode ser executado separadamente com `RADARLEAD_SBD_MYSQL_URL` fornecida pelo ambiente e `python3 -B sbd/04_objetos/06_exemplos_integracao.py`. O validador integrado utiliza o prompt seguro e também testa as funções Python.

| Verificação | Resultado esperado da massa |
|---|---|
| Desempenho | Perfis 9101, 9102, 9103 e 9104 com taxas `NULL`, 20%, `NULL` e 50%. |
| Contexto | Cinco leads, um sem município e UF. O mesmo CNPJ aparece em quatro execuções. |
| Consultas | Q1 encontra 9101. Q2 ordena 9101, 9106, 9102, 9103 e 9105. Q3 retorna o lead da execução 9106. Q4 encontra duas ocorrências do mesmo CNPJ em execuções concluídas de 9102. Q5 retorna três agrupamentos na massa original. |
| Transação | O lote válido confirma dois contatos. O primeiro comando do lote rejeitado é desfeito e o lead da execução 9104 permanece `novo`. |

## Resultados no MySQL

A execução reutilizou a massa existente sem reinseri-la. As duas views foram aplicadas duas vezes e conferidas com quatro perfis, cinco leads e as contagens das tabelas originais. O teste confirmou as transições aceitas e recusadas pela trigger, o escopo, os limites e o desempate da procedure, e as cinco consultas. Em Python, foram executadas as leituras parametrizadas da view e da procedure e confirmado o rollback do lote em outra conexão. No SQL, o `COMMIT` confirmou dois contatos na prospecção `9101`, e o `ROLLBACK` preservou o estado do lote rejeitado. A comparação final das 15 tabelas confirmou a preservação dos demais registros. [Evidência da validação](evidencias/mysql-20261128-204346-085579.md)

A auditoria da importação identificou oito divergências de codificação nos seeds. A correção cadastral, executada separadamente antes dos testes, alterou somente o nome do município `5208707` para `Goiânia`. Permanecem sete divergências nos cadastros. Importe os arquivos UTF-8 com o cliente configurado para `utf8mb4`, por exemplo com `mysql --default-character-set=utf8mb4`, e verifique os caracteres acentuados após a carga. [Análise cadastral](evidencias/analise-cadastro.md) · [Evidência da correção](evidencias/cadastro-20261128-204346-085579.md)

## Compatibilidade e pendências

O schema de `4a49d31` e `7623b82` é idêntico ao de `cdfa393`. Os repositórios MySQL consultados substituem leads com `DELETE` e `INSERT` ao regravar uma prospecção. O escopo da trigger é o `UPDATE` de `status_contato`. A regra aprovada não altera `prospeccao.status` nem cobre substituições de leads. A política de retenção do contato nas regravações e a atomicidade da API Flask são decisões da equipe de POO.

A autoria e a distribuição oficial das consultas acadêmicas, os Quadros 1 e 2 e a confirmação da professora sobre o uso de MySQL seguem pendentes. As cinco perguntas foram implementadas a partir do plano aprovado no módulo.
