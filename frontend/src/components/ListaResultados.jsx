import ResultadoEmpresa from './ResultadoEmpresa.jsx'

export default function ListaResultados({ resultados }) {
  const lista = Array.isArray(resultados)
    ? resultados.filter(e => e && typeof e === 'object')
    : []

  if (!lista.length) {
    return (
      <p className="mt-4 rounded-xl border border-divisor bg-superficie p-6 text-center text-suave">
        Nenhuma empresa encontrada para os critérios selecionados.
      </p>
    )
  }

  const ordenados = [...lista].sort(
    (a, b) => (Number(b.pontuacao) || 0) -
              (Number(a.pontuacao) || 0)
  )

  const empates = new Set(
    ordenados.map(e => e.pontuacao)
  ).size < ordenados.length

  return (
    <div className="mt-4 space-y-4">
      {empates && (
        <p className="rounded-xl border border-divisor bg-fundo px-4 py-3 text-sm leading-6">
          <strong>Empates são esperados.</strong>
          {' '}A nota mede compatibilidade com CNAE, porte e cidade.
          A ordem de contato considera o CNAE principal, a ordem
          das atividades selecionadas e o capital social cadastrado.
          Capital social não representa faturamento nem chance de compra.
        </p>
      )}

      <ol className="space-y-3">
        {ordenados.map((empresa, indice) => (
          <li key={empresa.cnpj || indice} className="min-w-0">
            <ResultadoEmpresa
              empresa={empresa}
              posicao={indice + 1}
            />
          </li>
        ))}
      </ol>
    </div>
  )
}
