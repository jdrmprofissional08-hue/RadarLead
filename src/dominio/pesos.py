"""Objeto de valor para os pesos de classificação do perfil."""

from __future__ import annotations

import math
from dataclasses import dataclass

from src.dominio.entidade import EntidadeDominio
from src.excecoes import PerfilInvalidoError


def _inteiro_se_redondo(valor: float):
    """50.0 -> 50; 33.33 continua 33.33."""
    return int(valor) if float(valor).is_integer() else valor


@dataclass
class PesosClassificacao(EntidadeDominio):
    """Encapsula os pesos de segmento (CNAE), porte e localização (soma = 100)."""

    segmento: float = 50
    porte: float = 25
    localizacao: float = 25

    def __post_init__(self):
        super().__post_init__()
        self._validar(self.segmento, self.porte, self.localizacao)
        object.__setattr__(self, "segmento", _inteiro_se_redondo(self.segmento))
        object.__setattr__(self, "porte", _inteiro_se_redondo(self.porte))
        object.__setattr__(self, "localizacao", _inteiro_se_redondo(self.localizacao))
        object.__setattr__(self, "_validado", True)

    def __setattr__(self, nome: str, valor) -> None:
        if not getattr(self, "_validado", False) or nome == "_validado":
            super().__setattr__(nome, valor)
            return
        seg = valor if nome == "segmento" else self.segmento
        por = valor if nome == "porte" else self.porte
        loc = valor if nome == "localizacao" else self.localizacao
        self._validar(seg, por, loc)
        valor = _inteiro_se_redondo(valor)
        super().__setattr__(nome, valor)

    @staticmethod
    def _validar(segmento, porte, localizacao) -> None:
        campos = {
            "Peso do segmento": segmento,
            "Peso do porte": porte,
            "Peso da localização": localizacao,
        }
        for rotulo, valor in campos.items():
            if isinstance(valor, bool) or not isinstance(valor, (int, float)):
                raise PerfilInvalidoError(
                    f"{rotulo} deve ser um número, recebido: {valor!r}"
                )
            if not math.isfinite(valor) or not 0 <= valor <= 100:
                raise PerfilInvalidoError(
                    f"{rotulo} deve estar entre 0 e 100, recebido: {valor!r}"
                )
            if round(valor, 2) != valor:
                raise PerfilInvalidoError(
                    f"{rotulo} aceita no máximo 2 casas decimais, recebido: {valor!r}"
                )

        soma = sum(campos.values())
        if not math.isclose(soma, 100, rel_tol=0, abs_tol=1e-9):
            raise PerfilInvalidoError(
                f"A soma dos pesos deve ser 100, recebido: {soma!r}"
            )

    def como_proporcoes(self) -> tuple[float, float, float]:
        """Retorna os pesos normalizados no intervalo [0, 1] somando 1.0."""
        return (
            self.segmento / 100.0,
            self.porte / 100.0,
            self.localizacao / 100.0,
        )

    @property
    def identidade(self):
        return (self.segmento, self.porte, self.localizacao)

    def resumo(self) -> str:
        return (
            f"CNAE {self.segmento}%, porte {self.porte}%, "
            f"localização {self.localizacao}%"
        )

    def to_dict(self) -> dict:
        return {
            "peso_segmento": self.segmento,
            "peso_cnae": self.segmento,
            "peso_porte": self.porte,
            "peso_localizacao": self.localizacao,
        }

    @classmethod
    def from_dict(cls, dados: dict) -> "PesosClassificacao":
        if not isinstance(dados, dict):
            raise PerfilInvalidoError("Os pesos devem ser um dicionário")
        segmento = dados.get("peso_segmento", dados.get("peso_cnae", 50))
        return cls(
            segmento=segmento,
            porte=dados.get("peso_porte", 25),
            localizacao=dados.get("peso_localizacao", 25),
        )
