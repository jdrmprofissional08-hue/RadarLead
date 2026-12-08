"""Testes do backend SQLite. Executar: python -m unittest tests.testes_repositorio_sqlite"""

import tempfile
import unittest
from pathlib import Path

from src.dominio.empresa import Empresa
from src.dominio.perfil import Perfil
from src.persistencia.repositorio_sqlite import RepositorioSQLite


class TesteSQLite(unittest.TestCase):
    def test_persistencia_e_filtro_cnae_secundario(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "teste.sqlite3"
            repo = RepositorioSQLite(caminho)
            perfil = repo.salvar_perfil(Perfil(
                nome="Frutaria", cnaes_desejados=["5611201"],
                porte_desejado=1, municipio_alvo_ibge="5208707",
            ))
            repo.salvar_empresas([
                Empresa(
                    cnpj="12345678000190", razao_social="Restaurante Teste",
                    cnae_principal="4711302", cnaes_secundarios=["5611201"],
                    porte=1, municipio_ibge="5208707", cep="74000000",
                    latitude=-16.68, longitude=-49.25, situacao_cadastral=2,
                ),
                Empresa(
                    cnpj="22345678000190", razao_social="Empresa Inativa",
                    cnae_principal="5611201", porte=1, municipio_ibge="5208707",
                    cep="74000000", latitude=-16.68, longitude=-49.25,
                    situacao_cadastral=8,
                ),
            ])
            resultado = repo.buscar_candidatas(perfil)
            self.assertEqual([e.cnpj for e in resultado], ["12345678000190"])
            # Reinicia: os dados vieram do arquivo SQLite, não do estado em memória.
            repo2 = RepositorioSQLite(caminho)
            self.assertEqual(len(repo2.listar_empresas()), 2)
            self.assertEqual(repo2.buscar_perfil(perfil.id).nome, "Frutaria")
            self.assertEqual(repo2.buscar_candidatas(repo2.buscar_perfil(perfil.id))[0].cnpj,
                             "12345678000190")


if __name__ == "__main__":
    unittest.main()
