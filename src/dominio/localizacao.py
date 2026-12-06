"""Objeto de valor para localização geográfica com origem e precisão explícitas."""

from __future__ import annotations

import math
from dataclasses import dataclass

from src.dominio.entidade import EntidadeDominio
from src.excecoes import DadosInvalidosError

RAIO_TERRA_KM = 6371.0

ORIGENS_LOCALIZACAO = (
    "cep",
    "municipio_centroide",
    "informada",
    "nao_informada",
)

PRECISOES_LOCALIZACAO = (
    "exata",
    "aproximada_cep",
    "aproximada_municipio",
    "desconhecida",
)


@dataclass
class LocalizacaoGeografica(EntidadeDominio):
    """Representa um ponto geográfico (latitude/longitude) e sua confiabilidade.

    Diferencia coordenadas exatas (ex.: via CEP/endereço) de aproximações
    (ex.: centróide municipal), evitando mascarar limitações geográficas.
    """

    latitude: float
    longitude: float
    origem: str = "informada"
    precisao: str = "exata"

    def __post_init__(self):
        super().__post_init__()
        self._validar_estado(
            self.latitude, self.longitude, self.origem, self.precisao
        )
        object.__setattr__(self, "latitude", float(self.latitude))
        object.__setattr__(self, "longitude", float(self.longitude))
        object.__setattr__(self, "_validado", True)

    def __setattr__(self, nome: str, valor) -> None:
        if not getattr(self, "_validado", False) or nome == "_validado":
            super().__setattr__(nome, valor)
            return
        lat = valor if nome == "latitude" else self.latitude
        lon = valor if nome == "longitude" else self.longitude
        origem = valor if nome == "origem" else self.origem
        precisao = valor if nome == "precisao" else self.precisao
        self._validar_estado(lat, lon, origem, precisao)
        if nome in ("latitude", "longitude"):
            valor = float(valor)
        super().__setattr__(nome, valor)

    @staticmethod
    def _validar_estado(latitude, longitude, origem, precisao) -> None:
        for rotulo, valor, minimo, maximo in (
            ("Latitude", latitude, -90.0, 90.0),
            ("Longitude", longitude, -180.0, 180.0),
        ):
            if (
                isinstance(valor, bool)
                or not isinstance(valor, (int, float))
                or not math.isfinite(valor)
            ):
                raise DadosInvalidosError(
                    f"{rotulo} deve ser um número finito, recebido: {valor!r}"
                )
            if not minimo <= float(valor) <= maximo:
                raise DadosInvalidosError(
                    f"{rotulo} fora do intervalo [{minimo}, {maximo}], recebido: {valor!r}"
                )

        if origem not in ORIGENS_LOCALIZACAO:
            raise DadosInvalidosError(
                f"Origem de localização inválida: {origem!r}"
            )
        if precisao not in PRECISOES_LOCALIZACAO:
            raise DadosInvalidosError(
                f"Precisão de localização inválida: {precisao!r}"
            )

    def eh_aproximada(self) -> bool:
        """Indica se a coordenada é uma aproximação (ex.: centróide municipal)."""
        return self.precisao != "exata"

    def distancia_km_ate(self, outra: "LocalizacaoGeografica") -> float:
        """Calcula a distância em linha reta (fórmula de Haversine) em km."""
        if not isinstance(outra, LocalizacaoGeografica):
            raise DadosInvalidosError(
                "O destino deve ser uma LocalizacaoGeografica"
            )

        lat1 = math.radians(self.latitude)
        lon1 = math.radians(self.longitude)
        lat2 = math.radians(outra.latitude)
        lon2 = math.radians(outra.longitude)

        delta_lat = lat2 - lat1
        delta_lon = lon2 - lon1

        a = (
            math.sin(delta_lat / 2) ** 2
            + math.cos(lat1) * math.cos(lat2) * math.sin(delta_lon / 2) ** 2
        )
        a = min(1.0, max(0.0, a))
        return round(2.0 * RAIO_TERRA_KM * math.asin(math.sqrt(a)), 2)

    @property
    def identidade(self):
        return (round(self.latitude, 6), round(self.longitude, 6), self.origem)

    def resumo(self) -> str:
        return f"({self.latitude:.4f}, {self.longitude:.4f}) [{self.origem}/{self.precisao}]"

    def to_dict(self) -> dict:
        return {
            "latitude": self.latitude,
            "longitude": self.longitude,
            "origem": self.origem,
            "precisao": self.precisao,
        }

    @classmethod
    def from_dict(cls, dados: dict) -> "LocalizacaoGeografica":
        if not isinstance(dados, dict):
            raise DadosInvalidosError("Localização deve ser um dicionário")
        if "latitude" not in dados or "longitude" not in dados:
            raise DadosInvalidosError(
                "Localização exige 'latitude' e 'longitude'"
            )
        return cls(
            latitude=dados["latitude"],
            longitude=dados["longitude"],
            origem=dados.get("origem", "informada"),
            precisao=dados.get("precisao", "exata"),
        )
