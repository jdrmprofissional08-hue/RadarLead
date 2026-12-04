import { Link, useParams } from 'react-router'
import CriteriosSalvos from '../components/CriteriosSalvos.jsx'
import EstadoConsulta from '../components/EstadoConsulta.jsx'
import useConsultaApi from '../components/useConsultaApi.js'
import { listarPerfisSalvos } from '../services/perfisHttp.js'
import { listarProdutos } from '../services/produtosHttp.js'
import { idDaRota } from '../services/historicoHttp.js'
import { obterServicoProspeccao } from '../services/prospeccao.js'
import PerfilProspeccao from './PerfilProspeccao.jsx'

const link = 'inline-flex min-h-11 items-center font-semibold text-acao underline underline-offset-4'

function ListaPerfis() {
  const perfis = useConsultaApi(listarPerfisSalvos)
  const produtos = useConsultaApi(listarProdutos)
  return (
    <>
      <EstadoConsulta consulta={perfis} carregando="Carregando perfis salvos…" />
      {perfis.dados?.length === 0 && <p className="mt-4 text-suave">Nenhum perfil salvo.</p>}
      {!!perfis.dados?.length && (
        <>
          <EstadoConsulta consulta={produtos} carregando="Consultando nomes de produtos…" rotulo="Recarregar produtos" />
          <ul className="mt-5 grid gap-4 lg:grid-cols-2">
            {perfis.dados.map((perfil) => (
              <li key={perfil.id} className="min-w-0 rounded-xl border border-divisor bg-superficie p-4 sm:p-5">
                <h2 className="break-words text-lg font-semibold text-marinho">{perfil.nome}</h2>
                <CriteriosSalvos perfil={perfil} produtos={produtos.dados} />
                <div className="mt-3 flex flex-wrap gap-x-5">
                  <Link className={link} to={`/perfis/${perfil.id}/usar`} aria-label={`Usar perfil ${perfil.nome}`}>Usar perfil</Link>
                  <Link className={link} to={`/historico?perfil_id=${perfil.id}`} aria-label={`Ver histórico de ${perfil.nome}`}>Ver histórico</Link>
                </div>
              </li>
            ))}
          </ul>
        </>
      )}
    </>
  )
}

export default function PerfisSalvos() {
  const { modo } = obterServicoProspeccao()
  return (
    <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-8 sm:px-6">
      <h1 className="text-3xl font-bold text-marinho">Perfis salvos</h1>
      {modo === 'http' ? <ListaPerfis /> : <p className="mt-4 text-suave">A consulta de perfis persistidos depende da API do RadarLead.</p>}
    </main>
  )
}

async function carregarPerfil(signal, id) {
  const perfis = await listarPerfisSalvos(signal)
  const perfil = perfis.find((item) => item.id === id)
  if (!perfil) throw new Error('Perfil não encontrado ou indisponível para esta empresa.')
  return { perfil, produtos: await listarProdutos(signal) }
}

function CarregarPerfil({ id }) {
  const consulta = useConsultaApi(carregarPerfil, id)
  if (consulta.dados) {
    return <PerfilProspeccao perfilInicial={consulta.dados.perfil} produtosIniciais={consulta.dados.produtos} />
  }
  return (
    <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-8 sm:px-6">
      <Link className={link} to="/perfis">Voltar aos perfis salvos</Link>
      <h1 className="text-3xl font-bold text-marinho">Usar perfil salvo</h1>
      <EstadoConsulta consulta={consulta} carregando="Carregando critérios do perfil…" />
    </main>
  )
}

export function UsarPerfilSalvo() {
  const { perfilId } = useParams()
  const id = idDaRota(perfilId)
  const { modo } = obterServicoProspeccao()
  if (modo !== 'http') return <PerfisSalvos />
  if (id) return <CarregarPerfil key={id} id={id} />
  return (
    <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-8 sm:px-6">
      <h1 className="text-3xl font-bold text-marinho">Perfil não encontrado</h1>
      <Link className={link} to="/perfis">Voltar aos perfis salvos</Link>
    </main>
  )
}
