"""Enriquecimento pontual: BrasilAPI CNPJ apenas quando a razão social está ausente.

Não faz varredura por CNPJ nem CEP; seleciona CNPJs JÁ IMPORTADOS da Receita,
com teto de consultas e intervalo conservador.
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--banco',default='dados_local/receita_real.sqlite3')
    p.add_argument('--limite',type=int,default=10)
    p.add_argument('--intervalo',type=float,default=2.0)
    args=p.parse_args(argv)
    if not 0 < args.limite <= 100 or args.intervalo < 1:
        p.error('Use --limite entre 1 e 100 e --intervalo >= 1 segundo.')
    with sqlite3.connect(args.banco,timeout=20) as con:
        try:
            faltantes=con.execute('SELECT cnpj FROM empresa_receita WHERE razao_social IS NULL LIMIT ?', (args.limite,)).fetchall()
        except sqlite3.OperationalError as erro:
            p.error(f'Banco inválido ou não importado: {erro}')
        for pos,(cnpj,) in enumerate(faltantes):
            if pos:
                time.sleep(args.intervalo)
            if not re.fullmatch('[0-9]{14}',cnpj):
                continue
            url='https://brasilapi.com.br/api/cnpj/v1/'+cnpj
            req=Request(url,headers={'Accept':'application/json','User-Agent':'RadarLead/1.0 (consulta pontual CNPJ)'})
            try:
                with urlopen(req,timeout=12) as r:
                    dados=json.load(r)
            except HTTPError as erro:
                print(f'{cnpj}: HTTP {erro.code}')
                if erro.code in (403,429):
                    print('A API bloqueou ou limitou as consultas; interrompendo sem insistir.')
                    return 1
                continue
            except (URLError,OSError,ValueError,TimeoutError) as erro:
                print(f'{cnpj}: BrasilAPI indisponível: {erro}')
                continue
            if re.sub(r'\D','',str(dados.get('cnpj',''))) != cnpj:
                print(f'{cnpj}: resposta não corresponde ao CNPJ solicitado; ignorada')
                continue
            nome=dados.get('razao_social')
            if not isinstance(nome,str) or not nome.strip():
                continue
            try:
                porte=int(dados.get('codigo_porte') or 0)
            except (ValueError,TypeError):
                porte=0
            if porte not in (0,1,3,5):
                porte=0
            with con:
                con.execute('''UPDATE empresa_receita SET razao_social=?,porte=?,
                    origem_razao_social='BRASILAPI'
                    WHERE cnpj=? AND razao_social IS NULL''',(nome.strip(),porte,cnpj))
            print(f'Enriquecido: {cnpj} / {nome[:70]}')
        print('Concluído. BrasilAPI consultada apenas para CNPJs importados sem razão social.')
    return 0


if __name__=='__main__':
    sys.exit(main())
