"""Serviço de prospecção (BACK-03 e BACK-04).

Fluxo de executar(perfil_id):
    1. busca o perfil no repositório;
    2. obtém as empresas (do repositório, ou de uma fonte externa);
    3. chama o recomendador;
    4. converte as recomendações em Leads;
    5. salva e devolve a Prospeccao.
"""

import os

from typing import Callable, Optional

from src.dominio.empresa import Empresa
from src.dominio.lead import Lead
from src.dominio.perfil import Perfil
from src.dominio.prospeccao import Prospeccao
from src.excecoes import DadosInvalidosError, RadarLeadError, RecomendadorError
from src.persistencia.repositorio import Repositorio


class ServicoProspeccao:
    """
    recomendador: qualquer objeto com recomendar(empresas: list[dict],
        perfil: dict) -> list[dict] (contrato da classe Recomendador).
    fonte_empresas: opcional. Função que recebe o Perfil e devolve uma
        lista de Empresa. Será usada para plugar a BrasilAPI depois; sem
        ela, usa as empresas guardadas no repositório.
    """

    def __init__(
        self,
        repositorio: Repositorio,
        recomendador,
        fonte_empresas: Optional[Callable[[Perfil], list[Empresa]]] = None,
        limite_leads: int = 25,
    ):
        self._repositorio = repositorio
        self._recomendador = recomendador
        self._fonte_empresas = fonte_empresas
        self._limite_leads = limite_leads

    def executar(self, perfil_id: int) -> Prospeccao:
        perfil = self._repositorio.buscar_perfil(perfil_id)
        empresas = self._obter_empresas(perfil)
        recomendacoes = self._recomendar(empresas, perfil)
        leads = self._criar_leads(recomendacoes, self._limite_leads)

        if os.environ.get("RADARLEAD_GEO_DEMO_MUNICIPIO") == "1":
            for lead in leads:
                if lead.distancia_km is not None:
                    lead.justificativas.append(
                        "Distancia aproximada por CEP ou municipio; "
                        "nao representa o endereco exato da empresa."
                    )


        prospeccao = Prospeccao(
            perfil_id=perfil.id,
            leads=leads,
            total_empresas_avaliadas=len(empresas),
        )
        metadados_geo = {
            lead.cnpj: (lead.distancia_km, lead.origem_localizacao, lead.precisao_localizacao)
            for lead in leads
        }
        salva = self._repositorio.salvar_prospeccao(prospeccao)
        for lead in salva.leads:  # dados geográficos da execução não vão ao banco: reanexa à resposta
            dist, orig, prec = metadados_geo.get(lead.cnpj, (None, None, None))
            lead.distancia_km = dist
            lead.origem_localizacao = orig
            lead.precisao_localizacao = prec
        return salva

    def buscar(self, prospeccao_id: int) -> Prospeccao:
        """Levanta ProspeccaoNaoEncontradaError se o id não existir."""
        return self._repositorio.buscar_prospeccao(prospeccao_id)

    def listar(self, perfil_id: Optional[int] = None) -> list[Prospeccao]:
        return self._repositorio.listar_prospeccoes(perfil_id)

    # --- passos internos -----------------------------------------------

    def _obter_empresas(self, perfil: Perfil) -> list[Empresa]:
        # CIDADES_SEM_CEP: nenhuma consulta externa.
        if os.environ.get("RADARLEAD_LOCALIZACAO") == "municipio":
            if hasattr(self._repositorio, "buscar_candidatas"):
                empresas = list(self._repositorio.buscar_candidatas(perfil, limite=1500))
            else:
                empresas = list(self._repositorio.listar_empresas())
            print(f"[RadarLead/Cidades] {len(empresas)} candidatas. Cidade IBGE: {perfil.municipio_alvo_ibge}")
            return empresas
        # Usa a fonte configurada; se necessario, consulta a Receita.
        real = hasattr(self._repositorio, "_arquivo_receita")

        if self._fonte_empresas is not None:
            empresas = list(self._fonte_empresas(perfil))
        elif real:
            empresas = self._repositorio.buscar_candidatas(
                perfil, limite=150
            )
        else:
            empresas = self._repositorio.listar_empresas()

        if real and not empresas:
            empresas = self._repositorio.buscar_candidatas(
                perfil, limite=150
            )

        # Fallback exclusivamente para demonstracao local.
        if real and os.environ.get(
            "RADARLEAD_GEO_DEMO_MUNICIPIO", "0"
        ) == "1":
            pontos = {
                "5205109": (-18.1661, -47.9444),
                "5208707": (-16.6799, -49.2550),
                "5201108": (-16.3281, -48.9530),
                "5217401": (-17.3008, -48.2800),
            }

            aproximadas = 0

            for empresa in empresas:
                if (
                    empresa.latitude is not None
                    and empresa.longitude is not None
                ):
                    continue

                ponto = pontos.get(str(empresa.municipio_ibge))

                if ponto is not None:
                    empresa.latitude, empresa.longitude = ponto
                    aproximadas += 1

            com_geo = sum(
                e.latitude is not None
                and e.longitude is not None
                for e in empresas
            )

            print(
                f"[RadarLead] {len(empresas)} candidatas | "
                f"{com_geo} localizadas | "
                f"{aproximadas} referencias municipais aplicadas"
            )

        return empresas

    def _recomendar(self, empresas: list[Empresa], perfil: Perfil) -> list:
        try:
            resultado = self._recomendador.recomendar(
                [e.to_dict() for e in empresas], perfil.to_dict()
            )
        except RadarLeadError:
            raise
        except Exception as erro:
            raise RecomendadorError(
                f"O recomendador falhou: {erro}"
            ) from erro

        if not isinstance(resultado, list):
            raise RecomendadorError(
                "O recomendador deve devolver uma lista, "
                f"mas devolveu {type(resultado).__name__}"
            )

        return resultado

    @staticmethod
    def _criar_leads(recomendacoes: list, limite_leads: int = 25) -> list[Lead]:
        try:
            brutos = [Lead.de_recomendacao(item) for item in recomendacoes]
        except DadosInvalidosError as erro:
            raise RecomendadorError(
                f"Resposta do recomendador fora do contrato: {erro}"
            ) from erro

        leads: list[Lead] = []
        vistos: set[str] = set()
        for lead in brutos:
            if lead.cnpj not in vistos:
                vistos.add(lead.cnpj)
                leads.append(lead)

        # Maior pontuação primeiro; empate por menor distância, depois CNPJ.
        leads.sort(
            key=lambda lead: (
                -lead.pontuacao,
                lead.distancia_km if lead.distancia_km is not None else float("inf"),
                lead.cnpj,
            )
        )
        return leads[:limite_leads] if limite_leads and limite_leads > 0 else leads
