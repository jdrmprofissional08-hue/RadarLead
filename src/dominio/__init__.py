"""Camada de domínio do RadarLead."""

from src.dominio.empresa import Empresa
from src.dominio.empresa_usuaria import EmpresaUsuaria, Produto
from src.dominio.entidade import EntidadeDominio, EntidadePersistida
from src.dominio.lead import Lead, StatusLead
from src.dominio.localizacao import LocalizacaoGeografica
from src.dominio.perfil import PORTES_VALIDOS, Perfil
from src.dominio.pesos import PesosClassificacao
from src.dominio.prospeccao import Prospeccao, StatusProspeccao

__all__ = [
    "EntidadeDominio",
    "EntidadePersistida",
    "Empresa",
    "EmpresaUsuaria",
    "Produto",
    "Perfil",
    "PORTES_VALIDOS",
    "PesosClassificacao",
    "LocalizacaoGeografica",
    "Lead",
    "StatusLead",
    "Prospeccao",
    "StatusProspeccao",
]
