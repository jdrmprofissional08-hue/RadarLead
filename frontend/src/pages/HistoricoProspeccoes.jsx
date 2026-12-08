import { Link, useParams, useSearchParams } from 'react-router'
import CriteriosSalvos from '../components/CriteriosSalvos.jsx'
import EstadoConsulta from '../components/EstadoConsulta.jsx'
import ListaResultados from '../components/ListaResultados.jsx'
import useConsultaApi from '../components/useConsultaApi.js'
import { consultarExecucao, idDaRota, listarExecucoes } from '../services/historicoHttp.js'
import { listarPerfis } from '../services/perfisHttp.js'
import { obterServicoProspeccao } from '../services/prospeccao.js'

const link = 'inline-flex min-h-11 items-center font-semibold text-acao underline underline-offset-4'
const data = new Intl.DateTimeFormat('pt-BR', { dateStyle: 'short', timeStyle: 'short' })
const rotulos = { concluida: 'Concluída', em_andamento: 'Em andamento', erro: 'Erro' }

function IdentificacaoDemo({ id }) {
  let empresa = null
  try {
    empresa = JSON.parse(
      localStorage.getItem(`radarlead:demo:${id}`) || 'null'
    )
  } catch {
    return null
  }

  if (!empresa || (!empresa.nome && !empresa.cnpj)) return null

  return (
    <p className="mt-2 text-sm text-suave">
      Empresa fict?cia: {empresa.nome || 'Sem nome'}
      {empresa.cnpj ? ` ? ${empresa.cnpj}` : ''}
    </p>
  )
}

function DadosExecucao({ execucao }) {
  return (
    <dl className="mt-3 flex flex-wrap gap-x-6 gap-y-2 text-sm">
      <div><dt className="font-semibold">Data e hora</dt><dd><time dateTime={execucao.criada_em}>{data.format(new Date(execucao.criada_em))}</time></dd></div>
      <div><dt className="font-semibold">Situação</dt><dd>{rotulos[execucao.status] ?? execucao.status}</dd></div>
      <div><dt className="font-semibold">Empresas avaliadas</dt><dd>{execucao.total_empresas_avaliadas}</dd></div>
      <div><dt className="font-semibold">Leads</dt><dd>{execucao.total_leads}</dd></div>
    </dl>
  )
}

function ResultadosHistorico({ perfilId, perfis }) {
  const consulta = useConsultaApi(listarExecucoes, perfilId)
  return (
    <>
      <EstadoConsulta consulta={consulta} carregando="Carregando prospecções…" />
      {consulta.dados?.length === 0 && <p className="mt-4 text-suave">Nenhuma prospecção encontrada.</p>}
      {!!consulta.dados?.length && (
        <ol className="mt-4 grid gap-3 sm:grid-cols-2">
          {consulta.dados.map((execucao) => (
            <li key={execucao.id} className="min-w-0 rounded-xl border border-divisor bg-superficie p-4">
              <h2 className="text-lg font-semibold text-marinho">
                <Link className={link} to={`/historico/${execucao.id}${perfilId ? `?perfil_id=${perfilId}` : ''}`}>Prospecção #{execucao.id}</Link>
              </h2>
              <p className="break-words text-suave">{perfis.find(({ id }) => id === execucao.perfil_id)?.nome ?? `Perfil #${execucao.perfil_id}`}</p>
              <DadosExecucao execucao={execucao} />
              <IdentificacaoDemo id={execucao.id} />
            </li>
          ))}
        </ol>
      )}
    </>
  )
}

function Historico() {
  const [params, setParams] = useSearchParams()
  const perfilId = idDaRota(params.get('perfil_id'))
  const filtroInvalido = params.has('perfil_id') && !perfilId
  const consultaPerfis = useConsultaApi(listarPerfis)
  const perfis = consultaPerfis.dados ?? []
  return (
    <>
      <div className="mt-4 space-y-2">
        <label htmlFor="filtro-perfil" className="block font-semibold text-marinho">Filtrar por perfil</label>
        <select id="filtro-perfil" value={perfilId ?? ''}
          onChange={(evento) => setParams(evento.target.value ? { perfil_id: evento.target.value } : {})}
          className="min-h-11 w-full rounded-lg border border-controle bg-superficie px-3 sm:max-w-md">
          <option value="">Todos os perfis</option>
          {perfilId && !perfis.some(({ id }) => id === perfilId) && <option value={perfilId}>Perfil #{perfilId}</option>}
          {perfis.map((perfil) => <option key={perfil.id} value={perfil.id}>{perfil.nome}</option>)}
        </select>
        <EstadoConsulta consulta={consultaPerfis} carregando="Carregando opções de perfil…" rotulo="Recarregar perfis" />
      </div>
      {filtroInvalido ? (
        <div className="mt-4">
          <p role="alert" className="text-erro">O filtro de perfil é inválido.</p>
          <button type="button" onClick={() => setParams({})} className={link}>Limpar filtro</button>
        </div>
      ) : <ResultadosHistorico key={perfilId ?? 'todos'} perfilId={perfilId} perfis={perfis} />}
    </>
  )
}

function AvisoApi() {
  return <p className="mt-4 text-suave">A consulta do histórico depende da API do RadarLead.</p>
}

export default function HistoricoProspeccoes() {
  const { modo } = obterServicoProspeccao()
  return (
    <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-8 sm:px-6">
      <h1 className="text-3xl font-bold text-marinho">Histórico de prospecções</h1>
      {modo === 'http' ? <Historico /> : <AvisoApi />}
    </main>
  )
}

function Detalhe({ id }) {
  const consulta = useConsultaApi(consultarExecucao, id)
  const execucao = consulta.dados
  return (
    <>
      <EstadoConsulta consulta={consulta} carregando="Carregando detalhes da prospecção…" />
      {execucao && (
        <>
          <DadosExecucao execucao={execucao} />
          <IdentificacaoDemo id={execucao.id} />
          <section aria-labelledby="perfil-atual" className="mt-5 rounded-xl border border-divisor bg-superficie p-4">
            <h2 id="perfil-atual" className="break-words text-xl font-semibold text-marinho">Perfil atual: {execucao.perfil.nome}</h2>
            <p className="mt-2 text-sm text-suave">Estes são os critérios atuais do perfil. A API preserva os resultados da execução e pode retornar critérios alterados depois da busca.</p>
            <CriteriosSalvos perfil={execucao.perfil} />
            <Link className={link} to={`/perfis/${execucao.perfil_id}/usar`}>Usar perfil atual</Link>
          </section>
          <section aria-labelledby="resultados-persistidos" className="mt-6">
            <h2 id="resultados-persistidos" className="text-xl font-semibold text-marinho">Resultados registrados</h2>
            <ListaResultados resultados={execucao.leads} />
          </section>
        </>
      )}
    </>
  )
}

export function DetalheProspeccao() {
  const { execucaoId } = useParams()
  const id = idDaRota(execucaoId)
  const [params] = useSearchParams()
  const filtro = idDaRota(params.get('perfil_id'))
  const { modo } = obterServicoProspeccao()
  return (
    <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-8 sm:px-6">
      <Link className={link} to={filtro ? `/historico?perfil_id=${filtro}` : '/historico'}>Voltar ao histórico</Link>
      <h1 className="text-3xl font-bold text-marinho">{id ? `Prospecção #${id}` : 'Prospecção não encontrada'}</h1>
      {modo !== 'http' ? <AvisoApi /> : id && <Detalhe key={id} id={id} />}
    </main>
  )
}
