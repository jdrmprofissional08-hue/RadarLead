# Relatório Final de Validação — RadarLead

## 1. Resumo Executivo

Todas as fases de auditoria, correção estrutural de POO, reimplementação do KNN em Python puro, validação da API Flask, verificação do frontend React/Vite, criação dos diagramas UML e produção da documentação acadêmica foram executadas e verificadas.

## 2. Checklist de Conformidade

- [x] Código e histórico Git dos quatro integrantes preservados.
- [x] Camada de domínio com 2 classes abstratas (`EntidadeDominio`, `EntidadePersistida`), 8 classes concretas (`Empresa`, `EmpresaUsuaria`, `Produto`, `Perfil`, `Lead`, `Prospeccao`, `LocalizacaoGeografica`, `PesosClassificacao`) e 2 enums (`StatusLead`, `StatusProspeccao`).
- [x] Encapsulamento reforçado via `__setattr__` e métodos de atualização atômica (`Perfil.atualizar_pesos`).
- [x] Herança, polimorfismo, `super()`, métodos especiais (`__init__`, `__str__`, `__repr__`, `__eq__`, `__lt__`, `__enter__`, `__exit__`) e exceções (`RadarLeadError`) validados por testes.
- [x] `RecomendadorKNN` reescrito integralmente em Python puro (distância categórica ponderada, desempate determinístico por CNPJ, sem `numpy` ou `scikit-learn`).
- [x] `numpy` e `scikit-learn` removidos de `requirements.txt`.
- [x] `ClassificadorPorConteudo` alinhado ao filtro de elegibilidade para considerar CNAEs principais e secundários.
- [x] `ServicoConsultaEmpresa` atualizado para registrar `origem_localizacao` e `precisao_localizacao` (suportando centróide municipal como aproximação explícita, sem mascarar dados ausentes).
- [x] `ClienteBrasilAPI` auditado (`ThreadPoolExecutor`, `Lock`, preservação de ordem, testes com `Barrier`).
- [x] Busca filtrada no MySQL (`RepositorioMySQL.buscar_candidatas`) e migration `sql/mysql/002_indices_e_cache_prospeccao.sql`.
- [x] Enriquecimento seletivo com BrasilAPI CEP V2, cache com TTL (`CacheBrasilAPI`) e fallback para centróide municipal (`obter_centroide`).
- [x] Ranking determinístico limitado a até **25 leads** (`ServicoProspeccao` e `RecomendadorComFiltro`).
- [x] Rotas auxiliares `GET /api/consulta-cnpj/<cnpj>` e `POST /api/sugerir-cnaes`, além de preenchimento via BrasilAPI e exibição de localização/precisão no frontend.
- [x] Suíte Python: **595 testes executados** (`390 OK`, `205 skipped` por ausência de `RADARLEAD_TEST_MYSQL_URL` / `RADARLEAD_TEST_DSN`).
- [x] Suíte `frontend/tests`: **7 testes OK**.
- [x] Suíte React (`Vitest`): **248 testes OK** (15 arquivos).
- [x] Build de produção (`Vite`): **OK**.
- [x] Execução ponta a ponta da API `--demo` validada via HTTP real.
- [x] Diagramas UML inicial (reconstrução) e finais em `docs/uml/`.
- [x] Roteiro de apresentação em `docs/apresentacao/roteiro_apresentacao.md`.
- [x] Nenhuma credencial ou senha exposta no repositório.

## 3. Como Executar

```powershell
# Backend (modo demonstração)
python -m src.api --demo

# Frontend (outro terminal)
cd frontend
npm ci
npm run dev
```

## 4. Pendências e Limitações Externas

- **Bancos de teste MySQL e PostgreSQL:** embora os serviços locais `MySQL84` e `postgresql-x64-17` estejam ativos na máquina, as variáveis `RADARLEAD_TEST_MYSQL_URL` e `RADARLEAD_TEST_DSN` (com credenciais de acesso) não estavam configuradas no ambiente; por segurança, nenhum banco existente foi alterado e os 205 testes dependentes de servidor real permaneceram pulados (`skipped`).
- **Dados reais importados (aprox. 4.827 empresas / 5.000 estabelecimentos):** não foram acessados diretamente por ausência de conexão configurada ao servidor compartilhado; as limitações de geolocalização de CEPs sem coordenadas foram tratadas no domínio (`LocalizacaoGeografica`) e na camada de integração (`ServicoConsultaEmpresa`).
