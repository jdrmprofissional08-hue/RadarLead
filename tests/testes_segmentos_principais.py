"""Teste dos segmentos de cliente potencial (sem dependências externas)."""

import unittest

from src.servicos.segmentos_principais import sugestoes_segmentos_principais


class TesteSegmentosPrincipais(unittest.TestCase):
    def test_frutaria(self):
        self.assertEqual(sugestoes_segmentos_principais("distribuidora de frutas")[0]["cnae"], "5611201")

    def test_marketing_nao_cai_em_ti(self):
        codigos = {x["cnae"] for x in sugestoes_segmentos_principais("agência de marketing")}
        self.assertIn("9313100", codigos)
        self.assertNotIn("6110801", codigos)

    def test_ti_telecom_e_industria(self):
        codigos = {x["cnae"] for x in sugestoes_segmentos_principais("serviços de TI")}
        self.assertIn("6110803", codigos)
        self.assertIn("2631100", codigos)


if __name__ == "__main__":
    unittest.main()
