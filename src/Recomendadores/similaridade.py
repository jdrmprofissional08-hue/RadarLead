"""Recomendador baseado em k-vizinhos mais próximos (KNN) em Python puro."""

from __future__ import annotations

import math

from src.dominio.pesos import PesosClassificacao
from src.excecoes import PerfilInvalidoError
from src.Recomendadores.base import Recomendador


class RecomendadorKNN(Recomendador):
    """KNN supervisionado em Python puro: aprende com histórico de conversões.

    Distância categórica ponderada (Hamming ponderada) entre uma empresa
    candidata ``a`` e uma empresa histórica ``b`` sobre os atributos
    ``(cnae_principal, porte, municipio_ibge)``:

        d(a, b) = w_cnae * I(a.cnae != b.cnae)
                + w_porte * I(a.porte != b.porte)
                + w_loc * I(a.ibge != b.ibge)

    onde ``w_cnae + w_porte + w_loc = 1.0`` e ``I(cond)`` vale 1 se a condição
    for verdadeira e 0 caso contrário. Desempates entre vizinhos com mesma
    distância são resolvidos deterministicamente pelo CNPJ em ordem crescente.
    """

    def __init__(self, historico=None, k: int = 3):
        if type(k) is not int or k < 1:
            raise ValueError("k deve ser um inteiro positivo")

        self.k = k
        self.historico: list[dict] = []

        if historico is not None:
            self.treinar(historico)

    @staticmethod
    def _codigo(valor, tamanho: int, nome: str) -> str:
        if isinstance(valor, bool) or not isinstance(valor, (int, str)):
            raise ValueError(f"{nome} inválido")

        texto = str(valor).strip()

        if not texto or not texto.isdigit() or len(texto) > tamanho:
            raise ValueError(f"{nome} inválido")

        return texto.zfill(tamanho)

    @classmethod
    def _preparar_empresa(cls, empresa: dict) -> dict:
        if not isinstance(empresa, dict):
            raise ValueError("Empresa deve ser um dicionário")

        porte = empresa.get("porte")

        if type(porte) is not int or porte not in (0, 1, 3, 5):
            raise ValueError("Porte empresarial inválido")

        return {
            "cnpj": cls._codigo(empresa.get("cnpj"), 14, "CNPJ"),
            "razao_social": empresa.get("razao_social") or "",
            "cnae_principal": cls._codigo(
                empresa.get("cnae_principal"), 7, "CNAE"
            ),
            "porte": str(porte),
            "municipio_ibge": cls._codigo(
                empresa.get("municipio_ibge"), 7, "IBGE"
            ),
        }

    @staticmethod
    def _pesos(perfil: dict) -> tuple[float, float, float]:
        if not isinstance(perfil, dict):
            raise ValueError("Perfil deve ser um dicionário")

        segmento = perfil.get("peso_cnae", perfil.get("peso_segmento", 50))
        porte = perfil.get("peso_porte", 25)
        localizacao = perfil.get("peso_localizacao", 25)

        try:
            pesos_obj = PesosClassificacao(
                segmento=segmento,
                porte=porte,
                localizacao=localizacao,
            )
        except PerfilInvalidoError as erro:
            raise ValueError(str(erro)) from erro

        return pesos_obj.como_proporcoes()

    @staticmethod
    def _atributos(empresa: dict) -> tuple[str, str, str]:
        return (
            empresa["cnae_principal"],
            empresa["porte"],
            empresa["municipio_ibge"],
        )

    @classmethod
    def calcular_distancia(
        cls,
        candidata: dict,
        historica: dict,
        proporcoes: tuple[float, float, float],
    ) -> float:
        """Calcula a distância categórica ponderada no intervalo [0.0, 1.0]."""
        atributos_a = cls._atributos(candidata)
        atributos_b = cls._atributos(historica)
        distancia = sum(
            peso for peso, a, b in zip(proporcoes, atributos_a, atributos_b) if a != b
        )
        return round(float(distancia), 9)

    def treinar(self, historico: list) -> None:
        if not isinstance(historico, list):
            raise ValueError("Histórico deve ser uma lista")

        novos = []
        vistos = set()

        for item in historico:
            empresa = self._preparar_empresa(item)

            if type(item.get("converteu")) is not bool:
                raise ValueError("Histórico exige 'converteu' booleano")

            if empresa["cnpj"] in vistos:
                raise ValueError("CNPJ repetido no histórico")

            vistos.add(empresa["cnpj"])
            empresa["converteu"] = item["converteu"]
            novos.append(empresa)

        self.historico = novos

    def recomendar(self, empresas: list, perfil: dict) -> list:
        if not isinstance(empresas, list):
            raise ValueError("Empresas deve ser uma lista")

        proporcoes = self._pesos(perfil)

        if not empresas:
            return []

        if not self.historico:
            raise ValueError("KNN exige histórico rotulado de conversões")

        resultados = []

        for item in empresas:
            candidata = self._preparar_empresa(item)

            # Exclui a própria empresa do histórico para evitar viés de auto-match.
            treino = [
                h for h in self.historico if h["cnpj"] != candidata["cnpj"]
            ]

            if not treino:
                raise ValueError(
                    "Sem vizinhos históricos independentes para esta empresa"
                )

            distancias_ordenadas = sorted(
                (
                    (
                        self.calcular_distancia(candidata, h, proporcoes),
                        h["cnpj"],
                        h,
                    )
                    for h in treino
                ),
                key=lambda par: (par[0], par[1]),
            )

            quantidade = min(self.k, len(distancias_ordenadas))
            vizinhos = distancias_ordenadas[:quantidade]
            distancia_minima = vizinhos[0][0]
            positivos = sum(1 for _, _, vizinho in vizinhos if vizinho["converteu"])
            pontuacao = round(100.0 * positivos / quantidade, 2)
            if pontuacao.is_integer():
                pontuacao = int(pontuacao)

            resultados.append(
                (
                    -pontuacao,
                    distancia_minima,
                    candidata["cnpj"],
                    {
                        "cnpj": candidata["cnpj"],
                        "razao_social": candidata["razao_social"],
                        "pontuacao": pontuacao,
                        "justificativas": [
                            f"KNN: {positivos} de {quantidade} vizinhos converteram",
                            f"Distância categórica mínima: {distancia_minima:.2f}",
                        ],
                    },
                )
            )

        resultados.sort(key=lambda item: (item[0], item[1], item[2]))
        return [item[3] for item in resultados]
