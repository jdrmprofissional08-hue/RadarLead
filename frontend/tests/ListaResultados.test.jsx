// @vitest-environment jsdom
import { render, screen, within } from '@testing-library/react'
import { expect, it } from 'vitest'
import ListaResultados from '../src/components/ListaResultados.jsx'

it('ordena por pontos, mantém empates e exibe zero e os três portes', () => {
  const resultados = Object.freeze([
    { id: 'a', razao_social: 'Alfa', pontuacao: 0, porte: 1 },
    { id: 'b', razao_social: 'Beta', pontuacao: 50.25, porte: 3 },
    { id: 'c', razao_social: 'Gama', pontuacao: 100, porte: 5, justificativas: ['CNAE compatível'] },
    { id: 'd', razao_social: 'Delta', pontuacao: 50.25, porte: 5 },
    { id: 'e', razao_social: 'Épsilon', pontuacao: 9.75, porte: 3 },
  ])

  render(<ListaResultados resultados={resultados} />)
  const cartoes = screen.getAllByRole('article')
  expect(cartoes.map((cartao) => within(cartao).getByRole('heading', { level: 3 }).textContent))
    .toEqual(['Gama', 'Beta', 'Delta', 'Épsilon', 'Alfa'])
  expect(within(cartoes[0]).getByText('Demais')).toBeInTheDocument()
  for (const cartao of cartoes) {
    expect(within(cartao).getByRole('heading', { level: 4, name: 'Por que esta empresa foi recomendada?' })).toBeInTheDocument()
  }
  expect(within(cartoes[0]).getByText('CNAE compatível')).toBeInTheDocument()
  expect(within(cartoes[1]).getByText('EPP')).toBeInTheDocument()
  expect(within(cartoes[4]).getByText('ME')).toBeInTheDocument()
  expect(within(cartoes[4]).getByText('Pontuação de compatibilidade: 0 de 100 pontos')).toBeInTheDocument()
})

it('exibe o estado vazio', () => {
  render(<ListaResultados resultados={[]} />)
  expect(screen.getByText('Nenhuma empresa encontrada')).toBeInTheDocument()
  expect(screen.queryByRole('article')).not.toBeInTheDocument()
})


it.each([[100, '100'], [42, '42'], [0, '0'], [12.375, '12,375']])(
  'apresenta %s pontos com texto pt-BR e barra proporcional decorativa', (pontuacao, texto) => {
    render(<ListaResultados resultados={[{ id: 'a', razao_social: 'Alfa', pontuacao }]} />)
    const cartao = screen.getByRole('article')
    expect(within(cartao).getByText(`Pontuação de compatibilidade: ${texto} de 100 pontos`)).toBeInTheDocument()
    const trilha = cartao.querySelector('[aria-hidden="true"]')
    expect(trilha.firstElementChild.style.width).toBe(`${pontuacao}%`)
    expect(trilha).not.toHaveAttribute('tabindex')
    expect(within(cartao).queryByRole('progressbar')).not.toBeInTheDocument()
  },
)

it.each([[105.5, '105,5'], [-0.25, '-0,25']])('preserva a pontuação fora da faixa %s sem barra', (pontuacao, texto) => {
  render(<ListaResultados resultados={[{ id: 'a', razao_social: 'Alfa', pontuacao }]} />)
  const cartao = screen.getByRole('article')
  expect(within(cartao).getByText(`Pontuação de compatibilidade: ${texto}`)).toBeInTheDocument()
  expect(within(cartao).getByText('Valor fora da faixa esperada de 0 a 100 pontos.')).toBeInTheDocument()
  expect(cartao.querySelector('[aria-hidden="true"]')).not.toBeInTheDocument()
})

it('mantém as justificativas originais em ordem e informa quando nenhuma foi fornecida', () => {
  const justificativas = ['CNAE diferente: +0 pontos', 'Observação original — revisão manual.', 'Linha um\nLinha dois']
  render(<ListaResultados resultados={[
    { id: 'a', razao_social: 'Alfa', pontuacao: 30, justificativas },
    { id: 'b', razao_social: 'Beta', pontuacao: 0, justificativas: [] },
  ]} />)
  const [alfa, beta] = screen.getAllByRole('article')
  expect(within(within(alfa).getByRole('list')).getAllByRole('listitem').map((item) => item.textContent)).toEqual(justificativas)
  expect(within(beta).getByText('Nenhuma justificativa informada')).toBeInTheDocument()
  expect(within(beta).queryByRole('list')).not.toBeInTheDocument()
})

it('formata distâncias em linha reta, inclusive zero, e omite valores indisponíveis', () => {
  const valores = [5, 0, 12.34, null, undefined, -1, '5', Infinity]
  render(<ListaResultados resultados={valores.map((distancia_km, id) => ({
    id, distancia_km, razao_social: `Empresa ${id}`, pontuacao: 50,
  }))} />)
  const cartoes = screen.getAllByRole('article')
  expect(screen.getAllByText('Distância em linha reta')).toHaveLength(3)
  for (const [i, valor] of ['5 km', '0 km', '12,34 km'].entries()) {
    expect(within(cartoes[i]).getByText(valor)).toBeInTheDocument()
  }
})
