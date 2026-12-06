"""Testes do fluxo real de prospecção: busca filtrada, cache, CEP V2, centroide e top 25."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from src.api.app import criar_app
from src.api.recomendador_projeto import Fornecedor, RecomendadorDoProjeto
from src.dominio.empresa import Empresa
from src.dominio.empresa_usuaria import EmpresaUsuaria
from src.dominio.perfil import Perfil
from src.integracoes.cache_brasilapi import CacheBrasilAPI
from src.integracoes.centroides import obter_centroide
from src.persistencia.repositorio_memoria import RepositorioMemoria
from src.servicos.fonte_empresas_reais import FonteEmpresasReais
from src.servicos.servico_prospeccao import ServicoProspeccao
from src.servicos.sugestor_cnaes import sugerir_cnaes_por_modelo


def _empresa(
    cnpj: str,
    razao: str = "Empresa Real Ltda",
    cnae: str = "4711302",
    secundarios: list[str] | None = None,
    porte: int = 3,
    ibge: str = "5205109",
    cep: str = "75701000",
    lat: float | None = -18.1661,
    lon: float | None = -47.9444,
    situacao: int = 2,
) -> Empresa:
    return Empresa(
        cnpj=cnpj,
        razao_social=razao,
        cnae_principal=cnae,
        cnaes_secundarios=secundarios or [],
        porte=porte,
        municipio_ibge=ibge,
        cep=cep,
        latitude=lat,
        longitude=lon,
        situacao_cadastral=situacao,
    )


class TestProspeccaoReal(unittest.TestCase):

    def setUp(self):
        self.repo = RepositorioMemoria()
        self.usuaria = self.repo.salvar_empresa_usuaria_atual(
            EmpresaUsuaria(
                nome="Tech Catalão Sistemas",
                cnpj="11222333000181",
                email="contato@techcatalao.com.br",
            )
        )
        self.perfil = self.repo.salvar_perfil(
            Perfil(
                nome="Varejo e Tecnologia Catalão",
                cnaes_desejados=["4711302"],
                porte_desejado=3,
                municipio_alvo_ibge="5205109",
                empresa_usuaria_id=self.usuaria.id,
            )
        )

    def test_cenario_catalao_100km_exclui_propria_inativa_e_distante(self):
        self.repo.salvar_empresas([
            # Própria empresa usuária (deve ser excluída)
            _empresa("11222333000181", razao="Própria Empresa"),
            # Elegível em Catalão (0 km)
            _empresa("22222222000101", razao="Supermercado Catalão"),
            # Elegível por CNAE secundário em Ouvidor (~10 km)
            _empresa(
                "33333333000102",
                razao="Comércio Ouvidor",
                cnae="4781400",
                secundarios=["4711302"],
                ibge="5215504",
                cep="75715000",
                lat=-18.1981,
                lon=-47.8489,
            ),
            # Inativa (deve ser excluída)
            _empresa("44444444000103", razao="Inativa Catalão", situacao=8),
            # Goiânia (~215 km, fora do raio de 100 km)
            _empresa(
                "55555555000104",
                razao="Supermercado Goiânia",
                ibge="5208707",
                cep="74000000",
                lat=-16.6799,
                lon=-49.2550,
            ),
        ])

        fonte = FonteEmpresasReais(self.repo)
        recomendador = RecomendadorDoProjeto(
            Fornecedor(latitude=-18.1661, longitude=-47.9444, raio_km=100.0)
        )
        servico = ServicoProspeccao(self.repo, recomendador, fonte_empresas=fonte)
        prosp = servico.executar(self.perfil.id)

        cnpjs = [lead.cnpj for lead in prosp.leads]
        self.assertEqual(cnpjs, ["22222222000101", "33333333000102"])
        self.assertEqual(prosp.leads[0].pontuacao, 100)
        self.assertLessEqual(prosp.leads[1].distancia_km, 100.0)

    def test_enriquecimento_cep_v2_com_cache_e_limite_chamadas(self):
        self.repo.salvar_empresas([
            _empresa("22222222000101", cep="75701000", lat=None, lon=None),
            _empresa("33333333000102", cep="75702000", lat=None, lon=None),
        ])

        cliente = Mock()
        cliente.consultar_cep.side_effect = [
            {
                "cep": "75701000",
                "city": "Catalão",
                "state": "GO",
                "location": {"coordinates": {"latitude": -18.166, "longitude": -47.944}},
            },
            # Segundo CEP sem coordenadas: deve acionar fallback de centroide
            {
                "cep": "75702000",
                "city": "Catalão",
                "state": "GO",
                "location": {"coordinates": {}},
            },
        ]

        with tempfile.TemporaryDirectory() as pasta:
            cache = CacheBrasilAPI(Path(pasta) / "cache.json")
            fonte = FonteEmpresasReais(
                self.repo, cliente_api=cliente, cache=cache, limite_chamadas_externas=5
            )

            # 1ª execução: consulta BrasilAPI CEP V2
            empresas_1 = fonte(self.perfil)
            self.assertEqual(len(empresas_1), 2)
            self.assertEqual(cliente.consultar_cep.call_count, 2)
            self.assertEqual(empresas_1[0].origem_localizacao, "cep")
            self.assertEqual(empresas_1[0].precisao_localizacao, "aproximada_cep")
            self.assertEqual(empresas_1[1].origem_localizacao, "municipio_centroide")
            self.assertEqual(empresas_1[1].precisao_localizacao, "aproximada_municipio")

            # 2ª execução: 0 chamadas externas (tudo servido do cache)
            empresas_2 = fonte(self.perfil)
            self.assertEqual(len(empresas_2), 2)
            self.assertEqual(cliente.consultar_cep.call_count, 2)
            self.assertEqual(fonte.ultima_execucao["chamadas_cep_v2"], 0)
            self.assertGreaterEqual(fonte.ultima_execucao["cache_hits"], 1)

    def test_falha_brasilapi_faz_fallback_para_centroide(self):
        self.repo.salvar_empresa(
            _empresa("22222222000101", cep="75701999", lat=None, lon=None)
        )
        cliente = Mock()
        cliente.consultar_cep.side_effect = ConnectionError("HTTP 429")

        fonte = FonteEmpresasReais(self.repo, cliente_api=cliente)
        empresas = fonte(self.perfil)

        self.assertEqual(len(empresas), 1)
        self.assertEqual(empresas[0].origem_localizacao, "municipio_centroide")
        self.assertEqual(fonte.ultima_execucao["falhas_externas"], 1)
        self.assertEqual(fonte.ultima_execucao["fallback_centroide"], 1)

    def test_ranking_maximo_25_leads_e_ordenacao_deterministica(self):
        lote = [
            _empresa(f"{10000000 + i:08d}000100", razao=f"Empresa {i}")
            for i in range(30)
        ]
        self.repo.salvar_empresas(lote)

        recomendador = RecomendadorDoProjeto(
            Fornecedor(latitude=-18.1661, longitude=-47.9444, raio_km=100.0)
        )
        servico = ServicoProspeccao(self.repo, recomendador)
        prosp = servico.executar(self.perfil.id)

        self.assertEqual(len(prosp.leads), 25)
        self.assertEqual(prosp.leads[0].cnpj, "10000000000100")
        self.assertEqual(prosp.leads[-1].cnpj, "10000024000100")

    def test_sugestor_cnaes_e_rotas_api(self):
        sugestoes = sugerir_cnaes_por_modelo(
            "Empresa que oferece consultoria em tecnologia, sistemas e automação"
        )
        self.assertTrue(any(s["cnae"] == "4711302" for s in sugestoes))

        cliente = Mock()
        cliente.consultar_cnpj.return_value = {
            "cnpj": "11222333000181",
            "razao_social": "Tech Catalão Sistemas Ltda",
            "nome_fantasia": "Tech Catalão",
            "cnae_fiscal": 6204000,
            "codigo_porte": 3,
            "codigo_municipio_ibge": 5205109,
            "uf": "GO",
            "municipio": "Catalão",
            "cep": "75701000",
            "situacao_cadastral": 2,
        }
        cliente.consultar_cep.return_value = {
            "cep": "75701000",
            "city": "Catalão",
            "state": "GO",
            "location": {"coordinates": {"latitude": -18.1661, "longitude": -47.9444}},
        }

        app = criar_app(self.repo, RecomendadorDoProjeto(), cliente_api=cliente)
        http = app.test_client()

        resp_cnpj = http.get("/api/consulta-cnpj/11.222.333/0001-81")
        self.assertEqual(resp_cnpj.status_code, 200)
        dados = resp_cnpj.get_json()
        self.assertEqual(dados["razao_social"], "Tech Catalão Sistemas Ltda")
        self.assertEqual(dados["origem_localizacao"], "cep")

        resp_sug = http.post(
            "/api/sugerir-cnaes",
            data=json.dumps({"descricao": "consultoria em tecnologia e varejo"}),
            content_type="application/json",
        )
        self.assertEqual(resp_sug.status_code, 200)
        self.assertGreater(len(resp_sug.get_json()["sugestoes"]), 0)

    def test_centroide_catalao_disponivel(self):
        coords = obter_centroide("5205109")
        self.assertIsNotNone(coords)
        self.assertAlmostEqual(coords[0], -18.1661, places=2)


if __name__ == "__main__":
    unittest.main()
