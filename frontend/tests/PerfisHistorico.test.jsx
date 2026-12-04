// @vitest-environment jsdom
import { act, fireEvent, render, screen, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import App from '../src/App.jsx'

const perfil = {
  id: 55, nome: 'Perfil salvo de teste', produto_id: 1, cnaes_desejados: ['6204000'],
  porte_desejado: 3, municipio_alvo_ibge: '5208707', peso_cnae: 50, peso_porte: 25, peso_localizacao: 25,
}
const decimal = { ...perfil, id: 50, nome: 'Perfil decimal', peso_cnae: 0.01, peso_porte: 64.04, peso_localizacao: 35.95 }
const produto = { id: 1, nome: 'Consultoria', descricao: null, empresa_usuaria_id: 1 }
const resumo = {
  id: 113, perfil_id: 55, total_empresas_avaliadas: 8, total_leads: 3, status: 'concluida', criada_em: '2026-11-28T19:58:12.000000',
}
const lead = (cnpj, razao_social, pontuacao) => ({ cnpj, razao_social, pontuacao, justificativas: ['Justificativa registrada'] })
const leads = [
  lead('98000002000130', 'Primeiro empate', 50.75),
  lead('98000003000120', 'Segundo empate', 50.75),
  lead('98000001000130', 'Lead com nota zero', 0),
]
let pedidos
const respostas = (dados, status = 200) => Response.json(dados, { status })
const filtradas = (metodo) => pedidos.mock.calls.filter(([, opcoes]) => opcoes?.method === metodo)

function abrir(path) {
  render(<MemoryRouter initialEntries={[path]}><App /></MemoryRouter>)
}
function clicarLink(nome) {
  fireEvent.click(screen.getByRole('link', { name: nome }))
}

beforeEach(() => {
  vi.stubEnv('VITE_RADARLEAD_MODO', 'http')
  vi.stubEnv('VITE_RADARLEAD_API_URL', 'http://localhost:8001')
  pedidos = vi.fn(async (url, opcoes) => {
    const rota = new URL(url)
    if (rota.pathname === '/api/perfis') return respostas({ perfis: [perfil, decimal] })
    if (rota.pathname === '/api/produtos') return respostas({ produtos: [produto] })
    if (rota.pathname === '/api/prospeccoes/113') return respostas({ ...resumo, perfil, leads: leads.map((lead) => ({ ...lead, distancia_km: null })) })
    if (rota.pathname === '/api/prospeccoes/112') return respostas({ ...resumo, id: 112, perfil, total_leads: 0, leads: [] })
    if (rota.pathname === '/api/prospeccoes') {
      if (opcoes.method === 'POST') return respostas({ id: 114, perfil, leads: [] }, 201)
      if (rota.searchParams.get('perfil_id') === '50') return respostas({ prospeccoes: [] })
      return respostas({ prospeccoes: [{ ...resumo, id: 112 }, resumo] })
    }
    return respostas({ erro: { codigo: 'nao_encontrado' } }, 404)
  })
  vi.stubGlobal('fetch', pedidos)
})
afterEach(() => {
  vi.unstubAllEnvs()
  vi.unstubAllGlobals()
})

it('lista critérios salvos, carrega o perfil e mantém vínculo por omissão até a busca explícita', async () => {
  abrir('/')
  clicarLink('Perfis salvos')
  expect(screen.getByRole('heading', { level: 1, name: 'Perfis salvos' })).toBeInTheDocument()
  const cartao = (await screen.findByRole('heading', { name: perfil.nome })).closest('li')
  expect(await within(cartao).findByText('Consultoria', { selector: 'dd' })).toBeInTheDocument()
  expect(screen.getAllByText('Goiânia (GO)', { selector: 'dd' })).toHaveLength(2)
  clicarLink('Usar perfil Perfil salvo de teste')
  expect(await screen.findByLabelText('Nome do perfil')).toHaveValue(perfil.nome)
  expect(screen.getByRole('button', { name: /Remover CNAE 6204000/ })).toBeInTheDocument()
  expect(screen.getByLabelText('Porte empresarial')).toHaveValue('3')
  expect(screen.getByRole('button', { name: /Remover município Goiânia/ })).toBeInTheDocument()
  expect(screen.getByRole('radio', { name: /Padrão/ })).toBeChecked()
  expect(screen.getByRole('radio', { name: 'Usar configuração do servidor' })).toBeChecked()
  expect(screen.getByText('Vínculo atual: Consultoria')).toBeInTheDocument()
  expect(filtradas('POST')).toHaveLength(0)
  fireEvent.click(screen.getByRole('button', { name: 'Buscar empresas' }))
  await screen.findByRole('heading', { name: 'Resultados da busca' })
  expect(filtradas('POST')).toHaveLength(1)
  expect(JSON.parse(filtradas('POST')[0][1].body)).toEqual({
    nome: perfil.nome, cnaes_desejados: ['6204000'], porte_desejado: 3, municipio_alvo_ibge: '5208707',
    peso_cnae: 50, peso_porte: 25, peso_localizacao: 25,
  })
})

it('preserva decimais e bloqueia o envio até o usuário ajustar explicitamente os pesos', async () => {
  abrir('/perfis/50/usar')
  expect(await screen.findByLabelText('Nome do perfil')).toHaveValue(decimal.nome)
  expect(screen.getByRole('spinbutton', { name: 'CNAE' })).toHaveValue(0.01)
  expect(screen.getByRole('spinbutton', { name: 'Porte' })).toHaveValue(64.04)
  expect(screen.getByRole('spinbutton', { name: 'Município-alvo' })).toHaveValue(35.95)
  expect(screen.getByText(/ajuste os pesos para números inteiros/)).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Buscar empresas' }))
  expect(filtradas('POST')).toHaveLength(0)
  fireEvent.click(screen.getByRole('button', { name: 'Voltar ao modo simples' }))
  fireEvent.click(screen.getByRole('radio', { name: /Padrão/ }))
  fireEvent.click(screen.getByRole('button', { name: 'Buscar empresas' }))
  expect(await screen.findByRole('heading', { name: 'Resultados da busca' })).toBeInTheDocument()
  expect(JSON.parse(filtradas('POST')[0][1].body)).toEqual(expect.objectContaining({
    peso_cnae: 50, peso_porte: 25, peso_localizacao: 25,
  }))
})

it('exibe códigos fora do catálogo em vez de substituir critérios carregados', async () => {
  pedidos.mockResolvedValueOnce(respostas({ perfis: [{
    ...perfil, porte_desejado: 9, municipio_alvo_ibge: '9999999', cnaes_desejados: ['9999999'],
  }] }))
  abrir('/perfis/55/usar')
  expect(await screen.findByLabelText('Nome do perfil')).toHaveValue(perfil.nome)
  expect(screen.getByRole('button', { name: /Remover CNAE 9999999/ })).toBeInTheDocument()
  expect(screen.getByRole('button', { name: /Remover município código salvo 9999999/ })).toBeInTheDocument()
  expect(screen.getByLabelText('Porte empresarial')).toHaveValue('9')
  fireEvent.click(screen.getByRole('button', { name: 'Buscar empresas' }))
  expect(filtradas('POST')).toHaveLength(0)
})

it('exibe histórico decrescente e solicita filtro ao servidor sem aplicar resposta antiga', async () => {
  const inicial = Promise.withResolvers()
  const rotina = pedidos.getMockImplementation()
  pedidos.mockImplementation((url, opcoes) => url.endsWith('/api/prospeccoes') ? inicial.promise : rotina(url, opcoes))
  abrir('/historico')
  const filtro = screen.getByLabelText('Filtrar por perfil')
  await screen.findByRole('option', { name: decimal.nome })
  fireEvent.change(filtro, { target: { value: '50' } })
  expect(await screen.findByText('Nenhuma prospecção encontrada.')).toBeInTheDocument()
  expect(pedidos.mock.calls.some(([url]) => url.endsWith('/api/prospeccoes?perfil_id=50'))).toBe(true)
  await act(async () => inicial.resolve(respostas({ prospeccoes: [resumo] })))
  expect(screen.queryByRole('link', { name: 'Prospecção #113' })).not.toBeInTheDocument()
  fireEvent.change(filtro, { target: { value: '55' } })
  await screen.findByRole('link', { name: 'Prospecção #113' })
  expect(screen.getAllByRole('heading', { level: 2 }).map((h) => h.textContent)).toEqual(['Prospecção #113', 'Prospecção #112'])
  clicarLink('Prospecção #113')
  expect(await screen.findByRole('heading', { name: `Perfil atual: ${perfil.nome}` })).toBeInTheDocument()
  expect(screen.getByRole('link', { name: 'Voltar ao histórico' })).toHaveAttribute('href', '/historico?perfil_id=55')
  const registrados = within(screen.getByRole('region', { name: 'Resultados registrados' }))
  expect(registrados.getAllByRole('heading', { level: 3 }).map((h) => h.textContent)).toEqual(leads.map((x) => x.razao_social))
  expect(registrados.getAllByText(/50,75 de 100/)).toHaveLength(2)
  expect(registrados.getByText(/compatibilidade: 0 de 100/)).toBeInTheDocument()
  expect(registrados.getAllByText('Justificativa registrada')).toHaveLength(3)
  expect(screen.queryByText('Origem utilizada nesta prospecção')).not.toBeInTheDocument()
  expect(registrados.queryByText('Distância em linha reta')).not.toBeInTheDocument()
  expect(filtradas('POST')).toHaveLength(0)
})

it('apresenta erro de perfil e tenta novamente, inclusive com lista vazia', async () => {
  const rotina = pedidos.getMockImplementation()
  let ultima = false
  pedidos.mockImplementation((url, opcoes) => {
    if (!url.endsWith('/api/perfis')) return rotina(url, opcoes)
    if (ultima) return Promise.resolve(respostas({ perfis: [] }))
    ultima = true
    return Promise.resolve(respostas({}, 503))
  })
  abrir('/perfis')
  expect(await screen.findByRole('alert')).toHaveTextContent(/banco de dados está indisponível/)
  fireEvent.click(screen.getByRole('button', { name: 'Tentar novamente' }))
  expect(await screen.findByText('Nenhum perfil salvo.')).toBeInTheDocument()
})

it('trata execução inacessível e permite voltar ao histórico', async () => {
  abrir('/historico/999')
  expect(await screen.findByRole('alert')).toHaveTextContent('Prospecção não encontrada ou indisponível para esta empresa.')
  clicarLink('Voltar ao histórico')
  expect(await screen.findByRole('link', { name: 'Prospecção #113' })).toBeInTheDocument()
})

it('mostra execução sem leads como detalhe válido', async () => {
  abrir('/historico/112')
  expect(await screen.findByText('Nenhuma empresa encontrada')).toBeInTheDocument()
  expect(screen.getByRole('heading', { name: 'Prospecção #112' })).toBeInTheDocument()
})

it('em modo simulado lista e histórico orientam uso da API sem requisições', () => {
  vi.stubEnv('VITE_RADARLEAD_MODO', 'simulado')
  abrir('/perfis')
  expect(screen.getByText(/consulta de perfis persistidos depende da API/)).toBeInTheDocument()
  clicarLink('Histórico')
  expect(screen.getByText(/consulta do histórico depende da API/)).toBeInTheDocument()
  expect(pedidos).not.toHaveBeenCalled()
})
