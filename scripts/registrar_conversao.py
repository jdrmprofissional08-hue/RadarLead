"""Registra resultado COMERCIAL REAL para treinamento supervisionado do KNN.

Use --converteu sim para vendas realizadas; nao para oportunidades perdidas
após encerramento. Não rotule leads não contatados como não convertidos.
"""
from __future__ import annotations
import argparse
import csv
import os
import sqlite3
import tempfile
from pathlib import Path

CAMPOS = ('segmento','cnpj','cnae_principal','porte','municipio_ibge','converteu')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--banco', default='dados_local/receita_real.sqlite3')
    p.add_argument('--historico', default='dados_local/historico_conversoes.csv')
    p.add_argument('--cnpj', required=True)
    p.add_argument('--segmento', required=True, choices=('frutaria','marketing','ti'))
    p.add_argument('--converteu', required=True, choices=('sim','nao'))
    a = p.parse_args()
    if not (len(a.cnpj)==14 and a.cnpj.isdigit()):
        p.error('CNPJ deve ter 14 dígitos numéricos')
    with sqlite3.connect(a.banco) as conn:
        linha = conn.execute('''SELECT cnpj,cnae_principal,porte,municipio_ibge FROM empresa_receita
            WHERE cnpj=? AND razao_social IS NOT NULL''',(a.cnpj,)).fetchone()
    if not linha:
        p.error('CNPJ não encontrado na base Receita. Importe os dados reais primeiro.')
    destino = Path(a.historico)
    destino.parent.mkdir(parents=True, exist_ok=True)
    registros=[]
    if destino.is_file():
        with destino.open(encoding='utf-8-sig',newline='') as f:
            registros = list(csv.DictReader(f))
    registros = [r for r in registros if not (r['cnpj']==a.cnpj and r['segmento']==a.segmento)]
    registros.append(dict(zip(CAMPOS, (a.segmento,linha[0],linha[1],linha[2],linha[3],a.converteu))))
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',newline='',dir=destino.parent,
                                      prefix='historico_',suffix='.tmp',delete=False) as f:
        temporario = Path(f.name)
        writer = csv.DictWriter(f,fieldnames=CAMPOS)
        writer.writeheader(); writer.writerows(registros)
    os.replace(temporario, destino)
    print(f'Registrado: {a.cnpj} / {a.segmento} / converteu={a.converteu} -> {destino}')


if __name__ == '__main__':
    main()
