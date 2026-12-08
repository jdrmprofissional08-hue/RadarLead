"""Perfis em SQLite pequeno + catálogo massivo da Receita em SQLite separado.

Nunca insere a base de CNPJ no RepositorioSQLite de demonstração,
pois este regrava a fotografia integral dos objetos a cada operação.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Optional

from src.dominio.empresa import Empresa
from src.dominio.perfil import Perfil
from src.excecoes import EmpresaNaoEncontradaError, PersistenciaError
from src.persistencia.receita_db import conectar
from src.persistencia.repositorio_sqlite import RepositorioSQLite


class RepositorioSQLiteReceita(RepositorioSQLite):
    def __init__(self, arquivo_perfis: str | Path, arquivo_receita: str | Path):
        self._arquivo_receita = Path(arquivo_receita)
        if not self._arquivo_receita.is_file():
            raise PersistenciaError(
                f"Base real não existe: {arquivo_receita}. Execute scripts.receita_importar."
            )
        super().__init__(arquivo_perfis)

    def _abrir_receita(self):
        return conectar(self._arquivo_receita)

    @staticmethod
    def _empresa(linha: sqlite3.Row) -> Empresa:
        lat = linha['latitude']
        lon = linha['longitude']
        secundaria = (linha['cnaes_secundarios'] or '').split(',')
        return Empresa(
            cnpj=linha['cnpj'],
            razao_social=linha['razao_social'] or linha['nome_fantasia'] or f"CNPJ {linha['cnpj']}",
            cnae_principal=linha['cnae_principal'],
            cnaes_secundarios=[x for x in secundaria if x],
            porte=linha['porte'],
            municipio_ibge=linha['municipio_ibge'],
            cep=linha['cep'],
            latitude=lat,
            longitude=lon,
            situacao_cadastral=linha['situacao_cadastral'],
            natureza_juridica=linha['natureza_juridica'] if linha['natureza_juridica'] and linha['natureza_juridica'].isdigit() else None,
            capital_social=linha['capital_social'],
            origem_localizacao='cep' if lat is not None and lon is not None else None,
            precisao_localizacao='aproximada_cep' if lat is not None and lon is not None else None,
        )

    _CAMPOS = '''e.cnpj,e.razao_social,e.nome_fantasia,e.cnae_principal,e.porte,
        e.municipio_ibge,e.cep,e.situacao_cadastral,e.natureza_juridica,e.capital_social,
        g.latitude,g.longitude,
        (SELECT group_concat(s.cnae, ',') FROM empresa_receita_cnae s WHERE s.cnpj=e.cnpj) AS cnaes_secundarios'''

    def buscar_candidatas(self, perfil: Perfil, cnpj_excluir: Optional[str] = None, limite: int = 200) -> list[Empresa]:
        cnaes = list(dict.fromkeys(perfil.cnaes_desejados))
        if not cnaes or limite <= 0:
            return []
        marcadores = ','.join('?' for _ in cnaes)
        consulta = f'''
        WITH ids AS (
            SELECT cnpj FROM empresa_receita WHERE cnae_principal IN ({marcadores})
            UNION
            SELECT cnpj FROM empresa_receita_cnae WHERE cnae IN ({marcadores})
        )
        SELECT {self._CAMPOS}
        FROM ids JOIN empresa_receita e ON ids.cnpj=e.cnpj
        LEFT JOIN receita_cep_cache g ON g.cep=e.cep
        WHERE e.situacao_cadastral=2 AND e.razao_social IS NOT NULL
        AND (? IS NULL OR e.cnpj<>?) AND COALESCE(e.capital_social, 0)>=?
        ORDER BY (e.municipio_ibge=?) DESC,
                 (e.cnae_principal IN ({marcadores})) DESC,
                 (e.porte=?) DESC, e.cnpj ASC
        LIMIT ?
        '''
        parametros = [*cnaes, *cnaes, cnpj_excluir, cnpj_excluir,
                      perfil.capital_minimo, perfil.municipio_alvo_ibge,
                      *cnaes, perfil.porte_desejado, min(int(limite), 1500)]
        try:
            con = self._abrir_receita()
            try:
                con.row_factory = sqlite3.Row
                return [self._empresa(r) for r in con.execute(consulta, parametros)]
            finally:
                con.close()
        except (sqlite3.Error, ValueError, TypeError) as exc:
            raise PersistenciaError(f'Falha ao buscar candidatos na Receita: {exc}') from exc

    def buscar_empresa(self, cnpj: str) -> Empresa:
        try:
            return super().buscar_empresa(cnpj)
        except EmpresaNaoEncontradaError:
            pass
        consulta = f'''SELECT {self._CAMPOS} FROM empresa_receita e
                    LEFT JOIN receita_cep_cache g ON g.cep=e.cep WHERE e.cnpj=?'''
        con = self._abrir_receita()
        try:
            con.row_factory = sqlite3.Row
            linha = con.execute(consulta, (cnpj,)).fetchone()
            if linha is None:
                raise EmpresaNaoEncontradaError(f'Empresa {cnpj} não consta na base real')
            return self._empresa(linha)
        finally:
            con.close()

    def atualizar_coordenadas_cep(self, cep: str, latitude: float, longitude: float):
        if not (len(cep) == 8 and cep.isdigit() and -90 <= latitude <= 90 and -180 <= longitude <= 180):
            raise ValueError('CEP ou coordenadas inválidas')
        con = self._abrir_receita()
        try:
            with con:
                con.execute('''INSERT INTO receita_cep_cache VALUES (?, ?, ?, datetime('now'))
                               ON CONFLICT(cep) DO UPDATE SET latitude=excluded.latitude,
                               longitude=excluded.longitude, consultado_em=excluded.consultado_em''',
                            (cep, latitude, longitude))
        finally:
            con.close()
