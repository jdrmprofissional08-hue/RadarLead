import { cnaesPorCodigo, formatarCnae } from '../utils/pesquisaCnae.js'
import { municipiosPorCodigo } from '../utils/pesquisaMunicipio.js'
import { criterios, portesPerfil } from '../utils/perfilProspeccao.js'

const numero = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 2 })

export default function CriteriosSalvos({ perfil, produtos = [] }) {
  const municipio = municipiosPorCodigo.get(perfil.municipio_alvo_ibge)
  const porte = portesPerfil.find(({ codigo }) => codigo === perfil.porte_desejado)
  const produto = produtos.find(({ id }) => id === perfil.produto_id)
  const campos = [
    ['CNAEs', perfil.cnaes_desejados.map((codigo) => {
      const cnae = cnaesPorCodigo.get(codigo)
      return cnae ? `${formatarCnae(codigo)} · ${cnae.descricao}` : codigo
    }).join('; ') || 'Nenhum informado'],
    ['Porte', porte?.rotulo ?? `Código ${perfil.porte_desejado}`],
    ['Município-alvo', municipio ? `${municipio.nome} (${municipio.uf})` : perfil.municipio_alvo_ibge],
    ['Pesos', criterios.map(({ chave, rotulo }) => `${rotulo} ${numero.format(perfil[chave])}`).join(' · ')],
    ['Produto', produto?.nome ?? (perfil.produto_id === null ? 'Sem produto associado' : `Produto #${perfil.produto_id}`)],
  ]
  if (perfil.capital_minimo > 0) campos.push(['Capital mínimo', numero.format(perfil.capital_minimo)])

  return (
    <dl className="mt-3 grid gap-x-6 gap-y-3 text-sm wrap-anywhere sm:grid-cols-2">
      {campos.map(([rotulo, valor]) => (
        <div key={rotulo} className="min-w-0">
          <dt className="font-semibold text-marinho">{rotulo}</dt>
          <dd>{valor}</dd>
        </div>
      ))}
    </dl>
  )
}
