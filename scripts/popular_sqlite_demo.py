"""Cria base LOCAL FICTÍCIA para testar frutaria, marketing e TI.

Executar na raiz do RadarLead:
    python -m scripts.popular_sqlite_demo
    $env:RADARLEAD_SQLITE_PATH = "dados_local/radarlead_demo.sqlite3"
    python -m src.api

CNPJs, nomes, emails e endereços deste script são sintéticos e não são leads reais.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from src.dominio.empresa import Empresa
from src.dominio.empresa_usuaria import EmpresaUsuaria, Produto
from src.dominio.perfil import Perfil
from src.persistencia.repositorio_sqlite import RepositorioSQLite

MUNICIPIO_GOIANIA = "5208707"

# CNAEs de empresas COMPRADORAS, não da empresa que está prospectando.
SEGMENTOS = {
    "frutaria": {
        "nome": "Frutaria — restaurantes e lanchonetes",
        "produto": "Fornecimento de frutas e hortifrúti",
        "porte": 1,
        "cnaes": ("5611201", "5611203", "5510801"),
        "nomes": ("Restaurante", "Lanchonete", "Café", "Hotel"),
    },
    "marketing": {
        "nome": "Marketing — veículos e academias",
        "produto": "Gestão de tráfego e redes sociais",
        "porte": 3,
        "cnaes": ("4511101", "4511102", "4541203", "4541204", "9313100"),
        "nomes": ("Loja de Carros", "Multimarcas", "Loja de Motos", "Academia"),
    },
    "ti": {
        "nome": "TI — telecomunicações e indústrias",
        "produto": "Suporte, infraestrutura e terceirização de TI",
        "porte": 5,
        "cnaes": ("6110801", "6110803", "6120501", "2631100", "2632900", "2621300"),
        "nomes": ("Operadora", "Provedor", "Fábrica de Equipamentos", "Indústria"),
    },
}


def cnpj_ficticio(indice: int) -> str:
    base = f"{120000000000 + indice:012d}"
    def dv(parcial, pesos):
        resto = sum(int(a) * p for a, p in zip(parcial, pesos)) % 11
        return str(0 if resto < 2 else 11 - resto)
    d1 = dv(base, (5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2))
    d2 = dv(base + d1, (6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2))
    return base + d1 + d2


def popular(caminho: Path) -> None:
    # Não sobrescreve um banco com cadastros já existentes.
    if caminho.exists():
        raise FileExistsError(
            f"O banco {caminho} já existe. Escolha outro nome ou faça backup e "
            "exclua manualmente a base de testes anterior."
        )
    repositorio = RepositorioSQLite(caminho)
    vendedor = repositorio.salvar_empresa_usuaria_atual(EmpresaUsuaria(
        nome="RadarLead Laboratório (fictício)",
        cnpj=cnpj_ficticio(9999),
        email="laboratorio@example.com",
    ))
    for dados in SEGMENTOS.values():
        produto = repositorio.salvar_produto(Produto(
            nome=dados["produto"], empresa_usuaria_id=vendedor.id,
        ))
        repositorio.salvar_perfil(Perfil(
            nome=dados["nome"], cnaes_desejados=list(dados["cnaes"]),
            porte_desejado=dados["porte"], municipio_alvo_ibge=MUNICIPIO_GOIANIA,
            peso_segmento=50, peso_porte=25, peso_localizacao=25,
            empresa_usuaria_id=vendedor.id, produto_id=produto.id,
        ))

    exemplos = []
    indice = 1
    for ramo, dados in SEGMENTOS.items():
        for i in range(34):
            cnae = dados["cnaes"][i % len(dados["cnaes"])]
            nome = dados["nomes"][i % len(dados["nomes"])]
            exemplos.append(Empresa(
                cnpj=cnpj_ficticio(indice),
                razao_social=f"{nome} Exemplo {i+1:02d} ({ramo.upper()}) - FICTÍCIA",
                cnae_principal=cnae,
                porte=(dados["porte"] if i % 3 != 0 else 1),
                municipio_ibge=MUNICIPIO_GOIANIA,
                cep=f"{74000000 + indice:08d}",
                latitude=-16.65 - (i % 12) * 0.008,
                longitude=-49.20 - (i % 9) * 0.009,
                situacao_cadastral=(8 if i == 33 else 2),
            ))
            indice += 1
    # Um falso positivo geográfico para comprovar o filtro de 350 km.
    exemplos.append(Empresa(
        cnpj=cnpj_ficticio(indice),
        razao_social="Restaurante Fora do Raio - FICTÍCIO",
        cnae_principal="5611201", porte=1, municipio_ibge="3550308",
        cep="01001000", latitude=-23.5505, longitude=-46.6333,
        situacao_cadastral=2,
    ))
    repositorio.salvar_empresas(exemplos)
    print(f"Banco de testes: {caminho} ({len(exemplos)} empresas fictícias)")
    for perfil in repositorio.listar_perfis():
        print(f"  Perfil {perfil.id}: {perfil.nome} — {len(repositorio.buscar_candidatas(perfil))} candidatas pré-filtradas")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--arquivo", default="dados_local/radarlead_demo.sqlite3")
    args = parser.parse_args()
    popular(Path(args.arquivo))


if __name__ == "__main__":
    main()
