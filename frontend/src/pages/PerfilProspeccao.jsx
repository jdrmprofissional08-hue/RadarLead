import { useRef, useState } from 'react'
import { Link } from 'react-router'
import useProdutoDoPerfil from '../components/useProdutoDoPerfil.js'
import FormularioPerfil from '../components/FormularioPerfil.jsx'
import ListaResultados from '../components/ListaResultados.jsx'
import { obterServicoProspeccao } from '../services/prospeccao.js'
import { ErroProspeccaoHttp } from '../services/prospeccaoHttp.js'

const formatoOrigem = new Intl.NumberFormat('pt-BR', { maximumSignificantDigits: 21 })

export default function PerfilProspeccao({ perfilInicial, produtosIniciais }) {
  const [busca, setBusca] = useState({ etapa: 'inicial' })
  const buscaAtual = useRef(null)
  const { modo, buscarEmpresas } = obterServicoProspeccao()

  const associacao = useProdutoDoPerfil(perfilInicial, produtosIniciais)

  function invalidarBusca() {
    buscaAtual.current = null
    setBusca({ etapa: 'inicial' })
  }

  async function buscar(dados) {
    if (buscaAtual.current !== null) return
    const perfil = modo === 'http' ? associacao.preparar(dados) : dados
    if (!perfil) return
    const idBusca = Symbol()
    buscaAtual.current = idBusca
    setBusca({ etapa: 'carregando' })

    try {
      const retorno = await buscarEmpresas(perfil)
      if (idBusca === buscaAtual.current) {
        if (modo === 'http') associacao.confirmar(retorno.perfil, perfil)
        setBusca({
          etapa: 'concluida',
          execucao: modo === 'http' ? retorno : { leads: retorno },
        })
      }
    } catch (erro) {
      if (idBusca === buscaAtual.current) {
        const mensagem = modo === 'simulado'
          ? 'Não foi possível concluir a busca simulada. Confira os critérios e tente novamente.'
          : erro instanceof ErroProspeccaoHttp
            ? erro.message
            : 'Não foi possível concluir a busca pela API. Tente novamente.'
        setBusca({ etapa: 'erro', mensagem })
      }
    } finally {
      if (idBusca === buscaAtual.current) buscaAtual.current = null
    }
  }

  return (
    <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-8 sm:px-6 sm:py-12">
      <h1 className="text-3xl font-bold tracking-tight text-marinho sm:text-4xl">
        Perfil de Prospecção
      </h1>
      <p className="mt-3 text-sm text-suave">
        {modo === 'simulado' && 'Dados simulados. A busca usa uma base fictícia.'}
        {modo === 'http' && 'Busca pela API do RadarLead. No modo demo do servidor, os dados são fictícios.'}
        {modo !== 'simulado' && modo !== 'http' && 'Modo de busca inválido. Verifique a configuração.'}
      </p>
      {perfilInicial && (
        <div className="mt-4">
          <Link to="/perfis" className="inline-flex min-h-11 items-center font-semibold text-acao underline">Voltar aos perfis salvos</Link>
          <p className="text-sm text-suave">Critérios carregados de {perfilInicial.nome}. Revise-os antes de buscar. A origem começa com a configuração do servidor.</p>
        </div>
      )}
      <FormularioPerfil
        perfilInicial={perfilInicial}
        onBuscar={buscar}
        modo={modo}
        associacao={modo === 'http' ? associacao : null}
        onAlterar={invalidarBusca}
        buscando={busca.etapa === 'carregando'}
      />
      <div role="status" className="text-sm text-acao">
        {busca.etapa === 'carregando' && (
          <p className="mt-4 rounded-lg border border-divisor bg-acao-suave px-4 py-3 font-medium">
            Buscando empresas…
          </p>
        )}
        {busca.etapa === 'concluida' && busca.execucao.leads.length === 0 && (
          <span className="sr-only">Nenhuma empresa encontrada</span>
        )}
        {busca.etapa === 'concluida' && busca.execucao.leads.length > 0 && (
          <span className="sr-only">Busca concluída. Resultados abaixo do formulário.</span>
        )}
      </div>
      {busca.etapa === 'erro' && (
        <p role="alert" className="mt-4 rounded-lg border border-erro/25 bg-erro-suave px-4 py-3 text-sm font-medium text-erro">
          {busca.mensagem}
        </p>
      )}
      {busca.etapa === 'concluida' && (
        <section aria-labelledby="titulo-resultados" className="mt-8 border-t border-divisor pt-6">
          <h2 id="titulo-resultados" className="text-2xl font-semibold tracking-tight text-marinho">Resultados da busca</h2>
          {busca.execucao.leads.length > 0 && (
            <p className="mt-2 max-w-prose text-sm leading-relaxed text-suave">
              A pontuação indica a compatibilidade com o perfil, sem estimar a chance de conversão.
              Uma empresa pode ser elegível para a busca mesmo sem pontuar em todos os critérios.
            </p>
          )}
          {busca.execucao.origem && (
            <section aria-labelledby="titulo-origem-utilizada" className="mt-4 rounded-xl border border-divisor bg-superficie p-4 sm:p-5">
              <h3 id="titulo-origem-utilizada" className="font-semibold text-marinho">Origem utilizada nesta prospecção</h3>
              <dl className="mt-3 grid gap-3 text-sm wrap-anywhere sm:grid-cols-3">
                <div>
                  <dt className="font-medium text-suave">Latitude</dt>
                  <dd>{formatoOrigem.format(busca.execucao.origem.latitude)}</dd>
                </div>
                <div>
                  <dt className="font-medium text-suave">Longitude</dt>
                  <dd>{formatoOrigem.format(busca.execucao.origem.longitude)}</dd>
                </div>
                <div>
                  <dt className="font-medium text-suave">Raio utilizado</dt>
                  <dd>{formatoOrigem.format(busca.execucao.origem.raio_km)} km</dd>
                </div>
              </dl>
              <p className="mt-3 text-sm text-suave">O raio geográfico é independente do município-alvo do perfil.</p>
            </section>
          )}
          <ListaResultados resultados={busca.execucao.leads} />
        </section>
      )}
    </main>
  )
}
