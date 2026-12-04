import { mensagemBancoIndisponivel, solicitarCadastro } from './cadastroHttp.js'
import { adaptarPerfilSalvo } from './perfisHttp.js'
import { adaptarLeads } from './prospeccaoHttp.js'

export function idDaRota(valor) {
  const id = Number(valor)
  return /^[1-9][0-9]*$/.test(valor ?? '') && Number.isSafeInteger(id) ? id : null
}

const idValido = (valor) => Number.isSafeInteger(valor) && valor > 0
const contadorValido = (valor) => Number.isSafeInteger(valor) && valor >= 0
const dadosInvalidos = 'A API retornou dados inesperados para o histórico.'

async function consultar(caminho, signal) {
  const { status, corpo } = await solicitarCadastro(caminho, { method: 'GET', signal })
  if (status === 503) throw new Error(mensagemBancoIndisponivel)
  if (status === 404 && corpo?.erro?.codigo === 'nao_encontrado') {
    throw new Error('Prospecção não encontrada ou indisponível para esta empresa.')
  }
  if (status !== 200) throw new Error(`Não foi possível consultar o histórico (HTTP ${status}).`)
  return corpo
}

function adaptarResumo(execucao) {
  if (!idValido(execucao?.id) || !idValido(execucao.perfil_id) ||
      !contadorValido(execucao.total_empresas_avaliadas) || !contadorValido(execucao.total_leads) ||
      typeof execucao.status !== 'string' || !execucao.status ||
      typeof execucao.criada_em !== 'string' || !Number.isFinite(Date.parse(execucao.criada_em))) {
    throw new Error(dadosInvalidos)
  }
  const { id, perfil_id, total_empresas_avaliadas, total_leads, status, criada_em } = execucao
  return { id, perfil_id, total_empresas_avaliadas, total_leads, status, criada_em }
}

export async function listarExecucoes(signal, perfilId) {
  const filtro = perfilId ? `?perfil_id=${perfilId}` : ''
  const corpo = await consultar(`/api/prospeccoes${filtro}`, signal)
  if (!Array.isArray(corpo?.prospeccoes)) throw new Error(dadosInvalidos)
  return corpo.prospeccoes.map(adaptarResumo).sort((a, b) => b.id - a.id)
}

export async function consultarExecucao(signal, id) {
  const corpo = await consultar(`/api/prospeccoes/${id}`, signal)
  const resumo = adaptarResumo(corpo)
  const perfil = adaptarPerfilSalvo(corpo.perfil)
  if (resumo.id !== id || resumo.perfil_id !== perfil.id ||
      !Array.isArray(corpo.leads) || corpo.leads.length !== resumo.total_leads) {
    throw new Error(dadosInvalidos)
  }
  return { ...resumo, perfil, leads: adaptarLeads(corpo.leads) }
}
