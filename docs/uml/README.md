# Diagramas UML do RadarLead

Esta pasta reúne os arquivos-fonte editáveis em **Mermaid (`.mmd`)** da modelagem do sistema:

- [`uml_inicial.mmd`](uml_inicial.mmd) — **Reconstrução** da modelagem inicial planejada pelo grupo antes da integração final (6 classes concretas de domínio, recomendador por conteúdo básico e repositório abstrato).
- [`uml_final_dominio.mmd`](uml_final_dominio.mmd) — Modelagem final da camada de domínio (`EntidadeDominio`, `EntidadePersistida`, 8 classes concretas e 2 enums).
- [`uml_final_recomendacao.mmd`](uml_final_recomendacao.mmd) — Arquitetura de recomendação e Machine Learning (Padrão **Strategy**, `RecomendadorKNN` próprio, `RecomendadorHibrido` e `FiltroElegibilidade`).
- [`uml_final_integracao_persistencia.mmd`](uml_final_integracao_persistencia.mmd) — Integração com BrasilAPI (Padrão **Adapter**) e persistência polimórfica (`Repositorio`, Memória, JSON, MySQL e PostgreSQL com gerenciadores de contexto).

Os diagramas completos também estão incorporados em SVG nos relatórios em `docs/relatorios/Relatorio_Final_POO_RadarLead.pdf` e `docs/padroes/Pesquisa_Padroes_Projeto_RadarLead.pdf`.
