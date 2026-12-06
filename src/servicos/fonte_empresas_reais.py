"""Fonte de empresas reais: combina busca filtrada no banco, cache e BrasilAPI CEP V2."""

from __future__ import annotations

import logging
import re
from typing import Callable, Optional

from src.dominio.empresa import Empresa
from src.dominio.perfil import Perfil
from src.excecoes import EmpresaUsuariaNaoEncontradaError, RadarLeadError
from src.integracoes.brasilapi import ClienteBrasilAPI
from src.integracoes.cache_brasilapi import CacheBrasilAPI
from src.integracoes.centroides import obter_centroide
from src.integracoes.normalizador import Normalizador
from src.persistencia.repositorio import Repositorio

_logger = logging.getLogger(__name__)


class FonteEmpresasReais:
    """Seleciona candidatas no repositório e enriquece coordenadas seletivamente."""

    def __init__(
        self,
        repositorio: Repositorio,
        cliente_api: Optional[ClienteBrasilAPI] = None,
        normalizador: Optional[Normalizador] = None,
        cache: Optional[CacheBrasilAPI] = None,
        provedor_centroide: Optional[Callable[[str], Optional[tuple[float, float]]]] = None,
        limite_banco: int = 150,
        limite_chamadas_externas: int = 15,
    ):
        self._repositorio = repositorio
        self._cliente = cliente_api or ClienteBrasilAPI(timeout=8)
        self._normalizador = normalizador or Normalizador()
        self._cache = cache or CacheBrasilAPI()
        self._provedor_centroide = provedor_centroide or obter_centroide
        self._limite_banco = limite_banco
        self._limite_externo = limite_chamadas_externas
        self.ultima_execucao: dict = {}

    def __call__(self, perfil: Perfil) -> list[Empresa]:
        cnpj_usuaria = self._cnpj_empresa_usuaria()
        candidatas = self._repositorio.buscar_candidatas(
            perfil,
            cnpj_excluir=cnpj_usuaria,
            limite=self._limite_banco,
        )

        metricas = {
            "candidatas_banco": len(candidatas),
            "cache_hits": 0,
            "chamadas_cep_v2": 0,
            "fallback_centroide": 0,
            "falhas_externas": 0,
        }

        deduplicadas: list[Empresa] = []
        vistos: set[str] = set()
        for empresa in candidatas:
            if empresa.cnpj in vistos:
                continue
            vistos.add(empresa.cnpj)
            self._garantir_localizacao(empresa, metricas)
            deduplicadas.append(empresa)

        self.ultima_execucao = metricas
        _logger.info("Prospecção real: %s", metricas)
        return deduplicadas

    def _cnpj_empresa_usuaria(self) -> Optional[str]:
        try:
            return self._repositorio.buscar_empresa_usuaria_atual().cnpj
        except (EmpresaUsuariaNaoEncontradaError, RadarLeadError):
            return None

    def _garantir_localizacao(self, empresa: Empresa, metricas: dict) -> None:
        if empresa.latitude is not None and empresa.longitude is not None:
            if not empresa.origem_localizacao:
                empresa.origem_localizacao = "cep"
            if not empresa.precisao_localizacao:
                empresa.precisao_localizacao = "aproximada_cep"
            return

        cep = re.sub(r"\D", "", str(empresa.cep or ""))
        if len(cep) == 8:
            coords = self._buscar_cep_com_cache(cep, metricas)
            if coords is not None:
                empresa.latitude, empresa.longitude = coords
                empresa.origem_localizacao = "cep"
                empresa.precisao_localizacao = "aproximada_cep"
                return

        centroide = self._provedor_centroide(empresa.municipio_ibge)
        if centroide is not None:
            empresa.latitude = float(centroide[0])
            empresa.longitude = float(centroide[1])
            empresa.origem_localizacao = "municipio_centroide"
            empresa.precisao_localizacao = "aproximada_municipio"
            metricas["fallback_centroide"] += 1
        else:
            empresa.origem_localizacao = "nao_informada"
            empresa.precisao_localizacao = "desconhecida"

    def _buscar_cep_com_cache(
        self, cep: str, metricas: dict
    ) -> Optional[tuple[float, float]]:
        em_cache = self._cache.obter("cep", cep)
        if em_cache is not None:
            metricas["cache_hits"] += 1
            lat, lon = em_cache.get("latitude"), em_cache.get("longitude")
            return (float(lat), float(lon)) if lat is not None and lon is not None else None

        if metricas["chamadas_cep_v2"] >= self._limite_externo:
            return None

        metricas["chamadas_cep_v2"] += 1
        try:
            bruto = self._cliente.consultar_cep(cep)
            endereco = self._normalizador.normalizar_cep(bruto)
            self._cache.salvar("cep", cep, endereco)
            lat, lon = endereco.get("latitude"), endereco.get("longitude")
            if lat is not None and lon is not None:
                atualizar = getattr(self._repositorio, "atualizar_coordenadas_cep", None)
                if callable(atualizar):
                    try:
                        atualizar(cep, float(lat), float(lon))
                    except RadarLeadError:
                        pass
                return float(lat), float(lon)
        except (ValueError, ConnectionError) as erro:
            metricas["falhas_externas"] += 1
            _logger.warning("Falha ao consultar CEP %s na BrasilAPI: %s", cep, erro)
        return None
