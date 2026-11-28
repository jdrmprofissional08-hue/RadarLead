import { mensagemBancoIndisponivel, solicitarCadastro } from './cadastroHttp.js'

export function adaptarVinculoPerfil(perfil) {
  if (!Number.isSafeInteger(perfil?.id) || perfil.id <= 0) return null
  const { id, produto_id } = perfil
  if (produto_id !== null && (!Number.isSafeInteger(produto_id) || produto_id <= 0)) return null
  return { id, produto_id }
}

async function consultarPerfis(signal) {
  const { status, corpo } = await solicitarCadastro('/api/perfis', { method: 'GET', signal })
  if (status === 503) throw new Error(mensagemBancoIndisponivel)
  if (status !== 200) throw new Error(`Não foi possível consultar os perfis (HTTP ${status}).`)
  if (!Array.isArray(corpo?.perfis)) throw new Error('A API retornou uma lista de perfis inválida.')

  return corpo.perfis
}

export async function listarPerfis(signal) {
  return (await consultarPerfis(signal)).map(adaptarPerfilBasico)
}

function adaptarPerfilBasico(perfil) {
  const vinculo = adaptarVinculoPerfil(perfil)
  if (!vinculo || typeof perfil.nome !== 'string' || !perfil.nome.trim()) {
    throw new Error('A API retornou dados de vínculo incompletos na lista de perfis.')
  }
  return { ...vinculo, nome: perfil.nome }
}

export function adaptarPerfilSalvo(perfil) {
  const basico = adaptarPerfilBasico(perfil)
  const { cnaes_desejados, porte_desejado, municipio_alvo_ibge, peso_porte, peso_localizacao, capital_minimo } = perfil
  const peso_cnae = perfil.peso_cnae ?? perfil.peso_segmento
  if (!Array.isArray(cnaes_desejados) || !cnaes_desejados.every((codigo) => typeof codigo === 'string' && /^[0-9]{7}$/.test(codigo)) ||
      !Number.isSafeInteger(porte_desejado) || typeof municipio_alvo_ibge !== 'string' ||
      ![peso_cnae, peso_porte, peso_localizacao].every(Number.isFinite) ||
      (capital_minimo != null && !Number.isFinite(capital_minimo))) {
    throw new Error('A API retornou critérios inválidos para o perfil salvo.')
  }
  return { ...basico, cnaes_desejados, porte_desejado, municipio_alvo_ibge,
    peso_cnae, peso_porte, peso_localizacao, capital_minimo }
}

export async function listarPerfisSalvos(signal) {
  return (await consultarPerfis(signal)).map(adaptarPerfilSalvo)
}
