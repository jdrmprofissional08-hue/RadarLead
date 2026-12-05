# Roteiro de Apresentação e Defesa Oral — RadarLead

**Duração prevista:** 12 a 15 minutos (aprox. 3 min por integrante + demonstração ao vivo).  
**Equipe:** José Daniel Rodrigues de Melo, Mateus Mendes da Paz, Mouhamed Jamal Jomaa e Eduardo Pereira Silva.

---

## 1. Divisão da Apresentação

### Bloco 1 — Introdução e Arquitetura Geral (Mateus — 3 min)
- Problema resolvido: prospecção B2B manual e pouco assertiva.
- Visão em camadas: Domínio, Serviços, Persistência, Integrações, Recomendadores (ML), API Flask e Frontend React.
- Pilares de POO aplicados no domínio (`src/dominio/`):
  - Classes abstratas `EntidadeDominio` e `EntidadePersistida`, 8 classes concretas (`Empresa`, `EmpresaUsuaria`, `Produto`, `Perfil`, `Lead`, `Prospeccao`, `LocalizacaoGeografica`, `PesosClassificacao`) e 2 enums.
  - Encapsulamento com validação em `__post_init__` e `__setattr__` (ex.: `perfil.peso_segmento = -1` levanta `PerfilInvalidoError`).
  - Persistência polimórfica via interface `Repositorio` e gerenciadores de contexto (`__enter__`/`__exit__`) com `commit`/`rollback`.

### Bloco 2 — Integrações, Concorrência e Padrão Adapter (Mouhamed — 3 min)
- `ClienteBrasilAPI` consultando `/cnpj/v1` e `/cep/v2`.
- Concorrência segura com `ThreadPoolExecutor` e `Lock` em `consultar_cnpjs()`, preservando a ordem dos CNPJs e tratando falhas parciais.
- Padrão **Adapter** (`ServicoConsultaEmpresa` + `Normalizador`): converte JSON externo heterogêneo para o contrato do domínio e registra `origem_localizacao` e `precisao_localizacao` (diferenciando CEP exato de centróide municipal aproximado).

### Bloco 3 — Machine Learning, KNN Próprio e Padrão Strategy (José — 3,5 min)
- Padrão **Strategy** com a interface abstrata `Recomendador` e três implementações intercambiáveis:
  1. `ClassificadorPorConteudo` (regras ponderadas por CNAE principal/secundário, porte e município).
  2. `RecomendadorKNN` (**implementado em Python puro**, sem `scikit-learn`/`numpy`, usando distância categórica ponderada e desempate determinístico por CNPJ).
  3. `RecomendadorHibrido` (combinação ponderada Conteúdo + KNN com fallback seguro quando não há histórico).
- `FiltroElegibilidade` e `RecomendadorComFiltro` (situação ativa = 2, CNAE compatível, Haversine `<= 350 km`).

### Bloco 4 — Frontend React e Demonstração ao Vivo (Eduardo — 3,5 min)
- Navegação: Início, Minha Empresa, Produtos, Perfil de Prospecção, Resultados, Perfis Salvos e Histórico.
- Validações na UI (pesos somando 100, proteção contra duplo clique, feedback de erros HTTP).
- **Roteiro da demonstração ao vivo (modo `--demo`):**
  1. Terminal 1: `python -m src.api --demo`
  2. Terminal 2: `cd frontend; npm run dev`
  3. Acessar `http://localhost:5173`, cadastrar empresa usuária (`11.222.333/0001-81`) e produto (`Consultoria em Cloud`).
  4. Criar perfil `"TI em Goiânia"`, CNAE `6204000`, porte `3`, município `Goiânia (5208707)`, pesos `50/25/25`.
  5. Executar prospecção e mostrar os 3 leads retornados (`Alfa Sistemas`, `Beta Software`, `Gama Tecnologia`), pontuações (100, 75, 50), justificativas e distâncias em km.
  6. Abrir **Perfis Salvos** e **Histórico de Prospecções** comprovando a persistência.

---

## 2. Banco de Perguntas e Respostas para a Defesa

1. **Herança:** `EntidadePersistida` herda de `EntidadeDominio`; `Perfil`, `Prospeccao`, `EmpresaUsuaria` e `Produto` herdam de `EntidadePersistida`. `RepositorioJson` herda de `RepositorioMemoria` reutilizando a lógica via `super()`.
2. **Encapsulamento:** Os atributos críticos são protegidos por validação em `__post_init__` e `__setattr__`, impedindo estados inconsistentes após a criação.
3. **Polimorfismo:** `ServicoProspeccao` recebe qualquer `Recomendador` e qualquer `Repositorio` via injeção de dependência; todas as entidades respondem uniformemente a `to_dict()`, `resumo()`, `identidade` e `str()`.
4. **Interfaces e Classes Abstratas:** `EntidadeDominio`, `EntidadePersistida`, `Recomendador` e `Repositorio` usam `abc.ABC` e `@abstractmethod`, impedindo instanciação direta (`TypeError`).
5. **Composição:** `Prospeccao` compõe `Lead`; `RecomendadorHibrido` compõe `RecomendadorKNN`; `RecomendadorComFiltro` compõe `FiltroElegibilidade`.
6. **Threads e Lock:** `ClienteBrasilAPI.consultar_cnpjs` usa `ThreadPoolExecutor` para paralelismo de I/O HTTP e `threading.Lock` para proteger a lista compartilhada `resultados`, ordenando pelo índice original ao final. Testado deterministicamente com `threading.Barrier`.
7. **With (Context Manager):** `GerenciadorConexao` e `GerenciadorConexaoMySQL` implementam `__enter__` e `__exit__`, garantindo `commit()` no sucesso e `rollback()` + fechamento seguro em falhas.
8. **Exceções:** Todas herdam de `RadarLeadError` (`src/excecoes.py`) e usam `raise ... from erro` preservando o traceback original.
9. **Strategy:** `Recomendador` (estratégia), `ClassificadorPorConteudo`/`RecomendadorKNN`/`RecomendadorHibrido` (estratégias concretas) e `ServicoProspeccao` (contexto).
10. **Adapter:** `ServicoConsultaEmpresa` + `Normalizador` adaptam os JSONs da BrasilAPI (campos como `cnae_fiscal`, `codigo_porte`, `location.coordinates`) para o contrato do RadarLead.
11. **KNN:** Distância categórica ponderada $d(a,b) = \sum w_j \mathbb{I}(a_j \neq b_j)$ em Python puro, exclusão do próprio CNPJ, desempate por CNPJ e pontuação 0–100 pela fração de vizinhos convertidos.
12. **Persistência e Testes:** 589 testes Python (`unittest`) e 248 testes React (`Vitest`) + build Vite validados.
