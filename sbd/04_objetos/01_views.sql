-- RadarLead | SBD | OBJ-02 | MySQL 8
-- Execute no schema de desenvolvimento após sql/mysql/schema.sql.

-- Uma linha por perfil. O resumo compartilhado já conta os leads por
-- prospecção, inclusive quando a execução não gerou leads.
CREATE OR REPLACE VIEW vw_perfil_desempenho AS
SELECT perfil.empresa_usuaria_id,
       perfil.id AS perfil_id,
       perfil.nome AS perfil_nome,
       perfil.produto_id,
       produto.nome AS produto_nome,
       COUNT(resumo.prospeccao_id) AS total_prospeccoes_concluidas,
       COALESCE(SUM(resumo.total_empresas_avaliadas), 0) AS total_empresas_avaliadas,
       COALESCE(SUM(resumo.total_leads), 0) AS total_leads,
       -- A taxa é uma razão: 0,25 equivale a 25%. Sem avaliadas, vale NULL.
       CAST(SUM(resumo.total_leads) AS DECIMAL(38, 8))
           / NULLIF(SUM(resumo.total_empresas_avaliadas), 0) AS taxa_geracao_leads
FROM perfil_cliente_ideal AS perfil
LEFT JOIN produto
    ON produto.id = perfil.produto_id
   AND produto.empresa_usuaria_id = perfil.empresa_usuaria_id
-- Filtrar na junção preserva perfis sem execuções concluídas.
LEFT JOIN vw_prospeccao_resumo AS resumo
    ON resumo.perfil_id = perfil.id
   AND resumo.status = 'concluida'
GROUP BY perfil.empresa_usuaria_id, perfil.id, perfil.nome,
         perfil.produto_id, produto.nome;

-- Uma linha por (prospeccao_id, cnpj). Cada junção aponta para uma
-- chave única; a geografia é opcional e reflete o cadastro atual.
CREATE OR REPLACE VIEW vw_lead_contexto AS
SELECT perfil.empresa_usuaria_id,
       prospeccao.perfil_id,
       l.prospeccao_id,
       l.cnpj,
       empresa.razao_social,
       estabelecimento.cnae_principal,
       l.pontuacao,
       l.justificativa,
       l.status_contato,
       municipio.codigo_ibge AS municipio_ibge,
       municipio.nome AS municipio_nome,
       municipio.uf
FROM `lead` AS l
JOIN prospeccao ON prospeccao.id = l.prospeccao_id
JOIN perfil_cliente_ideal AS perfil ON perfil.id = prospeccao.perfil_id
JOIN estabelecimento ON estabelecimento.cnpj = l.cnpj
JOIN empresa ON empresa.cnpj_basico = estabelecimento.cnpj_basico
LEFT JOIN cep ON cep.cep = estabelecimento.cep
LEFT JOIN municipio ON municipio.codigo_ibge = cep.municipio_ibge;
