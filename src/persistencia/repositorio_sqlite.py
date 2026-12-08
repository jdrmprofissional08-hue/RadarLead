"""Persistência local SQLite para desenvolvimento e testes do RadarLead.

Compatível com RepositorioJson/Repositorio, preserva os objetos de domínio e
executa a pré-seleção de candidatas diretamente no SQLite.

A estratégia de regravação transacional foi escolhida para bases pequenas de
demonstração. Para milhões de empresas, utilizar MySQL/PostgreSQL e importador
apropriado, não esta implementação de testes.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Optional

from src.dominio.empresa import Empresa
from src.dominio.perfil import Perfil
from src.excecoes import PersistenciaError
from src.persistencia.repositorio_json import RepositorioJson


DDL = """
CREATE TABLE IF NOT EXISTS configuracao (
    chave TEXT PRIMARY KEY,
    valor TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS empresa (
    cnpj TEXT PRIMARY KEY,
    cnae_principal TEXT NOT NULL,
    porte INTEGER NOT NULL,
    municipio_ibge TEXT NOT NULL,
    situacao_cadastral INTEGER,
    capital_social REAL,
    latitude REAL,
    longitude REAL,
    dados TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS empresa_cnae_secundario (
    cnpj TEXT NOT NULL REFERENCES empresa(cnpj) ON DELETE CASCADE,
    cnae TEXT NOT NULL,
    PRIMARY KEY (cnpj, cnae)
);
CREATE INDEX IF NOT EXISTS idx_empresa_cnae ON empresa(cnae_principal);
CREATE INDEX IF NOT EXISTS idx_empresa_ativa ON empresa(situacao_cadastral);
CREATE INDEX IF NOT EXISTS idx_empresa_sec_cnae ON empresa_cnae_secundario(cnae);
CREATE TABLE IF NOT EXISTS perfil (id INTEGER PRIMARY KEY, dados TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS prospeccao (id INTEGER PRIMARY KEY, dados TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS empresa_usuaria (id INTEGER PRIMARY KEY, dados TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS produto (id INTEGER PRIMARY KEY, dados TEXT NOT NULL);
"""


class RepositorioSQLite(RepositorioJson):
    """Repositório local com gravação ACID e busca de candidatas via SQL.

    Os objetos de domínio são reutilizados em memória para manter o mesmo
    comportamento de validação do RepositorioJson; os dados duráveis ficam em
    tabelas SQLite. A busca de empresas do recomendador consulta diretamente
    as tabelas ``empresa``/``empresa_cnae_secundario``.
    """

    def _abrir(self) -> sqlite3.Connection:
        conexao = sqlite3.connect(str(self._caminho), timeout=15)
        conexao.execute("PRAGMA foreign_keys = ON")
        return conexao

    @staticmethod
    def _codificar(objeto: dict) -> str:
        return json.dumps(objeto, ensure_ascii=False, allow_nan=False)

    def _carregar(self) -> None:
        try:
            self._caminho.parent.mkdir(parents=True, exist_ok=True)
            conexao = self._abrir()
            try:
                conexao.executescript(DDL)
                conexao.commit()
                tabelas = (
                    ("perfis", "perfil"),
                    ("empresas", "empresa"),
                    ("prospeccoes", "prospeccao"),
                    ("empresas_usuarias", "empresa_usuaria"),
                    ("produtos", "produto"),
                )
                dados = {"versao": self.VERSAO}
                for campo, tabela in tabelas:
                    ordem = "cnpj" if tabela == "empresa" else "id"
                    dados[campo] = [json.loads(linha[0]) for linha in conexao.execute(
                        f"SELECT dados FROM {tabela} ORDER BY {ordem}"
                    )]
                for chave, valor in conexao.execute("SELECT chave, valor FROM configuracao"):
                    dados[chave] = int(valor)
            finally:
                conexao.close()
            self._aplicar(dados)
        except (sqlite3.Error, OSError, ValueError, TypeError, KeyError) as erro:
            raise PersistenciaError(f"Não foi possível abrir o SQLite {self._caminho}: {erro}") from erro

    def _gravar(self) -> None:
        """Grava a fotografia dos dados em uma transação (modo demo local)."""
        conexao = None
        try:
            conexao = self._abrir()
            with conexao:
                # ON DELETE CASCADE mantém as relações entre empresas e CNAEs.
                for tabela in ("empresa_cnae_secundario", "empresa", "perfil", "prospeccao",
                               "empresa_usuaria", "produto", "configuracao"):
                    conexao.execute(f"DELETE FROM {tabela}")

                conexao.executemany(
                    "INSERT INTO empresa (cnpj, cnae_principal, porte, municipio_ibge, "
                    "situacao_cadastral, capital_social, latitude, longitude, dados) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    [
                        (e.cnpj, e.cnae_principal, e.porte, e.municipio_ibge,
                         e.situacao_cadastral, e.capital_social, e.latitude, e.longitude,
                         self._codificar(e.to_dict()))
                        for e in self._empresas.values()
                    ],
                )
                conexao.executemany(
                    "INSERT INTO empresa_cnae_secundario (cnpj, cnae) VALUES (?, ?)",
                    [
                        (e.cnpj, cnae)
                        for e in self._empresas.values()
                        for cnae in dict.fromkeys(e.cnaes_secundarios)
                    ],
                )
                for tabela, colecao in (
                    ("perfil", self._perfis),
                    ("prospeccao", self._prospeccoes),
                    ("empresa_usuaria", self._empresas_usuarias),
                    ("produto", self._produtos),
                ):
                    conexao.executemany(
                        f"INSERT INTO {tabela} (id, dados) VALUES (?, ?)",
                        [(id_, self._codificar(item.to_dict())) for id_, item in colecao.items()],
                    )
                conexao.executemany(
                    "INSERT INTO configuracao (chave, valor) VALUES (?, ?)",
                    [(chave, str(getattr(self, atributo))) for chave, atributo in (
                        ("proximo_id_perfil", "_proximo_id_perfil"),
                        ("proximo_id_prospeccao", "_proximo_id_prospeccao"),
                        ("proximo_id_empresa_usuaria", "_proximo_id_empresa_usuaria"),
                        ("proximo_id_produto", "_proximo_id_produto"),
                    )],
                )
        except (sqlite3.Error, OSError, ValueError, TypeError) as erro:
            raise PersistenciaError(f"Não foi possível gravar o SQLite {self._caminho}: {erro}") from erro
        finally:
            if conexao is not None:
                conexao.close()

    def buscar_candidatas(
        self, perfil: Perfil, cnpj_excluir: Optional[str] = None, limite: int = 200
    ) -> list[Empresa]:
        """A consulta SQL, e não uma lista simulada, alimenta o recomendador."""
        cnaes = list(perfil.cnaes_desejados)
        if not cnaes or limite <= 0:
            return []

        marcadores = ", ".join("?" for _ in cnaes)
        consulta = f"""
            SELECT e.dados FROM empresa AS e
            WHERE e.situacao_cadastral = 2
              AND (e.cnae_principal IN ({marcadores})
                   OR EXISTS (
                       SELECT 1 FROM empresa_cnae_secundario AS s
                        WHERE s.cnpj = e.cnpj AND s.cnae IN ({marcadores})
                   ))
              AND (? IS NULL OR e.cnpj <> ?)
              AND COALESCE(e.capital_social, 0) >= ?
            ORDER BY
                (e.cnae_principal IN ({marcadores})) DESC,
                (e.porte = ?) DESC,
                (e.municipio_ibge = ?) DESC,
                (e.latitude IS NOT NULL AND e.longitude IS NOT NULL) DESC,
                e.cnpj DESC
            LIMIT ?
        """
        params = (
            *cnaes, *cnaes, cnpj_excluir, cnpj_excluir, perfil.capital_minimo,
            *cnaes, perfil.porte_desejado, perfil.municipio_alvo_ibge, int(limite),
        )
        try:
            conexao = self._abrir()
            try:
                linhas = conexao.execute(consulta, params).fetchall()
                return [Empresa.from_dict(json.loads(linha[0])) for linha in linhas]
            finally:
                conexao.close()
        except (sqlite3.Error, ValueError, TypeError) as erro:
            raise PersistenciaError(f"Falha ao consultar empresas SQLite: {erro}") from erro
