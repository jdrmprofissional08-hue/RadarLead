import { useState } from 'react'
import { criterios, totalizarPesos } from '../utils/perfilProspeccao.js'

const opcoes = [
  {
    id: 'padrao',
    nome: 'Equilibrado',
    descricao: 'Prioriza a atividade econômica.',
    valores: ['50', '25', '25']
  },
  {
    id: 'porte',
    nome: 'Priorizar porte',
    descricao: 'Prioriza o tamanho da empresa.',
    valores: ['25', '50', '25']
  },
  {
    id: 'cidade',
    nome: 'Priorizar cidade',
    descricao: 'Prioriza empresas do mesmo município.',
    valores: ['25', '25', '50']
  }
]

export default function PesosPerfil({
  pesos, erros, atributosCampo, estiloCampo,
  renderizarErro, onEditar, onEscolher,
  iniciarAvancado = false
}) {
  const [avancado, setAvancado] = useState(iniciarAvancado)
  const total = totalizarPesos(pesos)

  const ativo = opcoes.find(opcao =>
    criterios.every(
      (criterio, i) =>
        Number(pesos[criterio.chave]) === Number(opcao.valores[i])
    )
  )

  return (
    <section className="space-y-5">
      <div>
        <h2 className="text-xl font-bold text-marinho">
          Prioridade da recomendação
        </h2>

        <p className="mt-2 text-sm leading-6 text-suave">
          A classificação considera CNAE, porte e municipio.
          Empresas da mesma cidade recebem todos os pontos
          do critério municipal.
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        {opcoes.map(opcao => {
          const selecionada = ativo?.id === opcao.id

          const valores = Object.fromEntries(
            criterios.map((criterio, i) => [
              criterio.chave, opcao.valores[i]
            ])
          )

          return (
            <button
              key={opcao.id}
              type="button"
              aria-pressed={selecionada}
              onClick={() => onEscolher(valores)}
              className={
                `rounded-xl border p-5 text-left transition-colors
                ${selecionada
                  ? 'border-acao bg-acao-suave ring-1 ring-acao'
                  : 'border-divisor bg-superficie hover:border-acao'}`
              }
            >
              <span className="block font-bold text-marinho">
                {opcao.nome}
                {selecionada ? ' ?' : ''}
              </span>

              <span className="mt-2 block text-sm text-suave">
                {opcao.descricao}
              </span>

              <span className="mt-4 block text-xs font-semibold text-acao">
                CNAE {opcao.valores[0]} |
                Porte {opcao.valores[1]} |
                Cidade {opcao.valores[2]}
              </span>
            </button>
          )
        })}
      </div>

      <button
        type="button"
        id="modo-pesos"
        aria-expanded={avancado}
        onClick={() => setAvancado(!avancado)}
        className="rounded-lg border border-controle px-4 py-2 text-sm font-semibold text-acao"
      >
        {avancado ? 'Fechar ajustes' : 'Personalizar pesos'}
      </button>

      {avancado && (
        <div className="space-y-4 rounded-xl bg-fundo p-5">
          <div className="grid gap-4 sm:grid-cols-3">
            {criterios.map(({ chave, rotulo }) => (
              <div key={chave}>
                <label
                  htmlFor={chave}
                  className="mb-2 block text-sm font-semibold"
                >
                  {rotulo}
                </label>

                <input
                  {...atributosCampo(chave)}
                  name={chave}
                  type="number"
                  min="0"
                  max="100"
                  step="1"
                  value={pesos[chave]}
                  onChange={e => onEditar(chave, e.target.value)}
                  className={estiloCampo}
                />

                {renderizarErro(chave)}
              </div>
            ))}
          </div>

          <p className="text-sm font-semibold">
            Total: {total ?? '--'} / 100
          </p>

          {renderizarErro('totalPesos')}
        </div>
      )}

      {!avancado && total !== 100 && (
        <p role="alert" className="text-sm text-erro">
          Os pesos precisam somar 100.
          Selecione uma configuracao ou personalize.
        </p>
      )}
    </section>
  )
}
