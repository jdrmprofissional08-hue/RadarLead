"""OBJ-08 | Validação consolidada no MySQL de SBD com evidência local."""

import argparse
import getpass
import json
import os
import re
import runpy
import subprocess
import sys
import warnings
from collections import Counter
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

PASTA = Path(__file__).resolve().parent
BANCO = "radarlead_sbd_teste"
TABELAS = {
    "natureza_juridica", "cnae", "situacao_cadastral", "motivo_situacao",
    "municipio", "cep", "empresa", "estabelecimento", "estabelecimento_cnae_secundario",
    "empresa_usuaria", "produto", "perfil_cliente_ideal", "perfil_cnae", "prospeccao", "lead",
}
PERFIS = (
    (9101, 0, 0, 0, None), (9102, 3, 15, 3, Decimal(".20")),
    (9103, 1, 0, 0, None), (9104, 1, 2, 1, Decimal(".50")),
)
TOTAIS_MASSA = {
    "empresa_usuaria": 2, "produto": 1, "cep": 1, "empresa": 2,
    "estabelecimento": 2, "perfil_cliente_ideal": 4, "perfil_cnae": 5,
    "prospeccao": 6, "lead": 5,
}
CNPJ = "92000001000154"
SEM_CEP = "92000002000107"
TRIGGER = "trg_lead_validar_transicao_contato"
PROCEDURE = "sp_listar_leads_prioritarios"


class FalhaValidacao(Exception):
    """Mensagem controlada que pode ser gravada na evidência."""


def exigir(condicao, mensagem):
    if not condicao:
        raise FalhaValidacao(mensagem)


def identidade_docker():
    # A identidade fornecida pelo operador contém apenas Name, Running,
    # Hostname e Ports, obtidos pelo docker inspect indicado no README.
    dados = os.environ.get("RADARLEAD_SBD_DOCKER_IDENTIDADE")
    if not dados:
        formato = "{{json .Name}} {{json .State.Running}} {{json .Config.Hostname}} {{json .NetworkSettings.Ports}}"
        resultado = subprocess.run(
            ["docker", "inspect", "--type", "container", "--format", formato, "radarlead-mysql"],
            capture_output=True, text=True, check=False, timeout=10,
        )
        exigir(resultado.returncode == 0, "Docker não permitiu inspecionar radarlead-mysql nesta sessão.")
        dados = resultado.stdout
    decoder = json.JSONDecoder()
    campos = []
    for _ in range(4):
        valor, fim = decoder.raw_decode(dados.lstrip())
        campos.append(valor)
        dados = dados.lstrip()[fim:]
    nome, ativo, hostname, portas = campos
    publicadas = (portas or {}).get("3306/tcp") or []
    exigir(not dados.strip() and nome == "/radarlead-mysql" and ativo is True
           and isinstance(hostname, str) and bool(hostname)
           and any(p["HostPort"] == "3307" and p["HostIp"] in ("127.0.0.1", "0.0.0.0")
                   for p in publicadas), "Contêiner ou mapeamento TCP diferente do ambiente de SBD.")
    return hostname


def consulta(cur, sql, parametros=None):
    cur.execute(sql, parametros)
    return cur.fetchall()


def comandos(arquivo):
    delimitador = ";"
    bloco = []
    for linha in (PASTA / arquivo).read_text(encoding="utf-8").splitlines():
        trecho = linha.strip()
        if not trecho or trecho.startswith("--"):
            continue
        if trecho.startswith("DELIMITER "):
            exigir(not bloco, f"DELIMITER no meio de um comando em {arquivo}.")
            delimitador = trecho.split()[1]
            continue
        bloco.append(linha)
        if trecho.endswith(delimitador):
            yield "\n".join(bloco).rstrip()[:-len(delimitador)].strip()
            bloco.clear()
    exigir(not bloco, f"Comando sem delimitador em {arquivo}.")


def registros(cur):
    return {tabela: Counter(consulta(cur, f"SELECT * FROM `{tabela}`")) for tabela in sorted(TABELAS)}


def sql_normalizado(sql):
    return re.sub(r"\s+", " ", sql.strip()).rstrip(";").casefold()


def instalar(cur, arquivo, tipo, nome, sql_metadados, marcador):
    comandos_sql = list(comandos(arquivo))
    exigir(len(comandos_sql) == 1, f"Esperado um comando em {arquivo}.")
    definicao = comandos_sql[0]
    existentes = consulta(cur, sql_metadados, (BANCO, nome))
    if existentes:
        corpo = marcador + definicao.split(marcador, 1)[1]
        exigir(sql_normalizado(existentes[0][0] or "") == sql_normalizado(corpo),
               f"{tipo} existente com corpo diferente. Revise antes de substituir.")
        return "reutilizado"
    cur.execute(definicao)
    return "criado"


def conferir_massa_existente(cur, massa):
    # Reutiliza as colunas e valores do fixture. Os literais deste script
    # deliberadamente não usam parênteses ou aspas dentro dos textos.
    for sql in massa[1:-1]:
        cabecalho = re.fullmatch(r"INSERT INTO (`?\w+`?)\s*\(([^)]+)\)\s*VALUES\s*(.*)", sql, re.S)
        exigir(cabecalho is not None, "INSERT da massa fora do formato previsto.")
        tabela, lista_colunas, valores = cabecalho.groups()
        colunas = [c.strip() for c in lista_colunas.split(",")]
        for tupla in re.findall(r"\(([^()]*)\)", valores):
            literais = re.findall(r"'[^']*'|NULL|-?\d+(?:\.\d+)?", tupla)
            exigir(len(literais) == len(colunas), f"Valores inesperados na massa de {tabela}.")
            params = [None if v == "NULL" else v.strip("'") for v in literais]
            condicoes = [f"`{coluna}` <=> %s" for coluna in colunas]
            if tabela == "`lead`" and params[0] == "9101":
                condicoes[-1] = "status_contato IN (%s, 'contatado')"
            sql_check = f"SELECT COUNT(*) FROM {tabela} WHERE " + " AND ".join(condicoes)
            exigir(consulta(cur, sql_check, params) == ((1,),), f"Registro existente diverge da massa de {tabela}.")


def preparar_massa(cur, antes, somente_existente=False):
    marcadores = (
        ("empresa_usuaria", "id IN (9101,9102) OR cnpj IN ('91000001000191','91000002000136')"),
        ("produto", "id=9101"),
        ("cep", "cep='00091001'"),
        ("empresa", "cnpj_basico IN ('92000001','92000002')"),
        ("estabelecimento", "cnpj IN ('92000001000154','92000002000107')"),
        ("perfil_cliente_ideal", "id BETWEEN 9101 AND 9104"),
        ("perfil_cnae", "perfil_id BETWEEN 9101 AND 9104"),
        ("prospeccao", "id BETWEEN 9101 AND 9106"),
        ("lead", "prospeccao_id BETWEEN 9101 AND 9106"),
    )
    achados = {t: consulta(cur, f"SELECT COUNT(*) FROM `{t}` WHERE {filtro}")[0][0]
               for t, filtro in marcadores}
    massa = list(comandos("07_massa_demonstracao.sql"))
    exigir(massa[0] == "START TRANSACTION" and massa[-1] == "COMMIT"
           and all(sql.startswith("INSERT INTO ") for sql in massa[1:-1]),
           "Estrutura inesperada no script de massa.")
    if any(achados.values()):
        exigir(achados == TOTAIS_MASSA, "Massa parcial ou IDs em conflito. Nenhum INSERT foi executado.")
        conferir_massa_existente(cur, massa)
        estados = consulta(cur, "SELECT status_contato FROM `lead` WHERE prospeccao_id=9101 ORDER BY cnpj")
        exigir(estados in ((("novo",), ("novo",)), (("contatado",), ("contatado",))),
               "A massa contém apenas parte do lote confirmado. Revise os status antes de prosseguir.")
        return False, antes
    exigir(not somente_existente, "A retomada exige a massa já persistida. Nenhum INSERT foi executado.")
    # Preserva a transação da massa e valida as diferenças antes do commit.
    cur.execute(massa[0])
    for sql in massa[1:-1]:
        cur.execute(sql)
    conferir_massa_existente(cur, massa)
    depois = registros(cur)
    exigir(all(antes[t] <= depois[t] and sum((depois[t] - antes[t]).values()) == TOTAIS_MASSA.get(t, 0)
               for t in TABELAS), "A carga produziu diferenças fora dos registros previstos.")
    cur.execute(massa[-1])
    return True, depois


def validar_views(cur):
    for nome in ("vw_perfil_desempenho", "vw_lead_contexto"):
        exigir(bool(consulta(cur, f"SHOW CREATE VIEW {nome}")), f"Definição ausente: {nome}.")
    linhas = consulta(cur, """
        SELECT perfil_id, total_prospeccoes_concluidas, total_empresas_avaliadas,
               total_leads, taxa_geracao_leads
        FROM vw_perfil_desempenho WHERE perfil_id BETWEEN 9101 AND 9104 ORDER BY perfil_id
    """)
    exigir(linhas == PERFIS, "Os totais ou taxas dos quatro perfis diferem da massa esperada.")
    contexto = consulta(cur, """
        SELECT prospeccao_id, cnpj, empresa_usuaria_id, municipio_nome, uf
        FROM vw_lead_contexto WHERE prospeccao_id BETWEEN 9101 AND 9106 ORDER BY prospeccao_id, cnpj
    """)
    esperado = (
        (9101, CNPJ, 9101, "Goiânia", "GO"), (9101, SEM_CEP, 9101, None, None),
        (9102, CNPJ, 9101, "Goiânia", "GO"), (9104, CNPJ, 9101, "Goiânia", "GO"),
        (9106, CNPJ, 9102, "Goiânia", "GO"),
    )
    exigir(contexto == esperado,
           f"Contexto dos leads divergente. Esperado: {esperado!r}. Observado: {contexto!r}.")
    for sql in comandos("01_validar_views.sql"):
        linhas = consulta(cur, sql)
        if sql.startswith("WITH esperado") or "\nHAVING COUNT(v.cnpj)" in sql:
            exigir(not linhas, "Foram encontradas divergências entre views e tabelas.")
        if "AS linhas_originais" in sql:
            exigir(linhas[0][0] == linhas[0][1], "As contagens globais de leads divergem.")


def erro_45000(acao, mensagem, pymysql):
    try:
        acao()
    except pymysql.MySQLError as erro:
        exigir(erro.args == (1644, mensagem), "O MySQL devolveu um erro diferente do SIGNAL esperado.")
    else:
        raise FalhaValidacao("Uma operação inválida foi aceita.")


def validar_trigger(abrir, pymysql, confirmada):
    mensagem = "Transicao de status_contato invalida"
    comeco = "contatado" if confirmada else "novo"
    with abrir() as conexao, conexao.cursor() as cur:
        cur.execute("START TRANSACTION")
        cur.execute("SAVEPOINT testar_contato")
        sql = "UPDATE `lead` SET status_contato=%s WHERE prospeccao_id=%s AND cnpj=%s"

        def mudar(status, prospeccao=9101, cnpj=SEM_CEP):
            cur.execute(sql, (status, prospeccao, cnpj))

        def conferir(status):
            real = consulta(cur, "SELECT status_contato FROM `lead` WHERE prospeccao_id=9101 AND cnpj=%s", (SEM_CEP,))
            exigir(real == ((status,),), "A transição válida não produziu o estado esperado.")

        try:
            mudar(comeco)
            conferir(comeco)
            mudar("contatado")
            conferir("contatado")
            mudar("convertido")
            conferir("convertido")
            erro_45000(lambda: mudar("novo"), mensagem, pymysql)
            conferir("convertido")
            cur.execute("ROLLBACK TO SAVEPOINT testar_contato")
            # Em outra chave ainda 'novo', testa o salto proibido e o descarte.
            erro_45000(lambda: mudar("convertido", 9106, CNPJ), mensagem, pymysql)
            mudar("descartado", 9106, CNPJ)
            exigir(consulta(cur, "SELECT status_contato FROM `lead` WHERE prospeccao_id=9106 AND cnpj=%s",
                            (CNPJ,)) == (("descartado",),), "O descarte não foi aplicado.")
            erro_45000(lambda: mudar("contatado", 9106, CNPJ), mensagem, pymysql)
            mudar("descartado")
            conferir("descartado")
        finally:
            cur.execute("ROLLBACK TO SAVEPOINT testar_contato")


def validar_procedure(cur, api, pymysql, confirmada):
    fila = api["listar_prioritarios"]
    linhas = fila(cur, 9101, 9101, 50, 100)
    exigir(tuple(l[3] for l in linhas) == (() if confirmada else (CNPJ, SEM_CEP)),
           "Fila inesperada para a execução 9101.")
    exigir(tuple(l[3] for l in fila(cur, 9102, 9106, 100, 1)) == (CNPJ,),
           "Limite de nota inclusivo ou escopo da empresa incorreto.")
    if not confirmada:
        exigir(tuple(l[3] for l in fila(cur, 9101, 9101, 50, 1)) == (CNPJ,),
               "Limite ou ordenação por pontuação incorretos.")
    for args in ((9102, 9101, 0, 10), (9101, 9104, 0, 10), (9101, 9103, 0, 10),
                 (9102, 9106, 0, 100)):
        linhas = fila(cur, *args)
        exigir(len(linhas) == int(args[1] == 9106), "Resultado vazio ou limite máximo divergente.")
    if not confirmada:
        cur.execute("SAVEPOINT empate_prioritarios")
        try:
            cur.execute(
                "UPDATE `lead` SET pontuacao=100 WHERE prospeccao_id=9101 AND cnpj=%s", (SEM_CEP,)
            )
            linhas = fila(cur, 9101, 9101, 100, 2)
            exigir(tuple(l[3] for l in linhas) == (CNPJ, SEM_CEP), "O empate não foi ordenado por CNPJ.")
        finally:
            cur.execute("ROLLBACK TO SAVEPOINT empate_prioritarios")
    for args in ((None, 9101, 0, 10), (9101, 0, 0, 10), (9101, 9101, -1, 10),
                 (9101, 9101, 101, 10), (9101, 9101, 0, 0), (9101, 9101, 0, 101)):
        erro_45000(lambda: fila(cur, *args), "Parametros invalidos para fila de leads", pymysql)


def validar_consultas(cur, confirmada):
    filtros = (
        lambda r: r[1] in range(9101, 9105),
        lambda r: r[0] in range(9101, 9107),
        lambda r: r[0] in range(9101, 9105),
        lambda r: r[0] in range(9101, 9105),
        lambda r: r[1] in range(9101, 9105),
    )
    esperados = (
        ((9101, 9101, "OBJ-02 Sem prospeccao"),),
        ((9101, 9102, 4, 2, 50), (9106, 9104, 2, 1, 50),
         (9102, 9102, 8, 1, Decimal("12.5")), (9103, 9102, 3, 0, 0), (9105, 9103, 0, 0, None)),
        ((9104, 9106, CNPJ, 100, 1),),
        ((9102, CNPJ, 2),),
        ((9102, 9104, "5208707", "Goiânia", "GO", 1),) if confirmada else (
            (9101, 9102, None, None, None, 1), (9101, 9102, "5208707", "Goiânia", "GO", 1),
            (9102, 9104, "5208707", "Goiânia", "GO", 1),
        ),
    )
    for numero, (sql, filtro, esperado) in enumerate(
        zip(comandos("05_consultas_individuais.sql"), filtros, esperados, strict=True), 1
    ):
        exigir(tuple(filter(filtro, consulta(cur, sql))) == esperado, f"Resposta divergente na consulta Q{numero}.")


def validar_transacao(abrir, api, pymysql, registrar, status_inicial, confirmada):
    erro_45000(lambda: api["registrar_contatos"](False, abrir),
               "Transicao de status_contato invalida", pymysql)
    exigir(api["consultar_status"](abrir) == status_inicial,
           "O ROLLBACK Python deixou alterações persistidas.")
    registrar("OBJ-07: ROLLBACK do lote Python confirmado em outra conexão.")

    inicio_a, update1, update2, finalizar, inicio_b, alterar, leitura, invalido, rollback, leitura_final = comandos(
        "04_transacao_contatos.sql"
    )
    if not confirmada:
        with abrir() as conexao, conexao.cursor() as cur:
            cur.execute(inicio_a)
            for sql in (update1, update2):
                cur.execute(sql)
                exigir(cur.rowcount == 1, "O lote SQL não atualizou exatamente uma linha por comando.")
            cur.execute(finalizar)
        registrar("OBJ-05: COMMIT do lote SQL executado.")
    else:
        registrar("OBJ-05: COMMIT já estava refletido na massa; novo COMMIT de escrita não testado nesta execução.")

    with abrir() as conexao, conexao.cursor() as cur:
        cur.execute(inicio_b)
        cur.execute(alterar)
        exigir(cur.rowcount == 1 and consulta(cur, leitura) == (("contatado",),),
               "A sessão não observou a primeira alteração do lote SQL.")
        erro_45000(lambda: cur.execute(invalido), "Transicao de status_contato invalida", pymysql)
        cur.execute(rollback)
    esperado = tuple((*linha[:2], "contatado") if linha[0] == 9101 else linha for linha in status_inicial)
    with abrir() as conexao, conexao.cursor() as cur:
        exigir(consulta(cur, leitura_final) == esperado, "O estado após COMMIT e ROLLBACK diverge do esperado.")
    registrar("OBJ-05: ROLLBACK SQL e estados persistidos conferidos em outra conexão.")


def validar(abrir, hostname, api, pymysql, registrar, somente_existente=False):
    with abrir() as conexao, conexao.cursor() as cur:
        banco, versao = api["verificar_instancia"](cur)
        sessao = consulta(cur, "SELECT @@hostname, @@port, @@character_set_connection, @@foreign_key_checks")[0]
        exigir(sessao == (hostname, 3306, "utf8mb4", 1),
               "A sessão MySQL não coincide com o contêiner e a configuração esperados.")
        tabelas = dict(consulta(cur, """
            SELECT TABLE_NAME, ENGINE FROM information_schema.TABLES
            WHERE TABLE_SCHEMA=%s AND TABLE_TYPE='BASE TABLE'
        """, (BANCO,)))
        exigir(tabelas == dict.fromkeys(TABELAS, "InnoDB"), "O banco não contém as 15 tabelas InnoDB esperadas.")
        exigir(len(consulta(cur, "SHOW CREATE VIEW vw_prospeccao_resumo")) == 1, "Resumo compartilhado ausente.")
        chaves_lead = consulta(cur, """
            SELECT COLUMN_NAME FROM information_schema.KEY_COLUMN_USAGE
            WHERE TABLE_SCHEMA=%s AND TABLE_NAME='lead' AND CONSTRAINT_NAME='PRIMARY'
            ORDER BY ORDINAL_POSITION
        """, (BANCO,))
        exigir(chaves_lead == (("prospeccao_id",), ("cnpj",)), "Chave primária de lead incompatível.")
        ddl_oficial = (PASTA.parents[1] / "sql/mysql/schema.sql").read_text(encoding="utf-8")
        fks_oficiais = set(re.findall(r"CONSTRAINT\s+(\w+)\s+FOREIGN KEY", ddl_oficial))
        fks_instaladas = {linha[0] for linha in consulta(cur, """
            SELECT CONSTRAINT_NAME FROM information_schema.REFERENTIAL_CONSTRAINTS
            WHERE CONSTRAINT_SCHEMA=%s
        """, (BANCO,))}
        exigir(fks_oficiais <= fks_instaladas, "Há chaves estrangeiras oficiais ausentes no banco.")
        indices_oficiais = set(re.findall(r"CREATE INDEX (\w+)", ddl_oficial))
        indices_instalados = {linha[0] for linha in consulta(cur, """
            SELECT DISTINCT INDEX_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=%s
        """, (BANCO,))}
        exigir(indices_oficiais <= indices_instalados, "Há índices oficiais ausentes no banco.")
        exigir(consulta(cur, """
            SELECT COUNT(*) FROM information_schema.TRIGGERS
            WHERE TRIGGER_SCHEMA=%s AND EVENT_OBJECT_TABLE='empresa_usuaria'
              AND TRIGGER_NAME IN ('trg_empresa_usuaria_cnpj_ins','trg_empresa_usuaria_cnpj_upd')
        """, (BANCO,)) == ((2,),), "Triggers compartilhadas de CNPJ ausentes.")
        exigir(consulta(cur, "SELECT fn_cnpj_valido('91000001000191'), fn_cnpj_valido('91000002000136')")
               == ((1, 1),), "O validador compartilhado rejeitou os CNPJs sintéticos.")
        exigir(consulta(cur, "SELECT COUNT(*) FROM empresa_usuaria WHERE cnpj='12345678000195'") == ((1,),)
               and consulta(cur, "SELECT COUNT(*) FROM municipio WHERE codigo_ibge IN ('5208707','5205109')") == ((2,),)
               and consulta(cur, "SELECT COUNT(*) FROM cnae WHERE codigo IN ('6204000','5611201','4520001')") == ((3,),)
               and consulta(cur, "SELECT COUNT(*) FROM natureza_juridica WHERE codigo='2062'") == ((1,),)
               and consulta(cur, "SELECT COUNT(*) FROM situacao_cadastral WHERE codigo='02'") == ((1,),)
               and consulta(cur, "SELECT COUNT(*) FROM motivo_situacao WHERE codigo='00'") == ((1,),),
               "Seeds compartilhados incompletos.")
        registrar(f"Instância confirmada: radarlead-mysql, 127.0.0.1:3307, {banco}, MySQL {versao}, 15 tabelas InnoDB.")
        antes = registros(cur)
        registrar("Contagens iniciais: " + ", ".join(f"{t}={sum(r.values())}" for t, r in antes.items()))
        inseriu, base = preparar_massa(cur, antes, somente_existente)
        registrar(f"Massa inserida: {TOTAIS_MASSA}" if inseriu else "Massa existente: chaves e quantidades conferidas; sem reinserção.")
        for _ in range(2):
            for sql in comandos("01_views.sql"):
                cur.execute(sql)
        validar_views(cur)
        registrar("OBJ-02: 2 views aplicadas duas vezes; 4 perfis, 5 leads sintéticos e contagens globais conferidos.")
        trigger = instalar(cur, "02_trigger_contato.sql", "Trigger", TRIGGER,
                           "SELECT ACTION_STATEMENT FROM information_schema.TRIGGERS WHERE TRIGGER_SCHEMA=%s AND TRIGGER_NAME=%s",
                           "BEGIN")
        procedure = instalar(cur, "03_procedure_leads.sql", "Procedure", PROCEDURE,
                             "SELECT ROUTINE_DEFINITION FROM information_schema.ROUTINES WHERE ROUTINE_SCHEMA=%s AND ROUTINE_NAME=%s AND ROUTINE_TYPE='PROCEDURE'",
                             "BEGIN")
        registrar(f"Objetos instalados: trigger {trigger}; procedimento {procedure}.")

    status = api["consultar_status"](abrir)
    exigir(tuple(l[:2] for l in status) == ((9101, CNPJ), (9101, SEM_CEP), (9102, CNPJ), (9104, CNPJ)),
           "As chaves usadas pela transação diferem da massa esperada.")
    estados = tuple(linha[2] for linha in status)
    confirmada = estados == ("contatado", "contatado", "contatado", "novo")
    exigir(confirmada or estados == ("novo", "novo", "contatado", "novo"),
           "Status sintéticos diferentes da massa original ou já confirmada.")
    validar_trigger(abrir, pymysql, confirmada)
    registrar("OBJ-03: estados iguais, contato, conversão, descarte e transições proibidas conferidos.")
    with abrir() as conexao, conexao.cursor() as cur:
        validar_procedure(cur, api, pymysql, confirmada)
        registrar("OBJ-04: escopo, filtro, limites, resultados vazios e erros 1644 conferidos.")
        registrar("OBJ-04: desempate e ordenação da fila conferidos." if not confirmada else
                  "OBJ-04: desempate não repetido, pois a fila original já foi processada.")
        validar_consultas(cur, confirmada)
        registrar("OBJ-06: cinco consultas conferidas contra resultados esperados da massa.")
        exigir(tuple(l[1] for l in api["consultar_perfis"](cur, 9101) if 9101 <= l[1] <= 9104) == (9101, 9102, 9103),
               "A leitura Python de desempenho retornou perfis divergentes.")
        registrar("OBJ-07: leituras parametrizadas da view e da procedure executadas via GerenciadorConexaoMySQL.")

    with abrir() as conexao, conexao.cursor() as cur:
        exigir(registros(cur) == base, "Foram observadas mudanças durante os testes que deveriam preservar a massa.")
    validar_transacao(abrir, api, pymysql, registrar, status, confirmada)
    previsto = {t: r.copy() for t, r in base.items()}
    if not confirmada:
        for linha in base["lead"]:
            if linha[:2] in ((9101, CNPJ), (9101, SEM_CEP)):
                previsto["lead"][linha] -= 1
                previsto["lead"][(*linha[:-1], "contatado")] += 1
    with abrir() as conexao, conexao.cursor() as cur:
        exigir(registros(cur) == previsto, "A comparação final encontrou mudanças além dos dois status autorizados.")
    registrar("OBJ-08: conteúdo das 15 tabelas conferido; apenas as inclusões da massa e os dois status previstos podem diferir.")


def diagnosticar_contexto(abrir, hostname, api, registrar):
    with abrir() as conexao, conexao.cursor() as cur:
        api["verificar_instancia"](cur)
        exigir(consulta(cur, "SELECT @@hostname, @@port") == ((hostname, 3306),),
               "A sessão MySQL não coincide com o contêiner esperado.")
        cur.execute("START TRANSACTION READ ONLY")
        municipio = consulta(cur, """
            SELECT codigo_ibge, nome, uf, CHARSET(nome), HEX(nome),
                   HEX(CONVERT(nome USING utf8mb4))
            FROM municipio WHERE codigo_ibge = '5208707'
        """)
        contexto = consulta(cur, """
            SELECT prospeccao_id, cnpj, empresa_usuaria_id, municipio_nome, uf
            FROM vw_lead_contexto WHERE prospeccao_id BETWEEN 9101 AND 9106
            ORDER BY prospeccao_id, cnpj
        """)
        registrar(f"Município de origem (IBGE, nome, UF, charset, bytes, UTF-8): {municipio!r}")
        registrar(f"Linhas da view (tipos Python preservados): {contexto!r}")


def auditar_seeds(cur, registrar):
    # Somente chaves e campos textuais gravados pelos seeds compartilhados.
    cadastros = (
        ("municipio", "codigo_ibge", "nome", {"5208707": "Goiânia", "5205109": "Catalão"}),
        ("cnae", "codigo", "descricao", {
            "6204000": "Consultoria em tecnologia da informação",
            "5611201": "Restaurantes e similares",
            "4520001": "Manutenção e reparação mecânica de veículos",
        }),
        ("situacao_cadastral", "codigo", "descricao", {
            "00": "NÃO INFORMADA", "01": "NULA", "02": "ATIVA",
            "03": "SUSPENSA", "04": "INAPTA", "08": "BAIXADA",
        }),
        ("motivo_situacao", "codigo", "descricao", {"00": "SEM MOTIVO"}),
        ("natureza_juridica", "codigo", "descricao", {
            "0000": "NÃO INFORMADA", "2062": "Sociedade Empresária Limitada",
        }),
        ("empresa_usuaria", "cnpj", "nome", {"12345678000195": "Empresa usuária padrão"}),
    )
    divergencias = 0
    for tabela, chave, coluna, esperados in cadastros:
        marcadores = ", ".join(["%s"] * len(esperados))
        sql = f"SELECT {chave}, {coluna} FROM {tabela} WHERE {chave} IN ({marcadores})"
        atuais = dict(consulta(cur, sql, tuple(esperados)))
        for codigo, esperado in esperados.items():
            if atuais.get(codigo) == esperado:
                continue
            divergencias += 1
            variantes = {esperado.encode("utf-8").decode(codec, errors="replace")
                         for codec in ("cp1252", "latin-1")}
            if codigo not in atuais:
                motivo = "registro ausente"
            elif atuais[codigo] in variantes:
                motivo = "mesmo padrão de corrupção UTF-8"
            else:
                motivo = "texto diverge do seed; causa não classificada"
            registrar(f"Auditoria: {tabela}.{coluna}, chave {codigo}: {motivo}.")
    registrar(f"Auditoria antes da correção: {divergencias} divergências em 15 registros dos seeds.")


def corrigir_cadastro(abrir, hostname, api, registrar):
    corrompido = "476F69C383C2A26E6961"
    correto = "476F69C3A26E6961"
    with abrir() as conexao, conexao.cursor() as cur:
        api["verificar_instancia"](cur)
        exigir(consulta(cur, "SELECT @@hostname, @@port") == ((hostname, 3306),),
               "A sessão MySQL não coincide com o contêiner esperado.")
        exigir(consulta(cur, """
            SELECT ENGINE FROM information_schema.TABLES
            WHERE TABLE_SCHEMA=%s AND TABLE_NAME='municipio'
        """, (BANCO,)) == (("InnoDB",),), "O cadastro de municípios deve ser transacional.")
        cur.execute("START TRANSACTION")
        antes = registros(cur)
        preparar_massa(cur, antes, somente_existente=True)
        auditar_seeds(cur, registrar)
        linha = consulta(cur, """
            SELECT uf, CHARSET(nome), HEX(nome) FROM municipio
            WHERE codigo_ibge='5208707' FOR UPDATE
        """)
        if linha == (("GO", "utf8mb4", correto),):
            registrar("IBGE 5208707 já contém os bytes corretos. Nenhuma alteração cadastral executada.")
            return
        exigir(linha == (("GO", "utf8mb4", corrompido),),
               "O município diverge do estado exato autorizado para correção.")
        cur.execute("""
            UPDATE municipio SET nome=CONVERT(UNHEX(%s) USING utf8mb4)
            WHERE codigo_ibge='5208707' AND uf='GO' AND HEX(nome)=%s
        """, (correto, corrompido))
        exigir(cur.rowcount == 1, "A correção deve afetar exatamente um município.")
        anterior = next(linha for linha in antes["municipio"] if linha[0] == "5208707")
        antes["municipio"] -= Counter({anterior: 1})
        corrigido = (anterior[0], "Goiânia", *anterior[2:])
        antes["municipio"][corrigido] += 1
        exigir(registros(cur) == antes, "A correção alterou dados além do nome autorizado.")
    registrar(f"COMMIT cadastral: municipio.nome, IBGE 5208707, HEX {corrompido} → {correto}.")
    registrar("Comparação das 15 tabelas confirmou a preservação das demais colunas e registros.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    opcoes = parser.add_mutually_exclusive_group()
    opcoes.add_argument("--diagnosticar-contexto", action="store_true",
                        help="Consulta somente o município e os leads de demonstração.")
    opcoes.add_argument("--corrigir-cadastro-e-retomar", action="store_true",
                        help="Corrige o nome do município confirmado e valida a massa já existente.")
    args = parser.parse_args()
    caminho = PASTA / "evidencias" / f"mysql-{datetime.now(ZoneInfo('America/Sao_Paulo')):%Y%m%d-%H%M%S-%f}.md"
    etapa = "pré-verificação"
    with caminho.open("x", encoding="utf-8") as arquivo:
        def registrar(mensagem):
            print(mensagem)
            print(mensagem, file=arquivo, flush=True)

        registrar("# Validação MySQL do RadarLead · SBD")
        try:
            import pymysql
            api = runpy.run_path(str(PASTA / "06_exemplos_integracao.py"))
            from src.persistencia.conexao_mysql import GerenciadorConexaoMySQL

            hostname = identidade_docker()
            exigir(sys.stdin.isatty(), "Execute em um terminal interativo para informar as credenciais.")
            with warnings.catch_warnings():
                warnings.simplefilter("error", getpass.GetPassWarning)
                usuario = getpass.getpass("Usuário MySQL de SBD: ")
                senha = getpass.getpass("Senha MySQL de SBD: ")

            def abrir():
                return GerenciadorConexaoMySQL(host="127.0.0.1", port=3307, database=BANCO,
                                              user=usuario, password=senha)

            if args.diagnosticar_contexto:
                etapa = "diagnóstico somente leitura"
                diagnosticar_contexto(abrir, hostname, api, registrar)
            else:
                if args.corrigir_cadastro_e_retomar:
                    etapa = "correção cadastral"
                    evidencia_cadastro = caminho.with_name(caminho.name.replace("mysql-", "cadastro-", 1))
                    registrar(f"Evidência cadastral separada: {evidencia_cadastro.name}")
                    with evidencia_cadastro.open("x", encoding="utf-8") as cadastro:
                        def registrar_cadastro(mensagem):
                            print(mensagem)
                            print(mensagem, file=cadastro, flush=True)

                        registrar_cadastro("# Auditoria e correção cadastral de SBD")
                        try:
                            corrigir_cadastro(abrir, hostname, api, registrar_cadastro)
                        except (Exception, KeyboardInterrupt):
                            registrar_cadastro("Correção interrompida. Consulte a evidência da execução.")
                            raise
                etapa = "validação MySQL"
                validar(abrir, hostname, api, pymysql, registrar,
                        somente_existente=args.corrigir_cadastro_e_retomar)
        except FalhaValidacao as erro:
            registrar(f"INTERROMPIDO ({etapa}): {erro}")
            return 1
        except (Exception, KeyboardInterrupt) as erro:
            if isinstance(erro, ModuleNotFoundError) and erro.name == "pymysql":
                registrar("INTERROMPIDO: use o Python com PyMySQL, dependência já declarada pelo projeto.")
            else:
                causa = erro.__cause__ or erro
                codigo = causa.args[0] if causa.args and isinstance(causa.args[0], int) else "indisponível"
                registrar(f"INTERROMPIDO ({etapa}): {type(causa).__name__}, código {codigo}.")
            return 1
        finally:
            print(f"Evidência: {caminho}")
        registrar("Diagnóstico concluído." if args.diagnosticar_contexto else "Validação concluída.")


if __name__ == "__main__":
    raise SystemExit(main())
