import { municipiosPorCodigo } from '../utils/pesquisaMunicipio.js'

const numero = new Intl.NumberFormat('pt-BR', {
  maximumFractionDigits: 2
})

const portes = {
  1: 'Microempresa',
  3: 'Empresa de pequeno porte',
  5: 'Demais empresas'
}

function mostrarCnae(valor) {
  const c = String(valor || '')
  return c.length === 7
    ? `${c.slice(0,4)}-${c.slice(4,5)}/${c.slice(5)}`
    : (c || 'Não informado')
}

function mostrarCnpj(valor) {
  const c = String(valor || '')
  return c.length === 14
    ? `${c.slice(0,2)}.${c.slice(2,5)}.${c.slice(5,8)}/${c.slice(8,12)}-${c.slice(12)}`
    : (c || 'Não informado')
}

export default function ResultadoEmpresa({ empresa = {}, posicao }) {
  const cidade = municipiosPorCodigo.get(
    String(empresa.municipio_ibge || '')
  )

  const motivos = Array.isArray(empresa.justificativas)
    ? empresa.justificativas
    : []

  const pontos = Number(empresa.pontuacao)
  const nota = Number.isFinite(pontos)
    ? numero.format(pontos)
    : 'Não informada'

  return (
    <article className="min-w-0 overflow-hidden rounded-2xl border border-divisor bg-superficie p-4 shadow-xs sm:p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <p className="text-xs font-semibold uppercase tracking-wide text-acao">
            Prioridade de contato #{posicao}
          </p>

          <h3 className="mt-1 break-words text-lg font-bold leading-snug text-marinho">
            {String(empresa.razao_social || 'Empresa sem nome')}
          </h3>

          <p className="mt-1 break-all text-sm text-suave">
            CNPJ: {mostrarCnpj(empresa.cnpj)}
          </p>
        </div>

        <div className="shrink-0 rounded-xl bg-acao-suave px-4 py-2 text-center text-acao">
          <div className="text-xl font-bold">{nota}/100</div>
          <div className="text-xs">Compatibilidade</div>
        </div>
      </div>

      <dl className="mt-4 grid min-w-0 grid-cols-1 gap-3 rounded-xl bg-fundo p-3 text-sm sm:grid-cols-3">
        <div className="min-w-0">
          <dt className="text-xs text-suave">CNAE principal</dt>
          <dd className="break-words font-semibold">
            {mostrarCnae(empresa.cnae_principal)}
          </dd>
        </div>

        <div className="min-w-0">
          <dt className="text-xs text-suave">Porte</dt>
          <dd className="break-words font-semibold">
            {empresa.porte_descricao || portes[empresa.porte] || 'Não informado'}
          </dd>
        </div>

        <div className="min-w-0">
          <dt className="text-xs text-suave">Município</dt>
          <dd className="break-words font-semibold">
            {cidade
              ? `${cidade.nome} (${cidade.uf})`
              : (empresa.municipio_ibge || 'Não informado')}
          </dd>
        </div>
      </dl>

      <details className="mt-3 rounded-lg border border-divisor p-3">
        <summary className="cursor-pointer text-sm font-semibold text-acao">
          Ver pontuação e critérios de desempate
        </summary>

        <ul className="mt-3 list-disc space-y-1 pl-5 text-sm leading-6 text-suave">
          {motivos.map((texto, indice) => (
            <li key={indice} className="break-words">
              {String(texto)}
            </li>
          ))}
        </ul>
      </details>
    </article>
  )
}
