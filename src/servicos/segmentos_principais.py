"""CNAEs dos CLIENTES potenciais dos três segmentos de demonstração.

Esta heurística não afirma que a empresa realmente terceiriza/comprará o
serviço. Ela só estabelece um público-alvo inicial pela atividade econômica.
"""

from __future__ import annotations

import re
import unicodedata


def _sem_acentos(texto: str) -> str:
    base = unicodedata.normalize("NFD", (texto or "").casefold())
    return "".join(c for c in base if not unicodedata.combining(c))


# CNAEs e descrições conferidos no catálogo CNAE já incluído no RadarLead.
PERFIS = {
    "frutaria": {
        "termos": ("frutaria", "fruta", "hortifruti", "hortifrutigranjeiro", "distribuidora de frutas"),
        "clientes": (
            ("5611201", "Restaurantes e similares"),
            ("5611203", "Lanchonetes, casas de chá, de sucos e similares"),
            ("5510801", "Hotéis"),
            ("5620101", "Fornecimento de alimentos preparados preponderantemente para empresas"),
            ("5620104", "Fornecimento de alimentos preparados preponderantemente para consumo domiciliar"),
            ("5611204", "Bares e outros estabelecimentos especializados em servir bebidas, sem entretenimento"),
        ),
        "motivo": "Estabelecimentos de alimentação com potencial de compra de frutas e hortifrúti",
    },
    "marketing": {
        "termos": ("marketing", "publicidade", "trafego pago", "redes sociais", "agencia digital", "agencia de publicidade"),
        "clientes": (
            ("4511101", "Comércio a varejo de automóveis, camionetas e utilitários novos"),
            ("4511102", "Comércio a varejo de automóveis, camionetas e utilitários usados"),
            ("4541203", "Comércio a varejo de motocicletas e motonetas novas"),
            ("4541204", "Comércio a varejo de motocicletas e motonetas usadas"),
            ("9313100", "Atividades de condicionamento físico"),
            ("4520001", "Serviços de manutenção e reparação mecânica de veículos automotores"),
            ("4530703", "Comércio a varejo de peças e acessórios novos para veículos automotores"),
            ("7711000", "Locação de automóveis sem condutor"),
        ),
        "motivo": "Negócios com potencial de captar clientes através de marketing digital",
    },
    "ti": {
        "termos": ("ti", "tecnologia", "software", "suporte tecnico", "servicos de informatica", "outsourcing", "terceirizacao de ti"),
        "clientes": (
            ("6110801", "Serviços de telefonia fixa comutada - STFC"),
            ("6110803", "Serviços de comunicação multimídia - SCM"),
            ("6120501", "Telefonia móvel celular"),
            ("2631100", "Fabricação de equipamentos transmissores de comunicação, peças e acessórios"),
            ("2632900", "Fabricação de aparelhos telefônicos e de outros equipamentos de comunicação, peças e acessórios"),
            ("2621300", "Fabricação de equipamentos de informática"),
            ("2622100", "Fabricação de periféricos para equipamentos de informática"),
            ("4652400", "Comércio atacadista de componentes eletrônicos e equipamentos de telefonia e comunicação"),
        ),
        "motivo": "Telecomunicações e indústrias tecnológicas com potencial de contratar serviços de TI",
    },
}


def sugestoes_segmentos_principais(descricao: str, limite: int = 8) -> list[dict]:
    texto = _sem_acentos(descricao)
    if not texto.strip() or limite <= 0:
        return []
    # Expressão inteira: 'ti' não pode casar com 'marketing'.
    for dados in PERFIS.values():
        correspondencia = any(
            bool(re.search(r"\bti\b", texto)) if termo == "ti" else termo in texto
            for termo in dados["termos"]
        )
        if correspondencia:
            return [
                {"cnae": cnae, "descricao": nome, "motivo": dados["motivo"]}
                for cnae, nome in dados["clientes"][:limite]
            ]
    return []
