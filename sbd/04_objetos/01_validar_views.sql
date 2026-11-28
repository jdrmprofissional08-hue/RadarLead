-- OBJ-02 | Execute no Workbench, em um schema de teste com 01_views.sql aplicado.
-- Prepare na massa um perfil sem prospecções, uma execução concluída sem
-- leads, uma execução não concluída com dados e um lead sem CEP. Para testar
-- a taxa agregada, use duas execuções concluídas com volumes diferentes.

SHOW CREATE VIEW vw_perfil_desempenho;
SHOW CREATE VIEW vw_lead_contexto;

SELECT * FROM vw_perfil_desempenho ORDER BY perfil_id;
SELECT * FROM vw_lead_contexto ORDER BY prospeccao_id, cnpj;

-- Sem prospecções: os três totais devem ser zero e a taxa deve ser NULL.
SELECT v.*
FROM vw_perfil_desempenho AS v
WHERE NOT EXISTS (SELECT 1 FROM prospeccao AS p WHERE p.perfil_id = v.perfil_id);

-- Execuções concluídas sem leads: devem contribuir para o total de
-- execuções e de avaliadas do perfil, com zero contribuição de leads.
SELECT p.id, p.perfil_id, p.total_empresas_avaliadas, v.total_prospeccoes_concluidas,
       v.total_empresas_avaliadas AS avaliadas_no_perfil, v.total_leads AS leads_no_perfil
FROM prospeccao AS p
JOIN vw_perfil_desempenho AS v ON v.perfil_id = p.perfil_id
WHERE p.status = 'concluida'
  AND NOT EXISTS (SELECT 1 FROM `lead` AS l WHERE l.prospeccao_id = p.id);

-- Compara a view de desempenho com as tabelas originais. Esperado: zero linhas.
WITH esperado AS (
    SELECT perfil.id AS perfil_id,
           COUNT(p.id) AS execucoes,
           COALESCE(SUM(p.total_empresas_avaliadas), 0) AS avaliadas,
           (SELECT COUNT(*)
            FROM `lead` AS l
            JOIN prospeccao AS execucao ON execucao.id = l.prospeccao_id
            WHERE execucao.perfil_id = perfil.id
              AND execucao.status = 'concluida') AS leads
    FROM perfil_cliente_ideal AS perfil
    LEFT JOIN prospeccao AS p ON p.perfil_id = perfil.id AND p.status = 'concluida'
    GROUP BY perfil.id
)
SELECT e.*, v.total_prospeccoes_concluidas, v.total_empresas_avaliadas,
       v.total_leads, v.taxa_geracao_leads
FROM esperado AS e
LEFT JOIN vw_perfil_desempenho AS v ON v.perfil_id = e.perfil_id
WHERE v.perfil_id IS NULL
   OR v.total_prospeccoes_concluidas <> e.execucoes
   OR v.total_empresas_avaliadas <> e.avaliadas
   OR v.total_leads <> e.leads
   OR NOT (v.taxa_geracao_leads <=> CAST(e.leads AS DECIMAL(38, 8)) / NULLIF(e.avaliadas, 0));

-- Cada chave original deve aparecer exatamente uma vez. Esperado: zero linhas.
SELECT l.prospeccao_id, l.cnpj, COUNT(v.cnpj) AS linhas_na_view
FROM `lead` AS l
LEFT JOIN vw_lead_contexto AS v ON v.prospeccao_id = l.prospeccao_id AND v.cnpj = l.cnpj
GROUP BY l.prospeccao_id, l.cnpj
HAVING COUNT(v.cnpj) <> 1;

-- Totais iguais confirmam que a view também não adicionou chaves.
SELECT (SELECT COUNT(*) FROM `lead`) AS linhas_originais,
       (SELECT COUNT(*) FROM vw_lead_contexto) AS linhas_na_view;

-- Devem aparecer todos os leads sem CEP, com município e UF nulos.
SELECT v.prospeccao_id, v.cnpj, v.municipio_ibge, v.municipio_nome, v.uf
FROM vw_lead_contexto AS v
JOIN estabelecimento AS e ON e.cnpj = v.cnpj
WHERE e.cep IS NULL;
