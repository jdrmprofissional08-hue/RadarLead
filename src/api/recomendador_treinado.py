"""Ativa o KNN existente ou o modo híbrido, SEM criar rótulos fictícios.

Treino exige conversões reais rotuladas em CSV, segmentadas por negócio.
Quando o híbrido não tem histórico, usa conteúdo e informa o motivo.
"""
from __future__ import annotations

import csv
import os
from pathlib import Path

from src.api.recomendador_projeto import Fornecedor, RecomendadorDoProjeto
from src.Recomendadores.classificador import ClassificadorPorConteudo
from src.Recomendadores.filtro_elegibilidade import FiltroElegibilidade
from src.Recomendadores.pipeline import RecomendadorComFiltro
from src.Recomendadores.hibrido import RecomendadorHibrido
from src.Recomendadores.similaridade import RecomendadorKNN
from src.excecoes import RecomendadorError
from src.servicos.segmentos_principais import PERFIS


class RecomendadorTreinado(RecomendadorDoProjeto):
    def __init__(self, fornecedor=None, *, modo='conteudo', historico_csv=None, k=3):
        super().__init__(fornecedor)
        if modo not in ('conteudo', 'hibrido', 'knn'):
            raise RecomendadorError('RADARLEAD_MODELO: escolha conteudo, hibrido ou knn')
        self.modo = modo
        self.historico_csv = historico_csv
        self.k = int(k)
        if self.k < 1:
            raise RecomendadorError('RADARLEAD_KNN_K deve ser positivo')

    def com_origem(self, latitude, longitude, raio_km=None):
        return RecomendadorTreinado(
            Fornecedor(latitude, longitude, self.fornecedor.raio_km if raio_km is None else raio_km),
            modo=self.modo, historico_csv=self.historico_csv, k=self.k,
        )

    def _segmento(self, perfil: dict) -> str:
        cnaes = set(perfil['cnaes_desejados'])
        escores = [(len(cnaes.intersection({c for c, _ in d['clientes']})), s)
                   for s, d in PERFIS.items()]
        escores.sort(reverse=True)
        if not escores or escores[0][0] == 0:
            raise RecomendadorError('Perfil sem CNAE de frutaria, marketing ou TI para treino KNN')
        if len(escores) > 1 and escores[0][0] == escores[1][0]:
            raise RecomendadorError('Perfil mistura CNAEs de mais de um ramo; separe o treino KNN')
        return escores[0][1]

    def _historico(self, perfil):
        if not self.historico_csv:
            return []
        caminho = Path(self.historico_csv)
        if not caminho.exists():
            return []
        segmento = self._segmento(perfil)
        with caminho.open(encoding='utf-8-sig', newline='') as file:
            leitor = csv.DictReader(file)
            exigidos = {'segmento','cnpj','cnae_principal','porte','municipio_ibge','converteu'}
            if not leitor.fieldnames or not exigidos.issubset(leitor.fieldnames):
                raise RecomendadorError(f'Histórico precisa das colunas: {sorted(exigidos)}')
            historico = []
            for item in leitor:
                if item['segmento'].strip().casefold() != segmento:
                    continue
                if item['converteu'].strip().lower() not in ('sim','nao'):
                    raise RecomendadorError('Conversão deve ser sim ou nao, somente casos já concluídos')
                historico.append({
                    'cnpj': item['cnpj'],
                    'cnae_principal': item['cnae_principal'],
                    'porte': int(item['porte']),
                    'municipio_ibge': item['municipio_ibge'],
                    'converteu': item['converteu'].strip().lower() == 'sim',
                })
            return historico

    def recomendar(self, empresas: list, perfil: dict) -> list:
        if os.environ.get("RADARLEAD_LOCALIZACAO") == "municipio":
            from src.Recomendadores.recomendador_municipal import recomendar_cidades
            return recomendar_cidades(empresas, perfil, limite=5)
        if self.modo == 'conteudo':
            return super().recomendar(empresas, perfil)
        historico = self._historico(perfil)
        if self.modo == 'knn':
            if len(historico) < self.k:
                raise RecomendadorError(
                    f'KNN exige pelo menos {self.k} conversões comerciais rotuladas ' 
                    f'para este segmento; existem {len(historico)}. '
                    'Use RADARLEAD_MODELO=hibrido enquanto não houver histórico.'
                )
            modelo = RecomendadorKNN(historico=historico, k=self.k)
        else:
            # Sem histórico, modelo híbrido explicitamente informa o fallback.
            modelo = RecomendadorHibrido(historico=historico, k=self.k, peso_conteudo=0.7)
        filtro = FiltroElegibilidade(
            cnaes_diretos=perfil['cnaes_desejados'], cnaes_relacionados=[],
            raio_max_km=self.fornecedor.raio_km,
        )
        pipeline = RecomendadorComFiltro(modelo, filtro, {
            'latitude': self.fornecedor.latitude,
            'longitude': self.fornecedor.longitude,
        })
        return pipeline.recomendar(empresas, perfil)
