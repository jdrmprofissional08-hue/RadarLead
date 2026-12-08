"""Consulta pontual de CEPs de empresas pre-filtradas."""
import math
import re
from src.integracoes.brasilapi import ClienteBrasilAPI


class FonteEmpresasCepV2:
    def __init__(self, repositorio, limite=150, consultas=5):
        self.repo = repositorio
        self.limite = max(1, min(1000, int(limite)))
        self.consultas = max(0, min(5, int(consultas)))
        self.cliente = ClienteBrasilAPI(timeout=8)
        self.sem_coordenadas = set()

    @staticmethod
    def cep(empresa):
        valor = re.sub(r"\D", "", str(empresa.cep or ""))
        return valor if len(valor) == 8 else None

    @staticmethod
    def coordenadas(dados):
        if not isinstance(dados, dict):
            return None
        local = dados.get("location")
        coords = local.get("coordinates") if isinstance(local, dict) else None
        if not isinstance(coords, dict):
            return None
        try:
            lat = float(coords["latitude"])
            lon = float(coords["longitude"])
            if (math.isfinite(lat) and math.isfinite(lon)
                    and -90 <= lat <= 90 and -180 <= lon <= 180):
                return lat, lon
        except (ValueError, TypeError, KeyError, OverflowError):
            pass
        return None

    def __call__(self, perfil):
        empresas = self.repo.buscar_candidatas(perfil, limite=self.limite)
        chamadas = 0
        novas = 0
        vistos = set()

        for empresa in empresas:
            if empresa.latitude is not None and empresa.longitude is not None:
                continue

            cep = self.cep(empresa)
            if not cep or cep in vistos or cep in self.sem_coordenadas:
                continue

            vistos.add(cep)

            if chamadas >= self.consultas:
                break

            chamadas += 1

            try:
                dados = self.cliente.consultar_cep(cep)
                cep_retorno = re.sub(r"\D", "", str(dados.get("cep", cep)))
                if cep_retorno != cep:
                    raise ValueError("CEP retornado diferente")

                coords = self.coordenadas(dados)
                if coords is None:
                    print(f"[CEP v2] {cep}: sem coordenadas")
                    self.sem_coordenadas.add(cep)
                    continue

                lat, lon = coords
                self.repo.atualizar_coordenadas_cep(cep, lat, lon)

                for item in empresas:
                    if self.cep(item) == cep:
                        item.latitude = lat
                        item.longitude = lon

                novas += 1

            except (ValueError, ConnectionError, OSError) as erro:
                print(f"[CEP v2] {cep}: {erro}")
                if "429" in str(erro) or "limite" in str(erro).lower():
                    break
                self.sem_coordenadas.add(cep)


        # Coordenadas aproximadas de referencia municipal.
        # Nao correspondem ao endereco do estabelecimento.
        referencias_municipais_demo = {
            "5205109": (-18.1661, -47.9444),  # Catalao
            "5208707": (-16.6799, -49.2550),  # Goiania
            "5201108": (-16.3281, -48.9530),  # Anapolis
            "5217401": (-17.3008, -48.2800),  # Pires do Rio
        }

        aproximadas = 0

        for empresa in empresas:
            if empresa.latitude is not None and empresa.longitude is not None:
                continue

            ponto = referencias_municipais_demo.get(
                str(empresa.municipio_ibge)
            )

            if ponto is not None:
                empresa.latitude = ponto[0]
                empresa.longitude = ponto[1]
                aproximadas += 1

        print(
            f"[RadarLead] {aproximadas} empresas com "
            "coordenadas municipais aproximadas"
        )

        localizadas = sum(
            e.latitude is not None and e.longitude is not None
            for e in empresas
        )

        print(
            f"[RadarLead] {len(empresas)} candidatas | "
            f"{localizadas} com coordenadas | "
            f"{chamadas} consultas CEP v2 | "
            f"{novas} novos CEPs em cache"
        )

        return empresas
