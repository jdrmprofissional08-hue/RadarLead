// @vitest-environment jsdom
import { act, fireEvent, render, screen, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import PerfilProspeccao from '../src/pages/PerfilProspeccao.jsx'

const empresa = { id: 3, nome: 'Empresa', cnpj: '12345678000195', email: 'teste@example.org' }
const produtos = [
  { id: 12, empresa_usuaria_id: 3, nome: 'Consultoria', descricao: null },
  { id: 13, empresa_usuaria_id: 3, nome: 'Treinamento', descricao: null },
]
const perfil = { id: 8, nome: 'Comércio', produto_id: 12 }
const lead = { cnpj: '12345678000195', razao_social: 'Lead retornado', pontuacao: 42, justificativas: [] }
let dadosApi
let enviar

function resposta(status, dados) {
  return new Response(JSON.stringify(dados), { status })
}

beforeEach(() => {
  vi.stubEnv('VITE_RADARLEAD_MODO', 'http')
  vi.stubEnv('VITE_RADARLEAD_API_URL', 'http://localhost:8001')
  dadosApi = {
    '/api/empresa-usuaria': () => resposta(200, empresa),
    '/api/produtos': () => resposta(200, { produtos }),
    '/api/perfis': () => resposta(200, { perfis: [perfil] }),
  }
  enviar = vi.fn(() => resposta(201, { perfil, leads: [lead] }))
  vi.stubGlobal('fetch', vi.fn(async (url, opcoes) => {
    if (url === '/dados-locais/coordenadas-municipios.json') {
      return resposta(200, { '5205109': [-12.345, -45.678], '3170206': [-11, -46] })
    }
    const caminho = new URL(url).pathname
    if (caminho === '/api/prospeccoes') return enviar(JSON.parse(opcoes.body))
    return dadosApi[caminho]()
  }))
})

afterEach(() => {
  vi.unstubAllGlobals()
  vi.unstubAllEnvs()
})

function preencher(rotulo, value) {
  fireEvent.change(screen.getByLabelText(rotulo), { target: { value } })
}
function abrir(nome = ' comercio ') {
  render(<MemoryRouter><PerfilProspeccao /></MemoryRouter>)
  preencher('Nome do perfil', nome)
  preencher('Pesquisar por atividade ou código CNAE', '6204000')
  fireEvent.click(screen.getByRole('option', { name: /6204-0/ }))
  preencher('Porte empresarial', '3')
  preencher('Município-alvo', '5208707')
  fireEvent.click(screen.getByRole('option', { name: /Goiânia/ }))
}
function consultar() {
  fireEvent.blur(screen.getByLabelText('Nome do perfil'))
}
function buscar() {
  fireEvent.click(screen.getByRole('button', { name: 'Buscar empresas' }))
}
function escolher(id) {
  preencher('Escolher produto ou serviço', String(id))
}
function campoProduto() {
  return screen.queryByLabelText('Escolher produto ou serviço')
}
async function consultarVinculado() {
  consultar()
  await screen.findByText('Vínculo atual: Consultoria')
}
const confirmarAlteracao = /Alteração de vínculo confirmada/
const ultimaBusca = () => enviar.mock.lastCall[0]

it('sugere perfil pelo nome sem caixa, espaços ou acento e mantém o vínculo por padrão', async () => {
  abrir('  COMERCIO  ')
  expect(fetch).not.toHaveBeenCalled()
  await consultarVinculado()
  expect(campoProduto()).toHaveValue('')
  buscar()
  await screen.findByText(lead.razao_social)
  expect(Object.hasOwn(ultimaBusca(), 'produto_id')).toBe(false)
  expect(ultimaBusca()).toStrictEqual({
    nome: 'COMERCIO', cnaes_desejados: ['6204000'], porte_desejado: 3,
    municipio_alvo_ibge: '5208707', peso_cnae: 50, peso_porte: 25, peso_localizacao: 25,
  })
})

it('habilita associação explícita sem afirmar que o perfil sem correspondência é novo', async () => {
  abrir('Nome sem correspondência')
  consultar()
  await screen.findByText('Nenhum perfil correspondente foi encontrado na consulta.')
  expect(screen.queryByRole('button', { name: 'Remover associação' })).not.toBeInTheDocument()
  escolher(13)
  const pendente = Promise.withResolvers()
  enviar.mockReturnValueOnce(pendente.promise)
  buscar()
  expect(Object.hasOwn(ultimaBusca(), 'produto_id')).toBe(true)
  expect(ultimaBusca().produto_id).toBe(13)
  expect(screen.queryByText(confirmarAlteracao)).not.toBeInTheDocument()
  await act(async () => pendente.resolve(resposta(201, { perfil: { id: 14, produto_id: 13 }, leads: [lead] })))
  expect(screen.getByText('Vínculo atual: Treinamento')).toBeInTheDocument()
  expect(screen.getByText(confirmarAlteracao)).toBeInTheDocument()
  expect(campoProduto()).toHaveValue('')
})

it.each([13, null])('confirma troca ou remoção explícita com valor %j', async (valor) => {
  abrir()
  await consultarVinculado()
  if (valor === null) fireEvent.click(screen.getByRole('button', { name: 'Remover associação' }))
  else escolher(valor)
  enviar.mockReturnValueOnce(resposta(201, { perfil: { id: 8, produto_id: valor }, leads: [] }))
  buscar()
  expect(Object.hasOwn(ultimaBusca(), 'produto_id')).toBe(true)
  expect(ultimaBusca().produto_id).toBe(valor)
  await screen.findByText(confirmarAlteracao)
  expect(screen.getByText(valor === null ? 'Perfil geral, sem produto associado.' : 'Vínculo atual: Treinamento')).toBeInTheDocument()
  expect(screen.queryByRole('button', { name: 'Cancelar alteração' })).not.toBeInTheDocument()
})

it('preserva perfil geral sem enviar null automaticamente', async () => {
  dadosApi['/api/perfis'] = () => resposta(200, { perfis: [{ ...perfil, produto_id: null }] })
  abrir()
  consultar()
  await screen.findByText('Perfil geral, sem produto associado.')
  buscar()
  expect(Object.hasOwn(ultimaBusca(), 'produto_id')).toBe(false)
  await screen.findByText(lead.razao_social)
})

it('cancela a alteração pendente e omite a propriedade', async () => {
  abrir()
  await consultarVinculado()
  escolher(13)
  fireEvent.click(screen.getByRole('button', { name: 'Cancelar alteração' }))
  buscar()
  expect(Object.hasOwn(ultimaBusca(), 'produto_id')).toBe(false)
  await screen.findByText(lead.razao_social)
})

it.each(['associar', 'remover'])('descarta intenção de %s ao alterar o nome', async (intencao) => {
  abrir()
  await consultarVinculado()
  if (intencao === 'associar') escolher(13)
  else fireEvent.click(screen.getByRole('button', { name: 'Remover associação' }))
  preencher('Nome do perfil', 'Outro')
  expect(campoProduto()).not.toBeInTheDocument()
  buscar()
  expect(Object.hasOwn(ultimaBusca(), 'produto_id')).toBe(false)
  await screen.findByText(lead.razao_social)
})

it('bloqueia alterações quando a correspondência local é ambígua', async () => {
  dadosApi['/api/perfis'] = () => resposta(200, { perfis: [perfil, { ...perfil, id: 9, nome: 'COMERCIO' }] })
  abrir()
  consultar()
  await screen.findByText(/Há mais de um perfil/)
  expect(campoProduto()).not.toBeInTheDocument()
  expect(screen.queryByRole('button', { name: 'Remover associação' })).not.toBeInTheDocument()
  buscar()
  expect(Object.hasOwn(ultimaBusca(), 'produto_id')).toBe(false)
  await screen.findByText(lead.razao_social)
})

it('ignora consulta antiga que termina após a troca de nome', async () => {
  const antiga = Promise.withResolvers()
  dadosApi['/api/perfis'] = vi.fn().mockReturnValueOnce(antiga.promise)
    .mockImplementation(() => resposta(200, { perfis: [{ ...perfil, nome: 'Outro', produto_id: 13 }] }))
  abrir()
  consultar()
  await vi.waitFor(() => expect(dadosApi['/api/perfis']).toHaveBeenCalledTimes(1))
  preencher('Nome do perfil', 'Outro')
  consultar()
  await screen.findByText('Vínculo atual: Treinamento')
  await act(async () => antiga.resolve(resposta(200, { perfis: [perfil] })))
  expect(screen.getByText('Vínculo atual: Treinamento')).toBeInTheDocument()
  expect(screen.queryByText('Vínculo atual: Consultoria')).not.toBeInTheDocument()
})

it('orienta cadastro da empresa e permite a busca convencional', async () => {
  dadosApi['/api/empresa-usuaria'] = () => resposta(404, { erro: { codigo: 'nao_encontrado' } })
  abrir()
  consultar()
  expect(await screen.findByRole('link', { name: 'Minha empresa' })).toHaveAttribute('href', '/minha-empresa')
  expect(fetch).toHaveBeenCalledTimes(1)
  buscar()
  expect(Object.hasOwn(ultimaBusca(), 'produto_id')).toBe(false)
  await screen.findByText(lead.razao_social)
})

it('lista vazia preserva o vínculo cujo produto não está disponível', async () => {
  dadosApi['/api/produtos'] = () => resposta(200, { produtos: [] })
  abrir()
  consultar()
  await screen.findByText('Os dados do produto associado estão indisponíveis.')
  expect(screen.getByRole('link', { name: 'Minha empresa' })).toBeInTheDocument()
  buscar()
  expect(Object.hasOwn(ultimaBusca(), 'produto_id')).toBe(false)
  await screen.findByText(lead.razao_social)
})

it.each([
  ['/api/perfis', () => resposta(503, {}), /banco de dados está indisponível/],
  ['/api/produtos', () => { throw new TypeError('offline') }, /conectar à API/],
])('trata falha de consulta %s sem impedir busca convencional', async (caminho, falha, mensagem) => {
  dadosApi[caminho] = falha
  abrir()
  consultar()
  expect(await screen.findByRole('alert')).toHaveTextContent(mensagem)
  expect(screen.getByRole('button', { name: 'Tentar consultar vínculo novamente' })).toBeInTheDocument()
  expect(campoProduto()).not.toBeInTheDocument()
  buscar()
  expect(Object.hasOwn(ultimaBusca(), 'produto_id')).toBe(false)
  await screen.findByText(lead.razao_social)
})

it('explica uma intenção que ficou inválida após atualizar produtos', async () => {
  abrir()
  await consultarVinculado()
  escolher(13)
  dadosApi['/api/produtos'] = () => resposta(200, { produtos: [produtos[0]] })
  fireEvent.click(screen.getByRole('button', { name: 'Atualizar consulta do vínculo' }))
  await screen.findByRole('option', { name: 'Consultoria' })
  buscar()
  expect(screen.getByRole('alert')).toHaveTextContent(/alteração pendente não pode ser aplicada/)
  expect(enviar).not.toHaveBeenCalled()
  fireEvent.click(screen.getByRole('button', { name: 'Cancelar alteração' }))
  buscar()
  expect(Object.hasOwn(ultimaBusca(), 'produto_id')).toBe(false)
  await screen.findByText(lead.razao_social)
})

it.each([400, 503, 'rede'])('preserva a escolha após falha no POST %s', async (status) => {
  abrir()
  await consultarVinculado()
  escolher(13)
  if (status === 'rede') enviar.mockRejectedValueOnce(new TypeError('offline'))
  else enviar.mockReturnValueOnce(resposta(status, { erro: { codigo: status === 400 ? 'dados_invalidos' : 'banco_indisponivel', mensagem: 'Falha de associação' } }))
  buscar()
  expect(await screen.findByRole('alert')).toHaveTextContent(status === 'rede' ? /conectar à API/ : 'Falha de associação')
  expect(campoProduto()).toHaveValue('13')
  expect(screen.queryByText(confirmarAlteracao)).not.toBeInTheDocument()
})

it.each([{ id: 8 }, { id: 8, produto_id: 12 }, { id: 90, produto_id: 13 }])(
  'preserva leads sem confirmar vínculo ausente ou divergente %j', async (retornado) => {
    abrir()
    await consultarVinculado()
    escolher(13)
    enviar.mockReturnValueOnce(resposta(201, { perfil: retornado, leads: [lead] }))
    buscar()
    expect(await screen.findByText(lead.razao_social)).toBeInTheDocument()
    expect(screen.getByRole('alert')).toHaveTextContent(/não confirmou o vínculo|difere da alteração solicitada/)
    expect(screen.queryByText(confirmarAlteracao)).not.toBeInTheDocument()
  },
)

it('ignora confirmação antiga depois de alterar o nome', async () => {
  abrir()
  await consultarVinculado()
  escolher(13)
  const antiga = Promise.withResolvers()
  enviar.mockReturnValueOnce(antiga.promise)
  buscar()
  preencher('Nome do perfil', 'Outro')
  await act(async () => antiga.resolve(resposta(201, { perfil: { id: 8, produto_id: 13 }, leads: [lead] })))
  expect(screen.queryByText(confirmarAlteracao)).not.toBeInTheDocument()
  expect(screen.queryByText(lead.razao_social)).not.toBeInTheDocument()
})

it('não consulta cadastros nem mostra associação no modo simulado', async () => {
  vi.stubEnv('VITE_RADARLEAD_MODO', 'simulado')
  abrir()
  consultar()
  expect(screen.queryByRole('group', { name: 'Produto ou serviço associado' })).not.toBeInTheDocument()
  buscar()
  expect(await screen.findByText(/Empresa Exemplo Gama/)).toBeInTheDocument()
  expect(fetch).not.toHaveBeenCalled()
})

function configurarOrigem() {
  fireEvent.click(screen.getByRole('radio', { name: 'Informar coordenadas manualmente' }))
  preencher('Latitude', '-18,1656')
  preencher('Longitude', '-47.944')
}

it('omite origem e produto_id no payload convencional e envia coordenadas numéricas sem raio padrão', async () => {
  abrir()
  buscar()
  expect(Object.hasOwn(ultimaBusca(), 'origem')).toBe(false)
  expect(Object.hasOwn(ultimaBusca(), 'produto_id')).toBe(false)
  const anterior = ultimaBusca()
  await screen.findByText(lead.razao_social)
  fireEvent.click(screen.getByRole('radio', { name: 'Informar coordenadas manualmente' }))
  expect(screen.getByLabelText('Latitude')).toHaveValue('')
  expect(screen.getByLabelText('Longitude')).toHaveValue('')
  expect(screen.getByRole('checkbox', { name: 'Usar raio padrão do servidor' })).toBeChecked()
  preencher('Latitude', '0')
  preencher('Longitude', '-47,944')
  buscar()
  expect(ultimaBusca()).toStrictEqual({ ...anterior, origem: { latitude: 0, longitude: -47.944 } })
  expect(Object.hasOwn(ultimaBusca().origem, 'raio_km')).toBe(false)
  await screen.findByText(lead.razao_social)
  expect(screen.queryByText(/origem (aplicada|confirmada)/i)).not.toBeInTheDocument()
})

it.each([13, null])('envia origem e mantém a intenção de vínculo %j após erro de origem', async (produtoId) => {
  abrir()
  await consultarVinculado()
  if (produtoId === null) fireEvent.click(screen.getByRole('button', { name: 'Remover associação' }))
  else escolher(produtoId)
  configurarOrigem()
  preencher('Latitude', ' ')
  buscar()
  expect(screen.getByLabelText('Latitude')).toHaveFocus()
  expect(screen.getByLabelText('Latitude')).toHaveAccessibleDescription(/latitude decimal/)
  expect(enviar).not.toHaveBeenCalled()
  expect(screen.getByText('Vínculo atual: Consultoria')).toBeInTheDocument()
  preencher('Latitude', '-18,1656')
  fireEvent.click(screen.getByRole('checkbox', { name: 'Usar raio padrão do servidor' }))
  preencher('Raio (km)', '150,5')
  enviar.mockReturnValueOnce(resposta(201, { perfil: { id: 8, produto_id: produtoId }, leads: [] }))
  buscar()
  expect(Object.hasOwn(ultimaBusca(), 'produto_id')).toBe(true)
  expect(ultimaBusca().produto_id).toBe(produtoId)
  expect(ultimaBusca().municipio_alvo_ibge).toBe('5208707')
  expect(ultimaBusca().origem).toStrictEqual({ latitude: -18.1656, longitude: -47.944, raio_km: 150.5 })
  await screen.findByText(confirmarAlteracao)
})

it('ignora raio oculto e omite a origem ao voltar para o padrão do servidor', async () => {
  abrir()
  configurarOrigem()
  const padrao = screen.getByRole('checkbox', { name: 'Usar raio padrão do servidor' })
  fireEvent.click(padrao)
  preencher('Raio (km)', '999')
  buscar()
  expect(screen.getByLabelText('Raio (km)')).toHaveFocus()
  expect(enviar).not.toHaveBeenCalled()
  fireEvent.click(padrao)
  expect(screen.queryByLabelText('Raio (km)')).not.toBeInTheDocument()
  buscar()
  expect(Object.hasOwn(ultimaBusca().origem, 'raio_km')).toBe(false)
  await screen.findByText(lead.razao_social)
  fireEvent.click(screen.getByRole('radio', { name: 'Usar configuração do servidor' }))
  buscar()
  expect(Object.hasOwn(ultimaBusca(), 'origem')).toBe(false)
  await screen.findByText(lead.razao_social)
})

it('ignora resposta antiga após alterar origem durante a busca', async () => {
  abrir()
  await consultarVinculado()
  configurarOrigem()
  const antiga = Promise.withResolvers()
  enviar.mockReturnValueOnce(antiga.promise)
  buscar()
  preencher('Latitude', '10')
  expect(screen.getByText('Vínculo atual: Consultoria')).toBeInTheDocument()
  enviar.mockReturnValueOnce(resposta(201, {
    perfil, leads: [{ ...lead, razao_social: 'Lead da origem nova', distancia_km: 7.25 }], origem: origemB,
  }))
  buscar()
  expect(ultimaBusca().origem.latitude).toBe(10)
  await screen.findByText('Lead da origem nova')
  await act(async () => antiga.resolve(resposta(201, { perfil, leads: [{ ...lead, distancia_km: 19.87 }], origem: origemA })))
  expect(screen.queryByText(lead.razao_social)).not.toBeInTheDocument()
  expect(screen.getByText('Lead da origem nova')).toBeInTheDocument()
  expect(screen.getByText('7,25 km')).toBeInTheDocument()
  expect(screen.queryByText('19,87 km')).not.toBeInTheDocument()
  expect(blocoOrigem()).toHaveTextContent('33 km')
  expect(blocoOrigem()).not.toHaveTextContent('130 km')
})

it.each([400, 503, 'rede'])('preserva as coordenadas e o raio após falha HTTP %s', async (status) => {
  abrir()
  configurarOrigem()
  fireEvent.click(screen.getByRole('checkbox', { name: 'Usar raio padrão do servidor' }))
  preencher('Raio (km)', '150,5')
  if (status === 'rede') enviar.mockRejectedValueOnce(new TypeError('offline'))
  else enviar.mockReturnValueOnce(resposta(status, { erro: { codigo: status === 400 ? 'dados_invalidos' : 'banco_indisponivel', mensagem: 'Erro de origem' } }))
  buscar()
  expect(await screen.findByRole('alert')).toHaveTextContent(status === 'rede' ? /conectar à API/ : 'Erro de origem')
  expect(screen.getByLabelText('Latitude')).toHaveValue('-18,1656')
  expect(screen.getByLabelText('Longitude')).toHaveValue('-47.944')
  expect(screen.getByLabelText('Raio (km)')).toHaveValue('150,5')
})

it('informa a limitação do modo simulado sem consultar localização nem exibir distâncias', async () => {
  vi.stubEnv('VITE_RADARLEAD_MODO', 'simulado')
  abrir()
  expect(screen.getByText(/origem e raio personalizados depende da API real/)).toBeInTheDocument()
  expect(screen.queryByRole('radio', { name: 'Informar coordenadas manualmente' })).not.toBeInTheDocument()
  buscar()
  await screen.findByText(/Empresa Exemplo Gama/)
  expect(screen.queryByText(/distância/i)).not.toBeInTheDocument()
  expect(fetch).not.toHaveBeenCalled()
  expect(blocoOrigem()).not.toBeInTheDocument()
})

it.each([
  ['manter', undefined],
  ['associar', 13],
  ['remover', null],
])('envia origem municipal e preserva a intenção de %s produto no JSON', async (intencao, produto) => {
  abrir()
  await consultarVinculado()
  if (intencao === 'associar') escolher(produto)
  if (intencao === 'remover') fireEvent.click(screen.getByRole('button', { name: 'Remover associação' }))

  fireEvent.click(screen.getByRole('radio', { name: 'Selecionar município de origem' }))
  await screen.findByLabelText('Município de origem')
  preencher('Município de origem', '5205109')
  fireEvent.click(screen.getByRole('option', { name: /Catalão/ }))
  buscar()
  await screen.findByText(lead.razao_social)
  expect(ultimaBusca().origem).toStrictEqual({ latitude: -12.345, longitude: -45.678 })
  expect(ultimaBusca().municipio_alvo_ibge).toBe('5208707')
  expect(Object.hasOwn(ultimaBusca(), 'produto_id')).toBe(intencao !== 'manter')
  if (intencao !== 'manter') expect(ultimaBusca().produto_id).toBe(produto)

  preencher('Município de origem', '3170206')
  fireEvent.click(screen.getByRole('option', { name: /Uberlândia/ }))
  expect(screen.queryByText(lead.razao_social)).not.toBeInTheDocument()
})

it('descarta leads de uma requisição pendente após trocar o município de origem', async () => {
  abrir()
  const pendente = Promise.withResolvers()
  enviar.mockReturnValueOnce(pendente.promise)
  fireEvent.click(screen.getByRole('radio', { name: 'Selecionar município de origem' }))
  await screen.findByLabelText('Município de origem')
  preencher('Município de origem', '5205109')
  fireEvent.click(screen.getByRole('option', { name: /Catalão/ }))
  buscar()
  expect(enviar).toHaveBeenCalledOnce()
  preencher('Município de origem', '3170206')
  fireEvent.click(screen.getByRole('option', { name: /Uberlândia/ }))
  await act(async () => pendente.resolve(resposta(201, { perfil, leads: [lead] })))
  expect(screen.queryByText(lead.razao_social)).not.toBeInTheDocument()
  buscar()
  await screen.findByText(lead.razao_social)
  expect(ultimaBusca().origem).toEqual({ latitude: -11, longitude: -46 })
})

it.each([
  ['Padrão', [50, 25, 25], undefined],
  ['Priorizar porte', [25, 50, 25], 13],
  ['Priorizar município-alvo', [25, 25, 50], null],
  ['Personalizada', [40, 35, 25], 13],
])('envia pesos da configuração %s sem metadados e preserva origem e vínculo', async (configuracao, pesos, produto) => {
  abrir()
  await consultarVinculado()
  if (produto === null) fireEvent.click(screen.getByRole('button', { name: 'Remover associação' }))
  else if (produto !== undefined) escolher(produto)
  fireEvent.click(screen.getByRole('radio', { name: 'Informar coordenadas manualmente' }))
  preencher('Latitude', '0')
  preencher('Longitude', '-12,5')

  if (configuracao === 'Personalizada') {
    fireEvent.click(screen.getByRole('button', { name: 'Modo avançado' }))
    preencher('CNAE', '40')
    preencher('Porte', '35')
    fireEvent.click(screen.getByRole('button', { name: 'Voltar ao modo simples' }))
    expect(screen.getByText('Configuração personalizada')).toBeInTheDocument()
  } else {
    fireEvent.click(screen.getByRole('radio', { name: configuracao }))
  }
  expect(screen.getByText('Vínculo atual: Consultoria')).toBeInTheDocument()
  buscar()
  await screen.findByText(lead.razao_social)
  const resultados = screen.getByRole('region', { name: 'Resultados da busca' })
  expect(within(resultados).getByText(/A pontuação indica a compatibilidade com o perfil/)).toHaveTextContent(/elegível/)
  expect(within(resultados).getByText('Pontuação de compatibilidade: 42 de 100 pontos')).toBeInTheDocument()
  expect(within(resultados).queryByText(/lead (ruim|regular|excelente|quente|frio)/i)).not.toBeInTheDocument()
  expect(ultimaBusca()).toStrictEqual({
    nome: 'comercio', cnaes_desejados: ['6204000'], porte_desejado: 3, municipio_alvo_ibge: '5208707',
    peso_cnae: pesos[0], peso_porte: pesos[1], peso_localizacao: pesos[2],
    origem: { latitude: 0, longitude: -12.5 },
    ...(produto !== undefined && { produto_id: produto }),
  })
})

const origemA = { latitude: 0, longitude: -47.94412345678912, raio_km: 130 }
const origemB = { latitude: 10, longitude: 0, raio_km: 33 }
const blocoOrigem = () => screen.queryByRole('region', { name: 'Origem utilizada nesta prospecção' })

it('mostra uma origem retornada por execução, preservando precisão, pesos e vínculo', async () => {
  abrir()
  await consultarVinculado()
  configurarOrigem()
  enviar.mockReturnValueOnce(resposta(201, {
    id: 1, perfil, origem: origemA,
    leads: [lead, { ...lead, cnpj: '12345678000270', razao_social: 'Segundo lead' }],
  }))
  buscar()
  await screen.findByText(lead.razao_social)
  expect(ultimaBusca().origem).toStrictEqual({ latitude: -18.1656, longitude: -47.944 })
  const bloco = blocoOrigem()
  expect(within(bloco).getByRole('heading', { level: 3 })).toBeInTheDocument()
  expect(bloco).toHaveTextContent('Latitude0')
  expect(bloco).toHaveTextContent('Longitude-47,94412345678912')
  expect(bloco).toHaveTextContent('Raio utilizado130 km')
  fireEvent.click(screen.getByRole('button', { name: 'Modo avançado' }))
  expect(blocoOrigem()).toBe(bloco)
  expect(screen.getByLabelText('CNAE')).toHaveValue(50)
  expect(screen.getByLabelText('Porte')).toHaveValue(25)
  expect(screen.getByRole('spinbutton', { name: 'Município-alvo' })).toHaveValue(25)
  expect(screen.getByText('Vínculo atual: Consultoria')).toBeInTheDocument()
  expect(enviar).toHaveBeenCalledTimes(1)
  preencher('Longitude', '0')
  expect(blocoOrigem()).not.toBeInTheDocument()
  expect(screen.queryByText(lead.razao_social)).not.toBeInTheDocument()
  expect(screen.getByLabelText('CNAE')).toHaveValue(50)
  expect(screen.getByText('Vínculo atual: Consultoria')).toBeInTheDocument()
})

it.each([origemB, undefined])('substitui uma origem concluída por %j', async (nova) => {
  abrir()
  configurarOrigem()
  enviar.mockReturnValueOnce(resposta(201, { perfil, leads: [lead], origem: origemA }))
  buscar()
  await screen.findByText(lead.razao_social)
  expect(blocoOrigem()).toHaveTextContent('130 km')
  preencher('Latitude', '10')
  expect(blocoOrigem()).not.toBeInTheDocument()
  enviar.mockReturnValueOnce(resposta(201, { perfil, leads: [], origem: nova }))
  buscar()
  const resultados = await screen.findByRole('region', { name: 'Resultados da busca' })
  expect(within(resultados).getByText('Nenhuma empresa encontrada')).toBeInTheDocument()
  expect(within(resultados).queryByRole('article')).not.toBeInTheDocument()
  if (nova) {
    expect(blocoOrigem()).toHaveTextContent('Longitude0')
    expect(blocoOrigem()).toHaveTextContent('33 km')
    expect(blocoOrigem()).not.toHaveTextContent('130 km')
  } else {
    expect(blocoOrigem()).not.toBeInTheDocument()
  }
})

it('ignora origem inválida no sucesso do backend', async () => {
  abrir()
  configurarOrigem()
  enviar.mockReturnValueOnce(resposta(201, { perfil, leads: [lead], origem: { ...origemA, raio_km: '130' } }))
  buscar()
  await screen.findByText(lead.razao_social)
  expect(blocoOrigem()).not.toBeInTheDocument()
  expect(screen.queryByRole('alert')).not.toBeInTheDocument()
})

it('não restaura a origem quando a resposta pendente chega depois da edição e antes de outra busca', async () => {
  abrir()
  configurarOrigem()
  const anterior = Promise.withResolvers()
  enviar.mockReturnValueOnce(anterior.promise)
  buscar()
  expect(screen.getByText('Buscando empresas…')).toBeInTheDocument()
  preencher('Latitude', '10')
  await act(async () => anterior.resolve(resposta(201, { perfil, leads: [lead], origem: origemA })))
  expect(blocoOrigem()).not.toBeInTheDocument()
  expect(screen.queryByRole('region', { name: 'Resultados da busca' })).not.toBeInTheDocument()
})

it.each(['422', 'rede', 'inválida'])('descarta a origem anterior após falha %s e permite recuperação', async (falha) => {
  abrir()
  await consultarVinculado()
  configurarOrigem()
  enviar.mockReturnValueOnce(resposta(201, { perfil, leads: [lead], origem: origemA }))
  buscar()
  await screen.findByText(lead.razao_social)
  expect(blocoOrigem()).toBeInTheDocument()
  escolher(13)
  if (falha === 'rede') enviar.mockRejectedValueOnce(new TypeError('offline'))
  else if (falha === '422') enviar.mockReturnValueOnce(resposta(422, { origem: origemB, erro: {
    codigo: 'referencia_inexistente', mensagem: 'Referência inexistente',
  } }))
  else enviar.mockReturnValueOnce(resposta(201, { origem: origemB }))
  buscar()
  expect(await screen.findByRole('alert')).toHaveTextContent(
    falha === 'rede' ? /conectar à API/ : falha === '422' ? /Referência inexistente/ : /resposta de prospecção inválida/,
  )
  expect(blocoOrigem()).not.toBeInTheDocument()
  expect(screen.getByLabelText('Latitude')).toHaveValue('-18,1656')
  expect(campoProduto()).toHaveValue('13')
  enviar.mockReturnValueOnce(resposta(201, { perfil: { ...perfil, produto_id: 13 }, leads: [lead], origem: origemB }))
  buscar()
  await screen.findByText(lead.razao_social)
  expect(blocoOrigem()).toHaveTextContent('33 km')
  expect(screen.getByText(confirmarAlteracao)).toBeInTheDocument()
})

it('bloqueia dois submits de prospecção na mesma tarefa e permite nova busca após sucesso', async () => {
  abrir()
  const pendente = Promise.withResolvers()
  enviar.mockReturnValueOnce(pendente.promise)
  const botao = screen.getByRole('button', { name: 'Buscar empresas' })
  const form = botao.closest('form')

  act(() => {
    form.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }))
    expect(botao).toBeEnabled()
    form.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }))
  })

  expect(enviar).toHaveBeenCalledExactlyOnceWith({
    nome: 'comercio', cnaes_desejados: ['6204000'], porte_desejado: 3,
    municipio_alvo_ibge: '5208707', peso_cnae: 50, peso_porte: 25, peso_localizacao: 25,
  })
  expect(botao).toBeDisabled()
  expect(screen.getByText('Buscando empresas…')).toBeInTheDocument()
  expect(screen.queryByRole('region', { name: 'Resultados da busca' })).not.toBeInTheDocument()
  await act(async () => pendente.resolve(resposta(201, { perfil, leads: [lead] })))
  expect(screen.getByText(lead.razao_social)).toBeInTheDocument()
  expect(botao).toBeEnabled()
  buscar()
  await screen.findByText(lead.razao_social)
  expect(enviar).toHaveBeenCalledTimes(2)
})

it.each(['sucesso', 'erro'])('ignora %s antigo sem liberar a busca vigente', async (desfecho) => {
  abrir()
  await consultarVinculado()
  configurarOrigem()
  escolher(13)
  const anterior = Promise.withResolvers()
  const vigente = Promise.withResolvers()
  enviar.mockReturnValueOnce(anterior.promise).mockReturnValueOnce(vigente.promise)
  buscar()
  expect(enviar).toHaveBeenCalledTimes(1)

  preencher('Latitude', '10')
  buscar()
  expect(enviar).toHaveBeenCalledTimes(2)
  expect(ultimaBusca()).toEqual(expect.objectContaining({
    produto_id: 13, origem: { latitude: 10, longitude: -47.944 },
  }))

  await act(async () => anterior.resolve(desfecho === 'sucesso'
    ? resposta(201, { perfil: { ...perfil, produto_id: 13 }, leads: [lead], origem: origemA })
    : resposta(422, { erro: { codigo: 'referencia_inexistente', mensagem: 'Erro antigo' } })))

  const botao = screen.getByRole('button', { name: 'Buscar empresas' })
  expect(botao).toBeDisabled()
  expect(screen.getByText('Buscando empresas…')).toBeInTheDocument()
  expect(screen.queryByText('Erro antigo')).not.toBeInTheDocument()
  expect(screen.queryByText(confirmarAlteracao)).not.toBeInTheDocument()
  expect(screen.getByText('Associação pendente.')).toBeInTheDocument()
  expect(screen.queryByRole('region', { name: 'Resultados da busca' })).not.toBeInTheDocument()
  expect(blocoOrigem()).not.toBeInTheDocument()
  fireEvent.submit(botao.closest('form'))
  expect(enviar).toHaveBeenCalledTimes(2)

  await act(async () => vigente.resolve(resposta(201, {
    perfil: { ...perfil, produto_id: 13 }, leads: [], origem: origemB,
  })))
  expect(screen.getByText(confirmarAlteracao)).toBeInTheDocument()
  expect(screen.getByText('Nenhuma empresa encontrada', { selector: '.sr-only' })).toBeInTheDocument()
  expect(blocoOrigem()).toHaveTextContent('33 km')
  expect(screen.getByRole('button', { name: 'Buscar empresas' })).toBeEnabled()
})
