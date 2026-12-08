"""Demonstração dos conceitos de POO do RadarLead (para a apresentação).

Rode na raiz do projeto:
    python demonstracao_poo.py            # pausa a cada seção (Enter continua)
    python demonstracao_poo.py --rapido   # roda tudo de uma vez

Usa as classes reais do projeto. Não precisa de banco nem de internet.
"""
import sys
import tempfile
import threading
import time
from pathlib import Path
from unittest import mock

from src.dominio.empresa import Empresa
from src.dominio.entidade import EntidadeDominio, EntidadePersistida
from src.dominio.lead import Lead
from src.dominio.perfil import Perfil
from src.dominio.prospeccao import Prospeccao
from src.excecoes import (DadosInvalidosError, PerfilInvalidoError,
                          PersistenciaError, RadarLeadError)
from src.integracoes.brasilapi import ClienteBrasilAPI
from src.persistencia.conexao_mysql import GerenciadorConexaoMySQL
from src.persistencia.repositorio import Repositorio
from src.persistencia.repositorio_json import RepositorioJson
from src.persistencia.repositorio_memoria import RepositorioMemoria
from src.Recomendadores.base import Recomendador

RAPIDO = "--rapido" in sys.argv


def secao(numero, titulo, arquivo):
    print("\n" + "=" * 70)
    print(f"{numero}. {titulo}")
    print(f"   Onde está no código: {arquivo}")
    print("=" * 70)


def pausa():
    if not RAPIDO:
        input("\n[Enter para o próximo conceito] ")


def perfil_exemplo():
    return Perfil("TI em Goiânia", ["6204000"], 3, "5208707")


# ---------------------------------------------------------------------------
secao(1, "CLASSES E OBJETOS", "src/dominio/perfil.py, empresa.py, lead.py")
perfil = perfil_exemplo()
lead = Lead("11222333000181", "Alfa Sistemas", 100, ["CNAE compatível: +50"])
print("Objeto Perfil :", perfil)
print("Objeto Lead   :", lead)
print("Atributos do perfil:", perfil.nome, "|", perfil.cnaes_desejados, "| pesos",
      perfil.peso_segmento, perfil.peso_porte, perfil.peso_localizacao)
pausa()

# ---------------------------------------------------------------------------
secao(2, "ENCAPSULAMENTO (validação ao criar e ao alterar)",
      "__post_init__ , __setattr__ e atributos protegidos em src/dominio/perfil.py e lead.py")
for descricao, acao in [
    ("criar Perfil sem CNAE", lambda: Perfil("X", [], 3, "5208707")),
    ("criar Perfil com porte 2 (só vale 0,1,3,5)", lambda: Perfil("X", ["6204000"], 2, "5208707")),
    ("alterar peso_segmento para -1", lambda: setattr(perfil, "peso_segmento", -1)),
    ("alterar pontuação do Lead para 150", lambda: setattr(lead, "pontuacao", 150)),
]:
    try:
        acao()
        print("  (sem erro?!)", descricao)
    except RadarLeadError as erro:
        print(f"  {descricao}\n     -> {type(erro).__name__}: {erro}")
perfil.atualizar_pesos(60, 20, 20)
print("atualizar_pesos(60, 20, 20) OK ->", perfil.peso_segmento, perfil.peso_porte, perfil.peso_localizacao)
try:
    perfil.atualizar_pesos(60, 20, 10)
except RadarLeadError as erro:
    print("atualizar_pesos(60, 20, 10) ->", type(erro).__name__, "(soma 90, objeto continua válido)")
pausa()

#outra secao
    def __init__(
        self,
        repositorio: Repositorio,
        recomendador,
        fonte_empresas: Optional[Callable[[Perfil], list[Empresa]]] = None,
        limite_leads: int = 25,
    ):
        self._repositorio = repositorio
        self._recomendador = recomendador
        self._fonte_empresas = fonte_empresas
        self._limite_leads = limite_leads

# ---------------------------------------------------------------------------
secao(3, "HERANÇA (3 níveis) e super()", "src/dominio/entidade.py; super().__post_init__() nas classes")
print("Perfil herda de       :", [c.__name__ for c in Perfil.__mro__[1:4]])
print("Lead herda de         :", [c.__name__ for c in Lead.__mro__[1:3]])
print("RepositorioJson herda :", RepositorioJson.__mro__[1].__name__,
      "(usa super() para reaproveitar a lógica)")
print("Perfil é EntidadeDominio?", isinstance(perfil, EntidadeDominio),
      "| é EntidadePersistida?", isinstance(perfil, EntidadePersistida))
print("Lead é EntidadePersistida?", isinstance(lead, EntidadePersistida), "(herda direto de EntidadeDominio)")
pausa()

# ---------------------------------------------------------------------------
secao(4, "CLASSES ABSTRATAS E INTERFACES (ABC / abstractmethod)",
      "EntidadeDominio, Repositorio (persistencia/repositorio.py), Recomendador (Recomendadores/base.py)")

from abc import ABC, abstractmethod
class Repositorio(ABC):

    # --- Perfis ------------------------------------------------------------

    @abstractmethod
    def salvar_perfil(self, perfil: Perfil) -> Perfil:
        """Grava o perfil. Sem id: cria e atribui um id. Com id: atualiza.

        Levanta PerfilNaoEncontradoError se o id informado não existir.
        """

    @abstractmethod
    def buscar_perfil(self, perfil_id: int) -> Perfil:
        """Devolve o perfil ou levanta PerfilNaoEncontradoError."""

    @abstractmethod
    def listar_perfis(self) -> list[Perfil]:
        """Todos os perfis, em ordem de cadastro."""

# ---------------------------------------------------------------------------
secao(5, "POLIMORFISMO E SOBRESCRITA (override)",
      "to_dict/identidade/resumo em cada entidade; RepositorioMemoria/Json; Recomendador")
empresa = Empresa("11222333000181", "Alfa Sistemas Ltda", "6204000", 3, "5208707")
prospeccao = Prospeccao(perfil_id=1, leads=[lead])
print("Mesma chamada entidade.resumo(), cada classe responde do seu jeito:")
for entidade in (perfil, empresa, lead, prospeccao):  # 'entidade' é só o nome da variável do loop
    print(f"  {type(entidade).__name__:11} resumo()    -> {entidade.resumo()}") ####
    print(f"  {'':11} identidade -> {entidade.identidade}")
print("\n(O str(entidade) usa o resumo() de cada classe: EntidadeDominio.__str__ chama self.resumo())")
print("Cada classe escreveu o seu resumo(): veja src/dominio/perfil.py, empresa.py, lead.py e prospeccao.py")
print("\nMesmo código, dois repositórios diferentes (interface Repositorio):")
pasta = tempfile.mkdtemp()
for repo in (RepositorioMemoria(), RepositorioJson(Path(pasta) / "dados.json")):
    salvo = repo.salvar_perfil(perfil_exemplo())
    print(f"  {type(repo).__name__:18} salvou o perfil com id={salvo.id}; listar_perfis -> {len(repo.listar_perfis())} perfil")
pausa()

# ---------------------------------------------------------------------------
secao(6, "MÉTODOS ESPECIAIS (__str__, __repr__, __eq__, __lt__)",
      "EntidadeDominio.__str__; dataclass (__repr__/__eq__); Lead.__lt__ em lead.py")
l1 = Lead("11222333000181", "Alfa", 100)
l2 = Lead("11222333000181", "Alfa", 100)
l3 = Lead("11444777000161", "Beta", 75)
print("str(lead)  :", str(l1))
print("repr(lead) :", repr(l3)[:90], "...")
print("l1 == l2   :", l1 == l2, "(__eq__ do dataclass compara os campos)")
print("l3 < l1    :", l3 < l1, "(__lt__ compara a pontuação)")
print("sorted(...):", [x.razao_social for x in sorted([l3, l1], reverse=True)], "(ordena sem passar chave)")
pausa()
conexao = abrir_conexao()
try:
    gravar_dados(conexao)      
except ValueError:
    print("Dado inválido")   
finally:
    conexao.close()     

# ---------------------------------------------------------------------------
secao(7, "EXCEÇÕES: hierarquia própria, try/except/else/finally, raise ... from",
      "src/excecoes.py; Perfil.__post_init__ (raise from)")
print("PerfilInvalidoError herda de:", [c.__name__ for c in PerfilInvalidoError.__mro__[1:4]])
for criar in (lambda: Perfil("X", ["6204000"], 2, "5208707"),):
    try:
        criar()
    except DadosInvalidosError as erro:  # captura o GRUPO pai
        print("except DadosInvalidosError pegou:", type(erro).__name__)
        print("  causa original (raise ... from):", repr(erro.__cause__))
print("\ntry / except / else / finally:")
for valor in (100, 150):
    try:
        resultado = Lead("11222333000181", "Teste", valor)
    except DadosInvalidosError as erro:
        print(f"  pontuação {valor}: except  -> {erro}")
    else:
        print(f"  pontuação {valor}: else    -> criado com sucesso")
    finally:
        print(f"  pontuação {valor}: finally -> sempre executa")
pausa()

# ---------------------------------------------------------------------------
secao(8, "GERENCIADOR DE CONTEXTO (with, __enter__ e __exit__)",
      "GerenciadorConexaoMySQL em src/persistencia/conexao_mysql.py")


class ConexaoFalsa:
    """Finge ser a conexão do MySQL só para mostrar o que o with faz."""
    open = True
    def commit(self): print("      [conexão] COMMIT")
    def rollback(self): print("      [conexão] ROLLBACK")
    def close(self): print("      [conexão] FECHADA (finally)")
    def cursor(self): return mock.MagicMock()


with mock.patch("src.persistencia.conexao_mysql.pymysql.connect", return_value=ConexaoFalsa()):
    print("  Caso 1: bloco termina sem erro")
    with GerenciadorConexaoMySQL("mysql://u:p@localhost:3306/radarlead") as ger:
        print("      __enter__ abriu a conexão; executando operações...")
    print("  Caso 2: acontece um erro dentro do bloco")
    try:
        with GerenciadorConexaoMySQL("mysql://u:p@localhost:3306/radarlead") as ger:
            print("      executando operações...")
            raise ValueError("falha no meio da operação")
    except ValueError as erro:
        print("      o erro NÃO foi engolido; chegou aqui:", erro)
print("\n  Resumo: __exit__ faz commit se deu certo, rollback se deu erro, e sempre fecha.")
pausa()

# ---------------------------------------------------------------------------
secao(9, "THREADS com Lock (ThreadPoolExecutor)",
      "ClienteBrasilAPI.consultar_cnpjs em src/integracoes/brasilapi.py")


class ClienteDeMentira(ClienteBrasilAPI):
    """Herda do cliente real e SOBRESCREVE consultar_cnpj, para não usar a internet."""
    def consultar_cnpj(self, cnpj):
        time.sleep(0.4 if cnpj == "11222333000181" else 0.1)  # o primeiro demora mais
        print(f"      thread {threading.current_thread().name[-1]} terminou {cnpj}")
        return {"cnpj": cnpj}


cnpjs = ["11222333000181", "11444777000161", "11111111000191"]
inicio = time.time()
saida = ClienteDeMentira().consultar_cnpjs(cnpjs, max_workers=3)
print(f"  Tempo total: {time.time() - inicio:.2f}s (em fila seriam ~0,6s)")
print("  Ordem da resposta = ordem original:", [r["cnpj"][:8] + "..." for r in saida])
print("  (o Lock protege a lista compartilhada; no fim ela é ordenada pelo índice)")
pausa()

# ---------------------------------------------------------------------------
secao(10, "COMPOSIÇÃO / ASSOCIAÇÃO", "Prospeccao compõe Lead; Perfil referencia Produto/EmpresaUsuaria")
print("Prospeccao contém objetos Lead:", [type(x).__name__ for x in prospeccao.leads], "->", prospeccao)
try:
    Prospeccao(perfil_id=1, leads=["não sou um Lead"])
except DadosInvalidosError as erro:
    print("Prospeccao recusa algo que não é Lead:", erro)

print("\nFim. Testes automatizados: python -m unittest discover -s tests -p \"test*.py\"")
