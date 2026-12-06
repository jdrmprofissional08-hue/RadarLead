-- Migration 002: Índices para prospecção filtrada e tabela de cache da BrasilAPI
-- Uso: mysql -u root -p radarlead < sql/mysql/002_indices_e_cache_prospeccao.sql

CREATE INDEX ix_estab_situacao_cnae
    ON estabelecimento (situacao_cod, cnae_principal);

CREATE INDEX ix_empresa_porte
    ON empresa (porte_cod);

CREATE TABLE IF NOT EXISTS cache_brasilapi (
    tipo           VARCHAR(10)  CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    chave          VARCHAR(14)  CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    payload_json   LONGTEXT     NOT NULL,
    consultado_em  DATETIME(6)  NOT NULL,
    PRIMARY KEY (tipo, chave),
    CHECK (tipo IN ('cnpj', 'cep'))
);
