"""Provedor simples de centroides municipais (catálogo local IBGE + fallback regional)."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Optional

from src.dominio import validacao

_RAIZ = Path(__file__).resolve().parents[2]
_CATALOGO_LOCAL = _RAIZ / "frontend" / ".dados-locais" / "coordenadas-municipios.json"

# Coordenadas de sedes municipais (IBGE) para fallback rápido quando o catálogo
# completo não estiver gerado localmente.
_CENTROIDES_BASE: dict[str, tuple[float, float]] = {
    "5205109": (-18.1661, -47.9444),  # Catalão - GO
    "5208707": (-16.6799, -49.2550),  # Goiânia - GO
    "5201108": (-16.3281, -48.9530),  # Anápolis - GO
    "5210109": (-17.7219, -48.1597),  # Ipameri - GO
    "5217401": (-17.3008, -48.2800),  # Pires do Rio - GO
    "5215504": (-18.1981, -47.8489),  # Ouvidor - GO
    "5221502": (-18.3536, -47.7833),  # Três Ranchos - GO
    "5208608": (-18.0108, -48.1408),  # Goiandira - GO
    "5206602": (-18.2631, -48.1511),  # Cumari - GO
    "5214804": (-18.0558, -48.2547),  # Nova Aurora - GO
    "5201207": (-18.3369, -48.2219),  # Anhanguera - GO
    "5206909": (-18.1508, -47.5625),  # Davinópolis - GO
    "5205901": (-18.1444, -48.5614),  # Corumbaíba - GO
    "5204508": (-17.7442, -48.6278),  # Caldas Novas - GO
    "5213806": (-17.7311, -49.1011),  # Morrinhos - GO
    "3170206": (-18.9186, -48.2772),  # Uberlândia - MG
    "3103504": (-18.6472, -48.1872),  # Araguari - MG
    "5300108": (-15.7939, -47.8828),  # Brasília - DF
    "3550308": (-23.5505, -46.6333),  # São Paulo - SP
}


@lru_cache(maxsize=1)
def _carregar_catalogo_local() -> dict[str, tuple[float, float]]:
    if not _CATALOGO_LOCAL.exists():
        return {}
    try:
        bruto = json.loads(_CATALOGO_LOCAL.read_text(encoding="utf-8"))
        if not isinstance(bruto, dict):
            return {}
        return {
            str(k): (float(v[0]), float(v[1]))
            for k, v in bruto.items()
            if isinstance(v, (list, tuple)) and len(v) == 2
        }
    except (OSError, json.JSONDecodeError, ValueError, TypeError):
        return {}


def obter_centroide(codigo_ibge: str) -> Optional[tuple[float, float]]:
    """Retorna (latitude, longitude) da sede municipal pelo código IBGE de 7 dígitos."""
    try:
        ibge = validacao.normalizar_ibge(codigo_ibge)
    except ValueError:
        return None

    catalogo = _carregar_catalogo_local()
    if ibge in catalogo:
        return catalogo[ibge]
    return _CENTROIDES_BASE.get(ibge)
