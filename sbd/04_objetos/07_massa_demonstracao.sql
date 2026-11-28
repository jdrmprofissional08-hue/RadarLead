-- RadarLead | SBD | OBJ-02 | MySQL 8
-- No Workbench, selecione radarlead_sbd_teste como schema padrão.
-- Ordem: schema.sql, seed_dominios.sql, seed_demo.sql, este arquivo,
-- 01_views.sql e 01_validar_views.sql.
-- Execute uma vez em um banco de testes recém-preparado. Os IDs fixos
-- facilitam a conferência das views. Se algum INSERT falhar, interrompa
-- a execução e faça ROLLBACK na mesma sessão antes de prosseguir.
-- Nomes, CNPJs, CEP e contatos são dados sintéticos de demonstração.

START TRANSACTION;

INSERT INTO empresa_usuaria (id, nome, cnpj, email) VALUES
    (9101, 'OBJ-02 Usuaria Alfa', '91000001000191', 'obj02-alfa@example.invalid'),
    (9102, 'OBJ-02 Usuaria Beta', '91000002000136', 'obj02-beta@example.invalid');

INSERT INTO produto (id, empresa_usuaria_id, nome) VALUES
    (9101, 9101, 'OBJ-02 Produto Alfa');

INSERT INTO cep (cep, municipio_ibge) VALUES ('00091001', '5208707');

INSERT INTO empresa (cnpj_basico, razao_social, natureza_juridica_cod, capital_social, porte_cod) VALUES
    ('92000001', 'OBJ-02 Estabelecimento com CEP Ltda', '2062', 10000.00, 3),
    ('92000002', 'OBJ-02 Estabelecimento sem CEP Ltda', '2062', 5000.00, 1);

INSERT INTO estabelecimento
    (cnpj, cnpj_basico, situacao_cod, data_situacao, motivo_cod,
     data_inicio_atividade, cnae_principal, cep) VALUES
    ('92000001000154', '92000001', '02', '2025-01-02', '00', '2025-01-02', '6204000', '00091001'),
    ('92000002000107', '92000002', '02', '2025-01-02', '00', '2025-01-02', '5611201', NULL);

INSERT INTO perfil_cliente_ideal
    (id, empresa_usuaria_id, produto_id, nome, porte_desejado,
     municipio_alvo_ibge, peso_segmento, peso_porte, peso_localizacao) VALUES
    (9101, 9101, NULL, 'OBJ-02 Sem prospeccao', 3, '5208707', 50, 25, 25),
    (9102, 9101, 9101, 'OBJ-02 Resultados mistos', 3, '5208707', 50, 25, 25),
    (9103, 9101, NULL, 'OBJ-02 Zero avaliadas', 1, NULL, 50, 25, 25),
    (9104, 9102, NULL, 'OBJ-02 Resultados mistos', 3, '5208707', 50, 25, 25);

INSERT INTO perfil_cnae (perfil_id, cnae) VALUES
    (9101, '6204000'), (9102, '6204000'), (9102, '5611201'),
    (9103, '5611201'), (9104, '6204000');

INSERT INTO prospeccao (id, perfil_id, executada_em, status, total_empresas_avaliadas) VALUES
    (9101, 9102, '2025-06-01 10:00:00', 'concluida', 4),
    (9102, 9102, '2025-06-02 10:00:00', 'concluida', 8),
    (9103, 9102, '2025-06-03 10:00:00', 'concluida', 3),
    (9104, 9102, '2025-06-04 10:00:00', 'em_andamento', 9),
    (9105, 9103, '2025-06-05 10:00:00', 'concluida', 0),
    (9106, 9104, '2025-06-06 10:00:00', 'concluida', 2);

INSERT INTO `lead` (prospeccao_id, cnpj, pontuacao, justificativa, status_contato) VALUES
    (9101, '92000001000154', 100.00, 'CNAE, porte e municipio compativeis', 'novo'),
    (9101, '92000002000107', 50.00, 'CNAE compativel em cadastro sem CEP', 'novo'),
    (9102, '92000001000154', 100.00, 'CNAE, porte e municipio compativeis', 'contatado'),
    (9104, '92000001000154', 100.00, 'Resultado parcial da execucao em andamento', 'novo'),
    (9106, '92000001000154', 100.00, 'CNAE, porte e municipio compativeis', 'novo');

COMMIT;

-- vw_perfil_desempenho: perfil | concluidas | avaliadas | leads | taxa
-- 9101 | 0 |  0 | 0 | NULL
-- 9102 | 3 | 15 | 3 | 0.20 (20%). Produto 9101; execucao 9104 excluida.
-- 9103 | 1 |  0 | 0 | NULL
-- 9104 | 1 |  2 | 1 | 0.50 (50%). Empresa usuaria 9102.
-- vw_lead_contexto: 5 linhas, incluindo a execucao em andamento 9104.
-- 92000001000154 aparece em 4 execucoes, sempre com Goiania/GO.
-- (9101, 92000002000107) tem municipio_ibge, municipio_nome e uf nulos.
