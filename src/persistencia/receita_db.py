"""Esquema da base real da Receita. Independente do banco local de perfis.

Não armazenamos dados pessoais de sócios, CPF, telefones ou e-mails.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

DDL = """
CREATE TABLE IF NOT EXISTS empresa_receita (
    cnpj TEXT PRIMARY KEY,
    cnpj_basico TEXT NOT NULL,
    razao_social TEXT,
    nome_fantasia TEXT,
    cnae_principal TEXT NOT NULL,
    porte INTEGER NOT NULL DEFAULT 0,
    municipio_rf TEXT NOT NULL,
    municipio_ibge TEXT NOT NULL,
    municipio_nome TEXT NOT NULL,
    uf TEXT NOT NULL,
    cep TEXT,
    situacao_cadastral INTEGER NOT NULL,
    natureza_juridica TEXT,
    capital_social REAL,
    fonte_competencia TEXT NOT NULL,
    origem_razao_social TEXT NOT NULL DEFAULT 'RECEITA'
);
CREATE INDEX IF NOT EXISTS idx_receita_raiz ON empresa_receita(cnpj_basico);
CREATE INDEX IF NOT EXISTS idx_receita_cnae ON empresa_receita(cnae_principal, situacao_cadastral);
CREATE INDEX IF NOT EXISTS idx_receita_municipio ON empresa_receita(municipio_ibge);
CREATE INDEX IF NOT EXISTS idx_receita_uf ON empresa_receita(uf);
CREATE TABLE IF NOT EXISTS empresa_receita_cnae (
    cnpj TEXT NOT NULL REFERENCES empresa_receita(cnpj) ON DELETE CASCADE,
    cnae TEXT NOT NULL,
    PRIMARY KEY (cnpj, cnae)
);
CREATE INDEX IF NOT EXISTS idx_receita_cnae_sec ON empresa_receita_cnae(cnae, cnpj);
CREATE TABLE IF NOT EXISTS receita_metadados (
    chave TEXT PRIMARY KEY, valor TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS receita_cep_cache (
    cep TEXT PRIMARY KEY, latitude REAL NOT NULL, longitude REAL NOT NULL,
    consultado_em TEXT NOT NULL
);
"""


def conectar(caminho: str | Path, *, criar: bool = False) -> sqlite3.Connection:
    caminho = Path(caminho)
    if not criar and not caminho.is_file():
        raise FileNotFoundError(f"Base Receita ausente: {caminho}. Execute o importador.")
    if criar:
        caminho.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(caminho), timeout=60)
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA busy_timeout = 60000")
    if criar:
        con.executescript(DDL)
    return con
