-- OBJ-06 | Q1. Quais perfis ainda não tiveram execução concluída?
SELECT perfil.empresa_usuaria_id, perfil.id AS perfil_id, perfil.nome
FROM perfil_cliente_ideal AS perfil
WHERE NOT EXISTS (
    SELECT 1 FROM prospeccao AS p
    WHERE p.perfil_id = perfil.id AND p.status = 'concluida'
)
ORDER BY perfil.empresa_usuaria_id, perfil.id;

-- Q2. Quais execuções concluídas renderam mais leads por 100 avaliadas?
-- Ajuste o período semiaberto conforme a necessidade.
SELECT prospeccao_id, perfil_id, total_empresas_avaliadas, total_leads,
       100.00 * total_leads / NULLIF(total_empresas_avaliadas, 0) AS leads_por_100
FROM vw_prospeccao_resumo
WHERE status = 'concluida'
  AND executada_em >= '2025-06-01' AND executada_em < '2025-07-01'
ORDER BY leads_por_100 DESC, prospeccao_id;

-- Q3. Quais são os três melhores leads da última execução concluída por perfil?
WITH execucoes AS (
    SELECT id, perfil_id,
           ROW_NUMBER() OVER (PARTITION BY perfil_id ORDER BY executada_em DESC, id DESC) AS ordem
    FROM prospeccao
    WHERE status = 'concluida'
), ranking AS (
    SELECT e.perfil_id, v.prospeccao_id, v.cnpj, v.pontuacao,
           ROW_NUMBER() OVER (PARTITION BY e.perfil_id ORDER BY v.pontuacao DESC, v.cnpj) AS posicao
    FROM execucoes AS e
    JOIN vw_lead_contexto AS v ON v.prospeccao_id = e.id
    WHERE e.ordem = 1
)
SELECT perfil_id, prospeccao_id, cnpj, pontuacao, posicao
FROM ranking
WHERE posicao <= 3
ORDER BY perfil_id, posicao;

-- Q4. Quais estabelecimentos foram leads recorrentes no mesmo perfil?
SELECT p.perfil_id, l.cnpj, COUNT(DISTINCT p.id) AS total_execucoes
FROM prospeccao AS p
JOIN `lead` AS l ON l.prospeccao_id = p.id
WHERE p.status = 'concluida'
GROUP BY p.perfil_id, l.cnpj
HAVING COUNT(DISTINCT p.id) >= 2
ORDER BY total_execucoes DESC, p.perfil_id, l.cnpj;

-- Q5. Onde estão os leads novos nas execuções concluídas do período?
-- Um CNPJ conta uma vez por perfil e município; NULL agrupa cadastro sem município.
SELECT v.empresa_usuaria_id, v.perfil_id, v.municipio_ibge, v.municipio_nome, v.uf,
       COUNT(DISTINCT v.cnpj) AS total_leads_novos
FROM vw_lead_contexto AS v
JOIN prospeccao AS p ON p.id = v.prospeccao_id
WHERE p.status = 'concluida' AND v.status_contato = 'novo'
  AND p.executada_em >= '2025-06-01' AND p.executada_em < '2025-07-01'
GROUP BY v.empresa_usuaria_id, v.perfil_id, v.municipio_ibge, v.municipio_nome, v.uf
ORDER BY total_leads_novos DESC, v.empresa_usuaria_id, v.perfil_id, v.municipio_ibge;
