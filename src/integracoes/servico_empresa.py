
from src.integracoes.brasilapi import ClienteBrasilAPI
from src.integracoes.normalizador import Normalizador


class ServicoConsultaEmpresa:
    """Consulta CNPJ e CEP e prepara os dados da empresa."""

    def __init__(self, cliente=None, normalizador=None, provedor_centroide=None):
        self.cliente = (
            cliente if cliente is not None else ClienteBrasilAPI()
        )
        self.normalizador = (
            normalizador if normalizador is not None else Normalizador()
        )
        self.provedor_centroide = provedor_centroide

    def consultar_dados(self, cnpj: str) -> dict:
        """Devolve os dados normalizados para o RadarLead."""

        # 1. Consulta e normaliza o CNPJ.
        dados_cnpj = self.cliente.consultar_cnpj(cnpj)
        empresa = self.normalizador.normalizar_cnpj(dados_cnpj)

        # Confere se a API retornou o CNPJ solicitado.
        cnpj_solicitado = cnpj.strip()
        cnpj_solicitado = cnpj_solicitado.replace(".", "")
        cnpj_solicitado = cnpj_solicitado.replace("/", "")
        cnpj_solicitado = cnpj_solicitado.replace("-", "")

        if empresa["cnpj"] != cnpj_solicitado:
            raise ValueError(
                "O CNPJ retornado nao corresponde ao solicitado"
            )


        # 2. Verifica se existe um CEP para consultar.
        cep = empresa.get("cep")

        if not cep:
            raise ValueError(
                "A empresa nao possui CEP para completar o cadastro"
            )

        # 3. Consulta e normaliza o endereco.
        dados_cep = self.cliente.consultar_cep(cep)
        endereco = self.normalizador.normalizar_cep(dados_cep)

        # 4. Confere se o CEP retornado corresponde ao solicitado.
        cep_limpo = str(cep).replace("-", "").replace(".", "")

        if cep_limpo != endereco["cep"]:
            raise ValueError(
                "O CEP retornado nao corresponde ao CEP da empresa"
            )

        # 5. Confere divergencias entre os codigos IBGE.
        ibge_cep = endereco.get("municipio_ibge")
        ibge_empresa = empresa["municipio_ibge"]

        if ibge_cep is not None and ibge_cep != ibge_empresa:
            raise ValueError(
                "Municipio do CEP diverge do municipio do CNPJ"
            )

        # 6. Reune as informacoes e registra origem/precisao da localizacao.
        empresa["cep"] = endereco["cep"]
        latitude = endereco["latitude"]
        longitude = endereco["longitude"]

        if latitude is not None and longitude is not None:
            empresa["latitude"] = latitude
            empresa["longitude"] = longitude
            empresa["origem_localizacao"] = "cep"
            empresa["precisao_localizacao"] = "exata"
        elif self.provedor_centroide is not None:
            centroide = self.provedor_centroide(ibge_empresa)
            if centroide is not None:
                empresa["latitude"] = float(centroide[0])
                empresa["longitude"] = float(centroide[1])
                empresa["origem_localizacao"] = "municipio_centroide"
                empresa["precisao_localizacao"] = "aproximada_municipio"
            else:
                empresa["latitude"] = None
                empresa["longitude"] = None
                empresa["origem_localizacao"] = "nao_informada"
                empresa["precisao_localizacao"] = "desconhecida"
        else:
            empresa["latitude"] = None
            empresa["longitude"] = None
            empresa["origem_localizacao"] = "nao_informada"
            empresa["precisao_localizacao"] = "desconhecida"

        return empresa

    def consultar_empresa(self, cnpj: str, classe_empresa=None):
        """Consulta e converte os dados em um objeto Empresa."""

        if classe_empresa is None:
            from src.dominio.empresa import Empresa
            classe_empresa = Empresa

        dados = self.consultar_dados(cnpj)

        return classe_empresa.from_dict(dados)
