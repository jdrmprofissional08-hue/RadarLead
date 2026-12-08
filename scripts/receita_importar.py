"""Importação local dos Dados Abertos CNPJ diretamente da Receita Federal.

Arquivos: Municipios.zip + Estabelecimentos{0..9}.zip + Empresas{0..9}.zip.
Importa somente empresas ATIVAS, com CNAE alvo e nas UFs escolhidas.
Não inclui sócios ou dados pessoais de contato.

O código RFB de município tem 4 dígitos; é convertido para IBGE com
Municipios.zip + catálogo já existente no frontend do RadarLead.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

from src.persistencia.receita_db import conectar
from src.servicos.segmentos_principais import PERFIS

BASE_OFICIAL = "https://arquivos.receitafederal.gov.br/public.php/dav/files/YggdBLfdninEJX9/"
ROOT = Path(__file__).resolve().parents[1]
CATALOGO_PADRAO = ROOT / "frontend/src/data/municipios.json"
PARTES = tuple(range(10))
REGEX_ARQUIVO = re.compile(r"^(?:Municipios|Estabelecimentos[0-9]|Empresas[0-9])\.zip$", re.I)


def _abrir_webdav(requisicao, timeout=45):
    try:
        return urllib.request.urlopen(requisicao, timeout=timeout)
    except urllib.error.HTTPError as erro:
        if erro.code != 401:
            raise
        import base64
        token = base64.b64encode(b'YggdBLfdninEJX9:').decode('ascii')
        requisicao.add_header('Authorization', 'Basic ' + token)
        return urllib.request.urlopen(requisicao, timeout=timeout)


def listar_links(url):
    corpo = b'<d:propfind xmlns:d="DAV:"><d:allprop/></d:propfind>'
    requisicao = urllib.request.Request(url, data=corpo, method='PROPFIND', headers={
        'Depth': '1', 'Content-Type': 'application/xml',
        'User-Agent': 'RadarLead/1.1'
    })
    with _abrir_webdav(requisicao, timeout=45) as resposta:
        raiz = ET.fromstring(resposta.read(4_000_000))
    return [urllib.parse.unquote(n.text.strip()) for n in raiz.iter('{DAV:}href')
            if n.text and n.text.strip()]


def obter_competencia(mes: str) -> str:
    if mes != 'auto':
        if not re.fullmatch(r"20\d{2}-(0[1-9]|1[0-2])", mes):
            raise ValueError('Mês inválido; use AAAA-MM ou auto')
        return mes
    meses = []
    for link in listar_links(BASE_OFICIAL):
        m = re.search(r"(20\d{2}-(?:0[1-9]|1[0-2]))/?$", link.rstrip('/').split('?')[0] + '/')
        if m:
            meses.append(m.group(1))
    if not meses:
        raise RuntimeError('Não consegui descobrir a competência. Use --mes AAAA-MM (ex.: 2026-11).')
    return max(meses)


def baixar_arquivo(mes: str, nome: str, pasta: Path):
    if not REGEX_ARQUIVO.fullmatch(nome):
        raise ValueError(f'Nome de arquivo não permitido: {nome}')
    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / nome
    if destino.exists() and zipfile.is_zipfile(destino):
        print(f'Já baixado: {nome}', flush=True)
        return destino
    tmp = destino.with_suffix('.zip.part')
    url = urllib.parse.urljoin(BASE_OFICIAL, f'{mes}/{nome}')
    inicio = tmp.stat().st_size if tmp.exists() else 0
    headers = {'User-Agent': 'RadarLead/1.0 (download público CNPJ)'}
    if inicio:
        headers['Range'] = f'bytes={inicio}-'
    try:
        req = urllib.request.Request(url, headers=headers)
        with _abrir_webdav(req, timeout=90) as resposta:
            retomar = inicio and resposta.status == 206
            modo = 'ab' if retomar else 'wb'
            with tmp.open(modo) as saida:
                while True:
                    pedaco = resposta.read(2 * 1024 * 1024)
                    if not pedaco:
                        break
                    saida.write(pedaco)
    except urllib.error.HTTPError as erro:
        if erro.code == 404:
            raise RuntimeError(f'Arquivo indisponível no mês {mes}: {url}') from erro
        raise
    if not zipfile.is_zipfile(tmp):
        raise RuntimeError(f'Download incompleto ou inválido: {tmp}. Não vou importar.')
    tmp.replace(destino)
    print(f'Baixado: {destino}', flush=True)
    return destino


def leitor_zip(arquivo: Path):
    """Gerador streaming sem descompactar tudo no disco."""
    with zipfile.ZipFile(arquivo) as zip_:
        membros = [m for m in zip_.infolist() if not m.is_dir()]
        if len(membros) != 1:
            raise ValueError(f'{arquivo.name}: esperava um CSV por ZIP, vi {len(membros)}')
        with zip_.open(membros[0]) as binario:
            with io.TextIOWrapper(binario, encoding='latin-1', errors='replace', newline='') as texto:
                for linha in csv.reader(texto, delimiter=';', quotechar='"'):
                    if linha:
                        yield linha


def normalizar_nome(nome: str) -> str:
    x = unicodedata.normalize('NFKD', nome or '').casefold()
    return re.sub(r'[^a-z0-9]', '', ''.join(c for c in x if not unicodedata.combining(c)))


def mapa_ibge(catalogo: Path) -> dict[tuple[str, str], str]:
    dados = json.loads(catalogo.read_text(encoding='utf-8'))
    mapa = {}
    for item in dados:
        chave = (item['uf'].upper(), normalizar_nome(item['nome']))
        if chave in mapa:
            # Não inventar mapeamento em caso de ambiguidade.
            mapa[chave] = None
        else:
            mapa[chave] = str(item['codigo'])
    return mapa


def municipios_rfb(arquivo: Path) -> dict[str, str]:
    mapa = {}
    for linha in leitor_zip(arquivo):
        if len(linha) < 2:
            continue
        mapa[linha[0].strip().zfill(4)] = linha[1].strip()
    return mapa


def parametros(segmentos: str, ufs: str):
    nomes = [s.strip().lower() for s in segmentos.split(',') if s.strip()]
    if not nomes or any(s not in PERFIS for s in nomes):
        raise ValueError(f'Segmentos válidos: {", ".join(PERFIS)}')
    codigos = {str(c) for s in nomes for c, _ in PERFIS[s]['clientes']}
    estados = {u.strip().upper() for u in ufs.split(',') if u.strip()}
    if not estados or any(not re.fullmatch('[A-Z]{2}', x) for x in estados):
        raise ValueError('Informe UFs separadas por vírgulas, ex.: GO,MG,DF')
    return codigos, estados


def inserir_estabelecimentos(con, arquivo, cnaes, ufs, mapa_rf, mapa_ibge_, mes):
    estat = {'lidos': 0, 'selecionados': 0, 'sem_ibge': 0, 'invalidos': 0}
    buffer = []
    sec_buffer = []
    def gravar():
        if not buffer:
            return
        with con:
            con.executemany('''INSERT INTO empresa_receita
                (cnpj,cnpj_basico,razao_social,nome_fantasia,cnae_principal,porte,municipio_rf,
                 municipio_ibge,municipio_nome,uf,cep,situacao_cadastral,fonte_competencia)
                 VALUES(?, ?, NULL, ?, ?, 0, ?, ?, ?, ?, ?, 2, ?)
                 ON CONFLICT(cnpj) DO UPDATE SET nome_fantasia=excluded.nome_fantasia,
                 cnae_principal=excluded.cnae_principal, municipio_rf=excluded.municipio_rf,
                 municipio_ibge=excluded.municipio_ibge, municipio_nome=excluded.municipio_nome,
                 uf=excluded.uf, cep=excluded.cep, fonte_competencia=excluded.fonte_competencia''', buffer)
            con.executemany('INSERT OR IGNORE INTO empresa_receita_cnae(cnpj,cnae) VALUES(?,?)', sec_buffer)
        buffer.clear(); sec_buffer.clear()
    for linha in leitor_zip(arquivo):
        estat['lidos'] += 1
        if len(linha) < 21:
            estat['invalidos'] += 1; continue
        uf = linha[19].strip().upper()
        if uf not in ufs or linha[5].strip().zfill(2) != '02':
            continue
        cnae = linha[11].strip().zfill(7)
        secundarios = {v.strip().zfill(7) for v in linha[12].split(',') if v.strip().isdigit()}
        if cnae not in cnaes and not (secundarios & cnaes):
            continue
        cod_rf = linha[20].strip().zfill(4)
        nome_municipio = mapa_rf.get(cod_rf)
        ibge = mapa_ibge_.get((uf, normalizar_nome(nome_municipio))) if nome_municipio else None
        if not ibge:
            estat['sem_ibge'] += 1
            continue
        cnpj = ''.join(linha[i].strip() for i in (0, 1, 2))
        if len(cnpj) != 14 or not cnpj.isdigit() or not re.fullmatch(r'\d{8}', linha[0]):
            # O domínio RadarLead atual ainda usa CNPJ numérico.
            estat['invalidos'] += 1; continue
        cep = linha[18].strip().zfill(8)
        if not re.fullmatch(r'\d{8}', cep):
            cep = None
        buffer.append((cnpj, linha[0], linha[4].strip() or None, cnae, cod_rf,
                       ibge, nome_municipio, uf, cep, mes))
        sec_buffer.extend((cnpj, x) for x in (secundarios & cnaes))
        estat['selecionados'] += 1
        if len(buffer) >= 3000:
            gravar()
        if estat['lidos'] % 1_000_000 == 0:
            print(f'{arquivo.name}: {estat["lidos"]:,} lidos; {estat["selecionados"]:,} selecionados',flush=True)
    gravar()
    return estat


def atualizar_empresas(con, arquivo, raizes: set[str]):
    estat = {'lidos': 0, 'atualizados': 0}
    buffer = []
    def gravar():
        with con:
            con.executemany('''UPDATE empresa_receita
            SET razao_social=?, natureza_juridica=?, capital_social=?, porte=?
            WHERE cnpj_basico=?''', buffer)
        buffer.clear()
    for linha in leitor_zip(arquivo):
        estat['lidos'] += 1
        if len(linha) < 6 or linha[0].strip() not in raizes:
            continue
        razao = linha[1].strip()
        if not razao:
            continue
        try:
            capital = float(linha[4].replace('.', '').replace(',', '.')) if linha[4].strip() else None
        except ValueError:
            capital = None
        try:
            porte = int(linha[5].strip())
        except ValueError:
            porte = 0
        if porte not in (0,1,3,5):
            porte = 0
        buffer.append((razao, linha[2].strip() or None, capital, porte, linha[0].strip()))
        estat['atualizados'] += 1
        if len(buffer) >= 2500:
            gravar()
    gravar()
    return estat


def importar(mes: str, pasta: Path, banco: Path, catalogo: Path, partes: tuple[int,...], segmentos: str, ufs: str):
    cnaes, estados = parametros(segmentos, ufs)
    arquivos = {n: pasta/n for n in ['Municipios.zip', *(f'Estabelecimentos{i}.zip' for i in partes), *(f'Empresas{i}.zip' for i in partes)]}
    faltantes = [n for n,p in arquivos.items() if not p.is_file() or not zipfile.is_zipfile(p)]
    if faltantes:
        raise FileNotFoundError(f'ZIPs ausentes/corrompidos em {pasta}: {faltantes[:8]}')
    ibge = mapa_ibge(catalogo)
    rf = municipios_rfb(arquivos['Municipios.zip'])
    con = conectar(banco, criar=True)
    try:
        # Evitar mistura silenciosa de competências e recortes diferentes.
        antes = dict(con.execute('SELECT chave,valor FROM receita_metadados'))
        esperado = {'mes': mes, 'ufs': ','.join(sorted(estados)), 'segmentos': ','.join(sorted(set(segmentos.split(','))))}
        for chave, valor in esperado.items():
            if chave in antes and antes[chave] != valor:
                raise ValueError(f'Banco já contém {chave}={antes[chave]!r}. Para novo recorte, escolha outro --banco.')
        with con:
            con.executemany('INSERT OR REPLACE INTO receita_metadados VALUES(?,?)', list(esperado.items()))
        for i in partes:
            nome = f'Estabelecimentos{i}.zip'
            marcador = f'importado:{nome}'
            if marcador in antes:
                print(f'Já importado: {nome}',flush=True)
                continue
            print(f'Processando {nome} ...',flush=True)
            stat = inserir_estabelecimentos(con, arquivos[nome], cnaes, estados, rf, ibge, mes)
            with con:
                con.execute('INSERT OR REPLACE INTO receita_metadados VALUES(?,?)', (marcador, datetime.now(timezone.utc).isoformat()))
            print('  Estatísticas:', stat,flush=True)
        raizes = {linha[0] for linha in con.execute('SELECT DISTINCT cnpj_basico FROM empresa_receita WHERE razao_social IS NULL')}
        print(f'Raízes que precisam do arquivo Empresas: {len(raizes):,}',flush=True)
        if raizes:
            for i in partes:
                nome = f'Empresas{i}.zip'
                print(f'Fazendo junção {nome} ...',flush=True)
                stat = atualizar_empresas(con, arquivos[nome], raizes)
                print('  Estatísticas:', stat,flush=True)
        total = con.execute('SELECT COUNT(*) FROM empresa_receita WHERE razao_social IS NOT NULL').fetchone()[0]
        pendentes = con.execute('SELECT COUNT(*) FROM empresa_receita WHERE razao_social IS NULL').fetchone()[0]
        print(f'CONCLUÍDO: {total:,} estabelecimentos com razão social em {banco}; {pendentes:,} sem empresa vinculada.')
        if len(partes) != 10:
            print('ATENÇÃO: importação PARCIAL — use todas as partes 0..9 para cobertura nacional completa.')
    finally:
        con.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('acao', choices=['listar', 'baixar', 'importar'])
    parser.add_argument('--mes', default='auto', help='AAAA-MM ou auto (pasta mais recente)')
    parser.add_argument('--pasta-base', default='dados_local/receita_arquivos')
    parser.add_argument('--banco', default='dados_local/receita_real.sqlite3')
    parser.add_argument('--catalogo', default=str(CATALOGO_PADRAO))
    parser.add_argument('--partes', default='0,1,2,3,4,5,6,7,8,9', help='0..9; ex: 0 para teste parcial')
    parser.add_argument('--segmentos', default='frutaria,marketing,ti')
    parser.add_argument('--ufs', default='GO', help='GO ou GO,MG,DF')
    parser.add_argument('--baixar', action='store_true', help='Com importar: baixar ZIPs faltantes primeiro')
    args = parser.parse_args(argv)
    try:
        partes = tuple(sorted({int(x.strip()) for x in args.partes.split(',')}))
        if not partes or any(x not in PARTES for x in partes):
            raise ValueError('--partes aceita apenas números de 0 a 9')
        mes = obter_competencia(args.mes)
        pasta = Path(args.pasta_base) / mes
        if args.acao == 'listar':
            print('Competência:', mes)
            print('URL pública:', urllib.parse.urljoin(BASE_OFICIAL, mes+'/'))
            print('Arquivos de interesse:', ', '.join(['Municipios.zip', *(f'Empresas{i}.zip' for i in partes),*(f'Estabelecimentos{i}.zip' for i in partes)]))
            return 0
        if args.acao == 'baixar' or args.baixar:
            for nome in ['Municipios.zip', *(f'Estabelecimentos{i}.zip' for i in partes),*(f'Empresas{i}.zip' for i in partes)]:
                baixar_arquivo(mes, nome, pasta)
        if args.acao == 'importar':
            importar(mes, pasta, Path(args.banco), Path(args.catalogo), partes, args.segmentos, args.ufs)
        return 0
    except (OSError, ValueError, RuntimeError, urllib.error.URLError, zipfile.BadZipFile) as erro:
        print(f'ERRO: {erro}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
