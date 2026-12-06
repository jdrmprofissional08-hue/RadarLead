import { municipiosPorCodigo } from '../utils/pesquisaMunicipio.js'

const formatoPontos = new Intl.NumberFormat('pt-BR', { maximumSignificantDigits: 21 })
const formatoDistancia = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 2 })
const indisponivel = 'Não informado'
const rotulosPorte = new Map([[1, 'ME'], [3, 'EPP'], [5, 'Demais']])
const rotulosStatus = new Map([
  ['novo', 'Novo'],
  ['contatado', 'Contatado'],
  ['convertido', 'Convertido'],
  ['descartado', 'Descartado'],
])

const rotulosOrigemGeo = new Map([
  ['cep', 'CEP'],
  ['municipio_centroide', 'Centróide municipal'],
  ['informada', 'Informada'],
])
const rotulosPrecisaoGeo = new Map([
  ['exata', 'exata'],
  ['aproximada_cep', 'aproximada (CEP)'],
  ['aproximada_municipio', 'aproximada (município)'],
])

export default function ResultadoEmpresa({ empresa }) {
  const municipio = municipiosPorCodigo.get(empresa.municipio_ibge)
  const cnae = empresa.cnae_principal?.replace(/^(\d{4})(\d)(\d{2})$/, '$1-$2/$3')
  const cnpjFormatado = empresa.cnpj?.replace(/^(\d{2})(\d{3})(\d{3})(\d{4})(\d{2})$/, '$1.$2.$3/$4-$5')
  const { pontuacao, distancia_km, origem_localizacao, precisao_localizacao } = empresa
  const pontuacaoFinita = Number.isFinite(pontuacao)
  const naFaixa = pontuacaoFinita && pontuacao >= 0 && pontuacao <= 100
  const pontos = pontuacaoFinita ? formatoPontos.format(pontuacao) : indisponivel

  return (
    <article className="rounded-xl border border-divisor bg-superficie p-4 shadow-xs sm:p-5">
      <header className="space-y-3">
        <h3 className="min-w-0 text-xl font-semibold wrap-anywhere text-marinho">
          {empresa.razao_social || 'Empresa sem nome informado'}
        </h3>
        <div className="space-y-2 rounded-lg bg-acao-suave px-3 py-2.5 text-acao">
          <p className="text-sm font-semibold wrap-anywhere">
            Pontuação de compatibilidade: {pontos}{naFaixa ? ' de 100 pontos' : ''}
          </p>
          {naFaixa && (
            <div aria-hidden="true" className="h-2 overflow-hidden rounded-full bg-superficie ring-1 ring-controle">
              <div className="h-full bg-acao" style={{ width: `${pontuacao}%` }} />
            </div>
          )}
          {pontuacaoFinita && !naFaixa && <p className="text-sm">Valor fora da faixa esperada de 0 a 100 pontos.</p>}
        </div>
      </header>

      <dl className="mt-3 grid gap-2 wrap-anywhere rounded-lg bg-fundo px-3 py-2.5 text-sm sm:grid-cols-3">
        {cnpjFormatado && (
          <div>
            <dt className="mb-0.5 font-medium text-suave">CNPJ</dt>
            <dd>{cnpjFormatado}</dd>
          </div>
        )}
        <div>
          <dt className="mb-0.5 font-medium text-suave">CNAE principal</dt>
          <dd>{cnae || indisponivel}</dd>
        </div>
        <div>
          <dt className="mb-0.5 font-medium text-suave">Porte</dt>
          <dd>{empresa.porte_descricao || (rotulosPorte.get(empresa.porte) ?? indisponivel)}</dd>
        </div>
        {empresa.status && (
          <div>
            <dt className="mb-0.5 font-medium text-suave">Status</dt>
            <dd>{rotulosStatus.get(empresa.status) ?? empresa.status}</dd>
          </div>
        )}
        <div>
          <dt className="mb-0.5 font-medium text-suave">Município</dt>
          <dd>{municipio ? `${municipio.nome} (${municipio.uf})` : empresa.municipio_ibge || indisponivel}</dd>
        </div>
        {Number.isFinite(distancia_km) && distancia_km >= 0 && (
          <div>
            <dt className="mb-0.5 font-medium text-suave">Distância em linha reta</dt>
            <dd>{formatoDistancia.format(distancia_km)} km</dd>
          </div>
        )}
        {origem_localizacao && (
          <div>
            <dt className="mb-0.5 font-medium text-suave">Localização</dt>
            <dd>
              {rotulosOrigemGeo.get(origem_localizacao) ?? origem_localizacao}
              {precisao_localizacao ? ` — ${rotulosPrecisaoGeo.get(precisao_localizacao) ?? precisao_localizacao}` : ''}
            </dd>
          </div>
        )}
      </dl>

      <h4 className="mt-4 text-sm font-semibold">Por que esta empresa foi recomendada?</h4>
      {empresa.justificativas?.length > 0 ? (
        <ul className="mt-2 list-disc space-y-1.5 pl-5 text-sm leading-relaxed text-suave">
          {empresa.justificativas.map((justificativa, indice) => (
            <li key={indice} className="whitespace-pre-wrap wrap-anywhere">{justificativa}</li>
          ))}
        </ul>
      ) : (
        <p className="mt-1 text-sm text-suave">Nenhuma justificativa informada</p>
      )}
    </article>
  )
}
