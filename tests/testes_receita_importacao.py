"""Testes offline com ZIPs sintéticos no layout da Receita (não são leads reais)."""
from __future__ import annotations

import csv
import io
import json
import sqlite3
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts.receita_importar import importar, parametros, normalizar_nome
from src.dominio.perfil import Perfil
from src.persistencia.repositorio_sqlite_receita import RepositorioSQLiteReceita


def zip_csv(caminho, linhas):
    texto = io.StringIO(newline='')
    writer = csv.writer(texto, delimiter=';', quotechar='"')
    writer.writerows(linhas)
    with zipfile.ZipFile(caminho, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('ARQUIVO.CSV', texto.getvalue().encode('latin-1'))


def estab(raiz='12345678', cnae='5611201', ativos='02', uf='GO', municipio='9373', secund=''):
    l = [''] * 30
    l[0] = raiz
    l[1],l[2],l[3] = '0001','90','1'
    l[4] = 'RESTAURANTE CENTRAL'
    l[5] = ativos
    l[11],l[12] = cnae,secund
    l[18],l[19],l[20] = '74000000',uf,municipio
    return l


class TesteImportacaoReceita(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.pasta = self.root / 'arquivos'
        self.pasta.mkdir()
        zip_csv(self.pasta/'Municipios.zip', [['9373','GOIANIA']])
        zip_csv(self.pasta/'Estabelecimentos0.zip', [
            estab(),
            estab(raiz='87654321',cnae='4724500'), # mesmo ramo do fornecedor, não é comprador-alvo
            estab(raiz='11112222',cnae='4511101',ativos='08'), # inativa
            estab(raiz='22223333',cnae='4711302',secund='5611203'), # secundária compatível
        ])
        zip_csv(self.pasta/'Empresas0.zip', [
            ['12345678','RESTAURANTE CENTRAL LTDA','2062','49','90000,00','01',''],
            ['87654321','HORTIFRUTI ERRADO LTDA','2062','49','10000,00','01',''],
            ['22223333','CANTINA CENTRAL LTDA','2062','49','10000,00','03',''],
        ])
        self.catalogo = self.root/'municipios.json'
        self.catalogo.write_text(json.dumps([{'uf':'GO','nome':'Goiânia','codigo':'5208707'}]),encoding='utf-8')
        self.banco = self.root/'receita.sqlite3'

    def test_importa_somente_alvos_ativos_e_junta_empresa(self):
        importar('2026-11',self.pasta,self.banco,self.catalogo,(0,), 'frutaria','GO')
        with sqlite3.connect(self.banco) as conn:
            rows = conn.execute('SELECT cnpj,razao_social,porte,municipio_ibge FROM empresa_receita ORDER BY cnpj').fetchall()
            self.assertEqual(len(rows),2)
            self.assertEqual(rows[0][1], 'RESTAURANTE CENTRAL LTDA')
            self.assertEqual(rows[0][2],1)
            self.assertEqual(rows[0][3],'5208707')
            self.assertEqual(rows[1][1],'CANTINA CENTRAL LTDA')
            sec = conn.execute('SELECT cnae FROM empresa_receita_cnae WHERE cnpj=?',('22223333000190',)).fetchall()
            self.assertEqual(sec,[('5611203',)])
        repo = RepositorioSQLiteReceita(self.root/'perfis.sqlite3',self.banco)
        perfil = Perfil(nome='Frutaria',cnaes_desejados=['5611201','5611203'],
                        porte_desejado=1,municipio_alvo_ibge='5208707')
        candidatas = repo.buscar_candidatas(perfil,limite=25)
        self.assertEqual(len(candidatas),2)
        self.assertTrue(all(e.situacao_cadastral==2 for e in candidatas))
        self.assertTrue(any(e.cnaes_secundarios==['5611203'] for e in candidatas))
        self.assertEqual(repo.buscar_empresa('12345678000190').razao_social,'RESTAURANTE CENTRAL LTDA')

    def test_parametros_rejeitam_segmento_invalido(self):
        with self.assertRaises(ValueError):
            parametros('coisas','GO')

    def test_normaliza_municipio(self):
        self.assertEqual(normalizar_nome('GOIÂNIA'),'goiania')


if __name__ == '__main__':
    unittest.main()
