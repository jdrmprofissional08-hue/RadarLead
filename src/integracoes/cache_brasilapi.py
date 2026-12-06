"""Cache simples para evitar consultas repetidas de CNPJ e CEP na BrasilAPI."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from threading import Lock
from typing import Optional


class CacheBrasilAPI:
    """Armazena respostas normalizadas de CNPJ/CEP em memória e opcionalmente em JSON."""

    def __init__(
        self,
        caminho_arquivo: Optional[str | Path] = None,
        ttl_dias: int = 30,
    ):
        self._caminho = Path(caminho_arquivo) if caminho_arquivo else None
        self._ttl = timedelta(days=ttl_dias)
        self._lock = Lock()
        self._dados: dict[str, dict] = {}
        if self._caminho and self._caminho.exists():
            self._carregar()

    def _chave(self, tipo: str, valor: str) -> str:
        return f"{tipo}:{valor}"

    def obter(self, tipo: str, valor: str) -> Optional[dict]:
        """Retorna os dados em cache se existirem e não estiverem expirados."""
        chave = self._chave(tipo, valor)
        with self._lock:
            registro = self._dados.get(chave)
            if not registro:
                return None
            try:
                consultado_em = datetime.fromisoformat(registro["consultado_em"])
            except (KeyError, ValueError, TypeError):
                return None
            if datetime.now() - consultado_em > self._ttl:
                self._dados.pop(chave, None)
                return None
            return dict(registro["dados"])

    def salvar(self, tipo: str, valor: str, dados: dict) -> None:
        """Grava uma entrada no cache com data/hora da consulta."""
        chave = self._chave(tipo, valor)
        with self._lock:
            self._dados[chave] = {
                "consultado_em": datetime.now().isoformat(),
                "dados": dict(dados),
            }
            if self._caminho:
                self._persistir()

    def _carregar(self) -> None:
        try:
            conteudo = json.loads(self._caminho.read_text(encoding="utf-8"))
            if isinstance(conteudo, dict):
                self._dados = conteudo
        except (OSError, json.JSONDecodeError):
            self._dados = {}

    def _persistir(self) -> None:
        self._caminho.parent.mkdir(parents=True, exist_ok=True)
        temporario = self._caminho.with_suffix(".tmp")
        temporario.write_text(
            json.dumps(self._dados, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        temporario.replace(self._caminho)
