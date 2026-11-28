"""OBJ-07 | Executar com python -B a partir da raiz do RadarLead."""

import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

CNPJ_COM_CEP = "92000001000154"
CNPJ_SEM_CEP = "92000002000107"


def conectar():
    from src.persistencia.conexao_mysql import GerenciadorConexaoMySQL, parametros_da_url

    url = os.environ.get("RADARLEAD_SBD_MYSQL_URL", "")
    try:
        parametros = parametros_da_url(url)
    except Exception:
        raise ValueError("Configure RADARLEAD_SBD_MYSQL_URL para o banco de SBD.") from None
    if (parametros.get("host"), parametros.get("port"), parametros.get("database")) != (
        "127.0.0.1", 3307, "radarlead_sbd_teste"
    ):
        raise ValueError("Conexão fora do endereço e do banco autorizados para SBD.")
    return GerenciadorConexaoMySQL(**parametros)


def verificar_instancia(cursor):
    cursor.execute("SELECT DATABASE(), VERSION()")
    banco, versao = cursor.fetchone()
    if banco != "radarlead_sbd_teste" or not re.match(r"^8[.]0[.]46(?:$|[-+])", versao):
        raise ValueError("O schema ou a versão do servidor não corresponde ao ambiente de SBD.")
    return banco, versao


def consultar_perfis(cursor, empresa):
    cursor.execute(
        "SELECT * FROM vw_perfil_desempenho WHERE empresa_usuaria_id = %s ORDER BY perfil_id",
        (empresa,),
    )
    return cursor.fetchall()


def listar_prioritarios(cursor, empresa, prospeccao, pontuacao, limite):
    cursor.execute(
        "CALL sp_listar_leads_prioritarios(%s, %s, %s, %s)",
        (empresa, prospeccao, pontuacao, limite),
    )
    linhas = cursor.fetchall()
    while cursor.nextset():
        pass
    return linhas


def alterar_contato(cursor, prospeccao, cnpj, anterior, novo):
    cursor.execute(
        """UPDATE `lead` SET status_contato = %s
           WHERE prospeccao_id = %s AND cnpj = %s AND status_contato = %s""",
        (novo, prospeccao, cnpj, anterior),
    )
    if cursor.rowcount != 1:
        raise ValueError("O status anterior do lead sintético difere do esperado.")


def registrar_contatos(sucesso, abrir=conectar):
    # Apenas as chaves fixas da massa. O gerenciador confirma ou desfaz a
    # transação inteira, inclusive quando a segunda atualização é rejeitada.
    with abrir() as conexao, conexao.cursor() as cursor:
        verificar_instancia(cursor)
        if sucesso:
            alterar_contato(cursor, 9101, CNPJ_COM_CEP, "novo", "contatado")
            alterar_contato(cursor, 9101, CNPJ_SEM_CEP, "novo", "contatado")
        else:
            alterar_contato(cursor, 9104, CNPJ_COM_CEP, "novo", "contatado")
            alterar_contato(cursor, 9102, CNPJ_COM_CEP, "contatado", "novo")


def consultar_status(abrir=conectar):
    with abrir() as conexao, conexao.cursor() as cursor:
        verificar_instancia(cursor)
        cursor.execute(
            """SELECT prospeccao_id, cnpj, status_contato FROM `lead`
               WHERE (prospeccao_id, cnpj) IN ((9101, %s), (9101, %s), (9102, %s), (9104, %s))
               ORDER BY prospeccao_id, cnpj""",
            (CNPJ_COM_CEP, CNPJ_SEM_CEP, CNPJ_COM_CEP, CNPJ_COM_CEP),
        )
        return cursor.fetchall()


def main():
    try:
        import pymysql
    except ImportError:
        print("Use um Python com a dependência PyMySQL do projeto.", file=sys.stderr)
        return 1

    try:
        with conectar() as conexao, conexao.cursor() as cursor:
            print("MySQL:", verificar_instancia(cursor))
            print("Perfis:", consultar_perfis(cursor, 9101))
            print("Fila:", listar_prioritarios(cursor, 9101, 9101, 50, 10))
    except Exception as erro:
        # Evita publicar URL ou detalhes de conexão em logs da demonstração.
        codigo = erro.args[0] if erro.args and isinstance(erro.args[0], int) else None
        print(f"Falha na demonstração ({type(erro).__name__}, código {codigo}).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
