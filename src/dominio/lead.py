"""Lead: uma empresa recomendada, com pontuação, justificativas e status."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from src.dominio import validacao
from src.dominio.entidade import EntidadeDominio
from src.excecoes import DadosInvalidosError


class StatusLead(str, Enum):
    NOVO = "novo"
    CONTATADO = "contatado"
    CONVERTIDO = "convertido"
    DESCARTADO = "descartado"


@dataclass
class Lead(EntidadeDominio):
    cnpj: str
    razao_social: str
    pontuacao: float
    justificativas: list[str] = field(default_factory=list)
    status: StatusLead = StatusLead.NOVO
    # distância em linha reta até a origem da busca, informada pelo recomendador.
    # Só acompanha a resposta da prospecção: não é gravada no banco.
    distancia_km: Optional[float] = field(default=None, compare=False)
    origem_localizacao: Optional[str] = field(default=None, compare=False)
    precisao_localizacao: Optional[str] = field(default=None, compare=False)

    def __post_init__(self):
        super().__post_init__()
        try:
            self.cnpj = validacao.normalizar_cnpj(self.cnpj)
        except ValueError as erro:
            raise DadosInvalidosError(str(erro)) from erro
        self._validar_pontuacao(self.pontuacao)
        if not isinstance(self.razao_social, str):
            raise DadosInvalidosError("Razão social deve ser um texto")
        if isinstance(self.justificativas, str):
            self.justificativas = [self.justificativas]
        elif not isinstance(self.justificativas, (list, tuple)):
            raise DadosInvalidosError("Justificativas devem ser uma lista")
        else:
            self.justificativas = [str(j) for j in self.justificativas]
        try:
            self.status = StatusLead(self.status)
        except (ValueError, TypeError) as erro:
            raise DadosInvalidosError(
                f"Status de lead inválido: {self.status!r}"
            ) from erro
        if self.distancia_km is not None:
            self._validar_distancia(self.distancia_km)
        object.__setattr__(self, "_validado", True)

    def __setattr__(self, nome: str, valor) -> None:
        if not getattr(self, "_validado", False) or nome == "_validado":
            super().__setattr__(nome, valor)
            return
        if nome == "cnpj":
            try:
                valor = validacao.normalizar_cnpj(valor)
            except ValueError as erro:
                raise DadosInvalidosError(str(erro)) from erro
        elif nome == "pontuacao":
            self._validar_pontuacao(valor)
        elif nome == "status":
            try:
                valor = StatusLead(valor)
            except (ValueError, TypeError) as erro:
                raise DadosInvalidosError(f"Status de lead inválido: {valor!r}") from erro
        elif nome == "distancia_km" and valor is not None:
            self._validar_distancia(valor)
        elif nome == "justificativas":
            if not isinstance(valor, (list, tuple)):
                raise DadosInvalidosError("Justificativas devem ser uma lista")
            valor = [str(j) for j in valor]
        super().__setattr__(nome, valor)

    @staticmethod
    def _validar_pontuacao(pontuacao) -> None:
        if (
            isinstance(pontuacao, bool)
            or not isinstance(pontuacao, (int, float))
            or not math.isfinite(pontuacao)
        ):
            raise DadosInvalidosError(f"Pontuação inválida: {pontuacao!r}")
        if not 0 <= pontuacao <= 100:
            raise DadosInvalidosError(
                f"Pontuação deve estar entre 0 e 100, recebido: {pontuacao!r}"
            )

    @staticmethod
    def _validar_distancia(distancia) -> None:
        if (
            isinstance(distancia, bool)
            or not isinstance(distancia, (int, float))
            or not math.isfinite(distancia)
            or distancia < 0
        ):
            raise DadosInvalidosError(f"Distância inválida: {distancia!r}")

    def __lt__(self, outro: object) -> bool:
        if not isinstance(outro, Lead):
            return NotImplemented
        return self.pontuacao < outro.pontuacao

    @classmethod
    def de_recomendacao(cls, item: dict) -> "Lead":
        """Converte um item devolvido por Recomendador.recomendar() em Lead.

        Exige 'cnpj' e 'pontuacao'. 'razao_social' e 'justificativas' são
        opcionais. Levanta DadosInvalidosError se o item estiver fora do
        contrato.
        """
        if not isinstance(item, dict):
            raise DadosInvalidosError(
                f"Recomendação deve ser um dicionário, recebido: {item!r}"
            )

        for chave in ("cnpj", "pontuacao"):
            if chave not in item:
                raise DadosInvalidosError(
                    f"Recomendação sem o campo obrigatório '{chave}': {item!r}"
                )

        pontuacao = item["pontuacao"]
        if (
            isinstance(pontuacao, bool)
            or not isinstance(pontuacao, (int, float))
            or not math.isfinite(pontuacao)
        ):
            raise DadosInvalidosError(f"Pontuação inválida: {pontuacao!r}")
        if not 0 <= pontuacao <= 100:
            raise DadosInvalidosError(
                f"Pontuação deve estar entre 0 e 100, recebido: {pontuacao!r}"
            )

        justificativas = item.get("justificativas") or []
        if isinstance(justificativas, str):
            justificativas = [justificativas]
        if not isinstance(justificativas, (list, tuple)):
            raise DadosInvalidosError(
                f"Justificativas devem ser uma lista, recebido: {justificativas!r}"
            )

        try:
            cnpj = validacao.normalizar_cnpj(item["cnpj"])
        except ValueError as erro:
            raise DadosInvalidosError(str(erro)) from erro

        distancia = item.get("distancia_km")
        if (
            isinstance(distancia, bool)
            or not isinstance(distancia, (int, float))
            or not math.isfinite(distancia)
            or distancia < 0
        ):
            distancia = None  # opcional: valor ausente ou inválido vira "sem distância"

        return cls(
            cnpj=cnpj,
            razao_social=item.get("razao_social") or "",
            pontuacao=pontuacao,
            justificativas=[str(j) for j in justificativas],
            distancia_km=distancia,
            origem_localizacao=item.get("origem_localizacao"),
            precisao_localizacao=item.get("precisao_localizacao"),
        )

    @property
    def identidade(self):
        return self.cnpj

    def resumo(self) -> str:
        return f"{self.cnpj} - {self.razao_social} ({self.pontuacao:g} pontos)"

    def to_dict(self) -> dict:
        return {
            "cnpj": self.cnpj,
            "razao_social": self.razao_social,
            "pontuacao": self.pontuacao,
            "justificativas": list(self.justificativas),
            "status": StatusLead(self.status).value,
        }

    @classmethod
    def from_dict(cls, dados: dict) -> "Lead":
        """Recria um Lead a partir do formato de to_dict() (usado no JSON)."""
        lead = cls.de_recomendacao(dados)

        try:
            lead.status = StatusLead(dados.get("status", StatusLead.NOVO.value))
        except (ValueError, TypeError) as erro:
            raise DadosInvalidosError(
                f"Status de lead inválido: {dados.get('status')!r}"
            ) from erro

        return lead
