"""Sugestão simples e verificável de CNAEs-alvo a partir do modelo de negócio."""

from __future__ import annotations

import unicodedata

# Mapeamento determinístico entre termos do modelo de negócio / produto e
# segmentos de potenciais clientes (sem presumir que o cliente tem o mesmo CNAE
# da empresa usuária).
_REGRAS_SEGMENTOS: list[tuple[tuple[str, ...], list[dict]]] = [
    (
        ("ti", "tecnologia", "software", "sistema", "automacao", "erp", "consultoria", "dados", "nuvem"),
        [
            {"cnae": "4711302", "descricao": "Comércio varejista de mercadorias em geral (supermercados)", "motivo": "Varejo com alta demanda por sistemas de gestão e automação"},
            {"cnae": "4781400", "descricao": "Comércio varejista de artigos do vestuário e acessórios", "motivo": "Lojas comerciais que utilizam PDV, estoque e sistemas"},
            {"cnae": "5611201", "descricao": "Restaurantes e similares", "motivo": "Alimentação fora do lar com demanda por pedidos e automação"},
            {"cnae": "8630503", "descricao": "Atividade médica ambulatorial restrita a consultas", "motivo": "Clínicas que demandam prontuário, agendamento e TI"},
            {"cnae": "6920601", "descricao": "Atividades de contabilidade", "motivo": "Escritórios com alto uso de sistemas fiscais e integração"},
            {"cnae": "6204000", "descricao": "Consultoria em tecnologia da informação", "motivo": "Empresas de TI e parceiros do ecossistema tecnológico"},
        ],
    ),
    (
        ("comercio", "varejo", "loja", "supermercado", "mercado", "atacado"),
        [
            {"cnae": "4711302", "descricao": "Comércio varejista de mercadorias em geral (supermercados)", "motivo": "Segmento varejista compatível com a oferta"},
            {"cnae": "4712100", "descricao": "Comércio varejista de mercadorias em geral (minimercados)", "motivo": "Pequeno varejo com demanda recorrente"},
            {"cnae": "4781400", "descricao": "Comércio varejista de artigos do vestuário e acessórios", "motivo": "Comércio varejista especializado"},
        ],
    ),
    (
        ("industria", "fabrica", "manufatura", "producao", "industrial"),
        [
            {"cnae": "1091101", "descricao": "Fabricação de produtos de panificação industrial", "motivo": "Indústria de transformação de alimentos"},
            {"cnae": "2539001", "descricao": "Serviços de usinagem, tornearia e solda", "motivo": "Indústria metalmecânica regional"},
            {"cnae": "4930202", "descricao": "Transporte rodoviário de carga", "motivo": "Logística integrada à cadeia industrial"},
        ],
    ),
    (
        ("saude", "clinica", "medico", "odonto", "hospital", "laboratorio"),
        [
            {"cnae": "8630503", "descricao": "Atividade médica ambulatorial restrita a consultas", "motivo": "Clínicas e consultórios médicos"},
            {"cnae": "8630504", "descricao": "Atividade odontológica", "motivo": "Clínicas odontológicas"},
            {"cnae": "4771701", "descricao": "Comércio varejista de produtos farmacêuticos", "motivo": "Farmácias e drogarias"},
        ],
    ),
    (
        ("oficina", "veiculo", "automotivo", "frota", "mecanica", "transporte"),
        [
            {"cnae": "4520001", "descricao": "Serviços de manutenção e reparação mecânica de veículos automotores", "motivo": "Oficinas mecânicas"},
            {"cnae": "4530703", "descricao": "Comércio a varejo de peças e acessórios novos para veículos automotores", "motivo": "Autopeças"},
            {"cnae": "4930202", "descricao": "Transporte rodoviário de carga", "motivo": "Transportadoras e frotistas"},
        ],
    ),
]


def _normalizar_texto(texto: str) -> str:
    base = unicodedata.normalize("NFD", (texto or "").lower())
    return "".join(c for c in base if not unicodedata.combining(c))


def sugerir_cnaes_por_modelo(descricao: str, limite: int = 8) -> list[dict]:
    """Retorna sugestões de CNAEs potenciais para o modelo de negócio informado."""
    from src.servicos.segmentos_principais import sugestoes_segmentos_principais
    predefinidas = sugestoes_segmentos_principais(descricao, limite)
    if predefinidas:
        return predefinidas

    texto = _normalizar_texto(descricao)
    if not texto.strip():
        return []

    sugestoes: list[dict] = []
    vistos: set[str] = set()

    for palavras_chave, itens in _REGRAS_SEGMENTOS:
        if any(palavra in texto for palavra in palavras_chave):
            for item in itens:
                if item["cnae"] not in vistos:
                    vistos.add(item["cnae"])
                    sugestoes.append(dict(item))
                    if len(sugestoes) >= limite:
                        return sugestoes
    return sugestoes
