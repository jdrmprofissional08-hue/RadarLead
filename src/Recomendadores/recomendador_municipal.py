"""Ranking municipal com desempate transparente."""
from math import isfinite

def recomendar_cidades(empresas, perfil, limite=5):
    alvo = str(perfil["municipio_alvo_ibge"])
    cnaes = list(dict.fromkeys(
        str(c) for c in perfil["cnaes_desejados"]
    ))
    pesos = (
        float(perfil["peso_segmento"]),
        float(perfil["peso_porte"]),
        float(perfil["peso_localizacao"]),
    )

    resultados = []
    vistos = set()

    for e in empresas:
        if not isinstance(e, dict):
            continue

        cnpj = str(e.get("cnpj") or "")

        if len(cnpj) != 14 or not cnpj.isdigit():
            continue

        if cnpj in vistos:
            continue

        if str(e.get("situacao_cadastral")) != "2":
            continue

        nome = str(e.get("razao_social") or "").strip()
        cidade = str(e.get("municipio_ibge") or "")
        principal = str(e.get("cnae_principal") or "")
        secundarios = {
            str(c) for c in e.get("cnaes_secundarios") or []
        }

        if not nome or len(cidade) != 7:
            continue

        indice = next(
            (
                i for i, c in enumerate(cnaes)
                if c == principal or c in secundarios
            ),
            None
        )

        if indice is None:
            continue

        vistos.add(cnpj)

        principal_ok = principal in cnaes
        cidade_ok = cidade == alvo
        porte_ok = e.get("porte") == perfil["porte_desejado"]

        nota = (
            pesos[0]
            + (pesos[1] if porte_ok else 0)
            + (pesos[2] if cidade_ok else 0)
        )

        capital = None

        try:
            valor = e.get("capital_social")
            if valor is not None and str(valor).strip():
                numero = float(valor)
                if isfinite(numero) and numero >= 0:
                    capital = numero
        except (ValueError, TypeError, OverflowError):
            pass

        justificativas = [
            f"CNAE compatível: +{pesos[0]:g} pontos",
            f"Porte {'compatível' if porte_ok else 'diferente'}: +{pesos[1] if porte_ok else 0:g} pontos",
            f"Município {'igual ao alvo' if cidade_ok else 'diferente do alvo'}: +{pesos[2] if cidade_ok else 0:g} pontos",
            f"Desempate: CNAE {'principal' if principal_ok else 'secundário'}, opção {indice + 1} da lista.",
        ]

        if capital is not None:
            texto = (
                f"{capital:,.2f}"
                .replace(",", "X")
                .replace(".", ",")
                .replace("X", ".")
            )
            justificativas.append(
                f"Desempate: capital social declarado R$ {texto}; não indica faturamento nem conversão."
            )
        else:
            justificativas.append(
                "Desempate: capital social não informado."
            )

        chave = (
            -nota,
            -int(principal_ok),
            indice,
            -int(capital is not None),
            -(capital or 0),
            cnpj,
        )

        resultados.append((
            chave,
            {
                "cnpj": cnpj,
                "razao_social": nome,
                "pontuacao": round(nota, 2),
                "justificativas": justificativas,
            }
        ))

    resultados.sort(key=lambda item: item[0])

    return [
        item[1]
        for item in resultados[:max(0, int(limite))]
    ]
