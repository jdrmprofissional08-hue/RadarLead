"""Perfil: o que o usuário procura em um cliente."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional

from src.dominio import validacao
from src.dominio.entidade import EntidadePersistida
from src.dominio.pesos import PesosClassificacao, _inteiro_se_redondo
from src.excecoes import PerfilInvalidoError


# códigos de porte da Receita Federal usados pelo esquema e pelo recomendador
PORTES_VALIDOS = (0, 1, 3, 5)


@dataclass
class Perfil(EntidadePersistida):
    nome: str
    cnaes_desejados: list[str]
    porte_desejado: int
    municipio_alvo_ibge: str
    peso_segmento: float = 50
    peso_porte: float = 25
    peso_localizacao: float = 25
    capital_minimo: float = 0
    empresa_usuaria_id: Optional[int] = None
    id: Optional[int] = None
    produto_id: Optional[int] = None

    def __post_init__(self):
        super().__post_init__()
        try:
            self._aplicar_validacoes()
        except ValueError as erro:
            raise PerfilInvalidoError(str(erro)) from erro
        object.__setattr__(self, "_validado", True)

    def _aplicar_validacoes(self) -> None:
        nome = validacao.validar_texto(self.nome, "Nome do perfil")

        if not isinstance(self.cnaes_desejados, (list, tuple)) or not self.cnaes_desejados:
            raise ValueError("Informe ao menos um CNAE desejado")

        cnaes = list(dict.fromkeys(
            validacao.normalizar_cnae(c) for c in self.cnaes_desejados
        ))

        porte = validacao.validar_inteiro(self.porte_desejado, "Porte desejado")
        if porte not in PORTES_VALIDOS:
            raise ValueError(
                "Porte desejado deve ser 0 (não informado), 1 (microempresa), "
                f"3 (pequeno porte) ou 5 (demais); recebido: {porte}"
            )

        municipio = validacao.normalizar_ibge(self.municipio_alvo_ibge)

        produto_id = self.produto_id
        if produto_id is not None:
            produto_id = validacao.validar_inteiro(produto_id, "Produto do perfil")

        pesos_obj = PesosClassificacao(
            segmento=self.peso_segmento,
            porte=self.peso_porte,
            localizacao=self.peso_localizacao,
        )
        self._validar_capital_minimo(self.capital_minimo)

        empresa_usuaria_id = self.empresa_usuaria_id
        if empresa_usuaria_id is not None:
            empresa_usuaria_id = validacao.validar_inteiro(
                empresa_usuaria_id, "Id da empresa usuária"
            )

        object.__setattr__(self, "nome", nome)
        object.__setattr__(self, "cnaes_desejados", cnaes)
        object.__setattr__(self, "porte_desejado", porte)
        object.__setattr__(self, "municipio_alvo_ibge", municipio)
        object.__setattr__(self, "produto_id", produto_id)
        object.__setattr__(self, "peso_segmento", pesos_obj.segmento)
        object.__setattr__(self, "peso_porte", pesos_obj.porte)
        object.__setattr__(self, "peso_localizacao", pesos_obj.localizacao)
        object.__setattr__(self, "empresa_usuaria_id", empresa_usuaria_id)

    def __setattr__(self, nome: str, valor) -> None:
        if not getattr(self, "_validado", False):
            super().__setattr__(nome, valor)
            return

        if nome == "_validado":
            super().__setattr__(nome, valor)
            return

        try:
            if nome == "nome":
                valor = validacao.validar_texto(valor, "Nome do perfil")
            elif nome == "cnaes_desejados":
                if not isinstance(valor, (list, tuple)) or not valor:
                    raise ValueError("Informe ao menos um CNAE desejado")
                valor = list(dict.fromkeys(
                    validacao.normalizar_cnae(c) for c in valor
                ))
            elif nome == "porte_desejado":
                valor = validacao.validar_inteiro(valor, "Porte desejado")
                if valor not in PORTES_VALIDOS:
                    raise ValueError(
                        "Porte desejado deve ser 0 (não informado), 1 (microempresa), "
                        f"3 (pequeno porte) ou 5 (demais); recebido: {valor}"
                    )
            elif nome == "municipio_alvo_ibge":
                valor = validacao.normalizar_ibge(valor)
            elif nome in ("peso_segmento", "peso_porte", "peso_localizacao"):
                seg = valor if nome == "peso_segmento" else self.peso_segmento
                por = valor if nome == "peso_porte" else self.peso_porte
                loc = valor if nome == "peso_localizacao" else self.peso_localizacao
                PesosClassificacao(segmento=seg, porte=por, localizacao=loc)
                valor = _inteiro_se_redondo(valor)
            elif nome == "capital_minimo":
                self._validar_capital_minimo(valor)
            elif nome in ("id", "produto_id", "empresa_usuaria_id"):
                if valor is not None:
                    valor = validacao.validar_inteiro(valor, nome)
        except ValueError as erro:
            raise PerfilInvalidoError(str(erro)) from erro

        super().__setattr__(nome, valor)

    def atualizar_pesos(
        self, peso_segmento: float, peso_porte: float, peso_localizacao: float
    ) -> None:
        """Atualiza os três pesos atomicamente garantindo soma = 100."""
        pesos_obj = PesosClassificacao(
            segmento=peso_segmento,
            porte=peso_porte,
            localizacao=peso_localizacao,
        )
        object.__setattr__(self, "peso_segmento", pesos_obj.segmento)
        object.__setattr__(self, "peso_porte", pesos_obj.porte)
        object.__setattr__(self, "peso_localizacao", pesos_obj.localizacao)

    @property
    def pesos(self) -> PesosClassificacao:
        """Objeto de valor com os pesos validados do perfil."""
        return PesosClassificacao(
            segmento=self.peso_segmento,
            porte=self.peso_porte,
            localizacao=self.peso_localizacao,
        )

    @property
    def peso_cnae(self) -> float:
        """Nome antigo de peso_segmento (o recomendador ainda usa este nome)."""
        return self.peso_segmento

    @staticmethod
    def _validar_capital_minimo(valor):
        if isinstance(valor, bool) or not isinstance(valor, (int, float)):
            raise ValueError(f"Capital mínimo deve ser um número, recebido: {valor!r}")
        if not math.isfinite(valor) or valor < 0:
            raise ValueError(f"Capital mínimo não pode ser negativo, recebido: {valor!r}")

    def resumo(self) -> str:
        return self.nome

    def to_dict(self) -> dict:
        """Formato esperado pelos recomendadores (chaves do contrato do José)."""
        return {
            "id": self.id,
            "nome": self.nome,
            "cnaes_desejados": list(self.cnaes_desejados),
            "porte_desejado": self.porte_desejado,
            "municipio_alvo_ibge": self.municipio_alvo_ibge,
            "peso_segmento": self.peso_segmento,
            "peso_cnae": self.peso_segmento,  # nome do contrato antigo
            "peso_porte": self.peso_porte,
            "peso_localizacao": self.peso_localizacao,
            "capital_minimo": self.capital_minimo,
            "empresa_usuaria_id": self.empresa_usuaria_id,
            "produto_id": self.produto_id,
        }

    @classmethod
    def from_dict(cls, dados: dict) -> "Perfil":
        """Recria um Perfil a partir do formato de to_dict() (usado no JSON)."""
        obrigatorios = (
            "nome", "cnaes_desejados", "porte_desejado", "municipio_alvo_ibge"
        )

        if not isinstance(dados, dict):
            raise PerfilInvalidoError("Os dados do perfil devem ser um dicionário")

        faltando = [chave for chave in obrigatorios if chave not in dados]
        if faltando:
            raise PerfilInvalidoError(f"Campos obrigatórios ausentes: {faltando}")

        try:
            perfil_id = (
                None if dados.get("id") is None
                else validacao.validar_inteiro(dados["id"], "Id do perfil")
            )
        except ValueError as erro:
            raise PerfilInvalidoError(str(erro)) from erro

        return cls(
            nome=dados["nome"],
            cnaes_desejados=dados["cnaes_desejados"],
            porte_desejado=dados["porte_desejado"],
            municipio_alvo_ibge=dados["municipio_alvo_ibge"],
            # aceita o nome novo (peso_segmento) e o antigo (peso_cnae)
            peso_segmento=dados.get("peso_segmento", dados.get("peso_cnae", 50)),
            peso_porte=dados.get("peso_porte", 25),
            peso_localizacao=dados.get("peso_localizacao", 25),
            capital_minimo=dados.get("capital_minimo", 0),
            empresa_usuaria_id=dados.get("empresa_usuaria_id"),
            id=perfil_id,
            produto_id=dados.get("produto_id"),
        )
