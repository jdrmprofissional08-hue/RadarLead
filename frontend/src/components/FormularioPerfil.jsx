import { useState } from 'react'
import OrigemProspeccao from './OrigemProspeccao.jsx'
import useCatalogoCoordenadas from './useCatalogoCoordenadas.js'
import { origemInicial, validarOrigem } from '../utils/origemProspeccao.js'
import ProdutoDoPerfil from './ProdutoDoPerfil.jsx'
import PesquisaCnae from './PesquisaCnae.jsx'
import PesquisaMunicipio from './PesquisaMunicipio.jsx'
import PesosPerfil from './PesosPerfil.jsx'
import {
  criterios,
  portesPerfil,
  totalizarPesos,
  validarPerfil,
} from '../utils/perfilProspeccao.js'

const estiloCampo = 'w-full min-w-0 rounded-lg border border-controle bg-superficie px-3 py-2.5 text-texto aria-invalid:border-erro'
const estiloBotao = 'rounded-lg px-4 py-2.5 text-sm font-semibold transition-colors'

function ErroCampo({ campo, mensagem }) {
  return mensagem && (
    <p id={`${campo}-erro`} className="mt-2 text-sm font-medium text-erro">
      {mensagem}
    </p>
  )
}

export default function FormularioPerfil({ onBuscar, onAlterar, buscando, associacao, modo, perfilInicial }) {
  const [configuracaoOrigem, setConfiguracaoOrigem] = useState(origemInicial)
  const catalogo = useCatalogoCoordenadas(modo === 'http' && configuracaoOrigem.modo === 'municipio')
  const [nome, setNome] = useState(perfilInicial?.nome ?? '')
  const [cnaes, setCnaes] = useState(perfilInicial?.cnaes_desejados ?? [])
  const [porte, setPorte] = useState(perfilInicial ? String(perfilInicial.porte_desejado) : '')
  const [municipio, setMunicipio] = useState(perfilInicial?.municipio_alvo_ibge ?? '')
  const [pesos, setPesos] = useState(() => Object.fromEntries(
    criterios.map(({ chave, inicial }) => [chave, perfilInicial ? String(perfilInicial[chave]) : inicial]),
  ))
  const [erros, setErros] = useState({})
  const porteIndisponivel = porte !== '' && !portesPerfil.some(({ codigo }) => String(codigo) === porte)


  function atributosCampo(campo, ajuda) {
    return {
      id: campo,
      'aria-invalid': Boolean(erros[campo]),
      'aria-describedby': [ajuda, erros[campo] && `${campo}-erro`].filter(Boolean).join(' ') || undefined,
    }
  }

  function limparValidacao(campo, erroRelacionado) {
    setErros((anteriores) => ({
      ...anteriores,
      [campo]: undefined,
      ...(erroRelacionado && { [erroRelacionado]: undefined }),
    }))
    onAlterar()
  }

  function enviar(evento) {
    evento.preventDefault()
    if (buscando) return
    const resultado = validarPerfil({ nome, cnaes, porte, municipio, pesos })
    const geografia = modo === 'http' ? validarOrigem(configuracaoOrigem, catalogo.dados) : { erros: {} }
    const errosEnvio = { ...resultado.erros, ...geografia.erros }
    setErros(errosEnvio)

    const ordemCampos = ['nome', 'cnae', 'porte', 'municipio', 'municipioOrigem', 'latitude', 'longitude', 'raio',
      ...criterios.map(({ chave }) => chave), 'totalPesos']
    const primeiroCampo = ordemCampos.find((campo) => errosEnvio[campo])
    if (primeiroCampo) {
      const campoFoco = primeiroCampo === 'totalPesos' ? 'peso_cnae' : primeiroCampo
      const controle = evento.currentTarget.elements.namedItem(campoFoco)
      const alternativa = primeiroCampo === 'municipioOrigem' && evento.currentTarget.querySelector('#modo-origem-municipio')
      const erroPeso = primeiroCampo === 'totalPesos' || criterios.some(({ chave }) => chave === primeiroCampo)
      const alvo = controle || alternativa || (erroPeso && evento.currentTarget.querySelector('#modo-pesos'))
      alvo?.focus()
      return
    }

    onBuscar(geografia.origem
      ? { ...resultado.perfilValidado, origem: geografia.origem }
      : resultado.perfilValidado)
  }

  return (
    <form noValidate onSubmit={enviar} className="mt-6 space-y-7 rounded-2xl border border-divisor bg-superficie p-5 shadow-xs sm:p-8">
      <div>
        <label htmlFor="nome" className="mb-2 block text-sm font-semibold">Nome do perfil</label>
        <input
          {...atributosCampo('nome')}
          name="nome"
          required
          value={nome}
          onChange={(evento) => {
            setNome(evento.target.value)
            associacao?.mudarNome()
            limparValidacao('nome')
          }}
          onBlur={() => {
            if (associacao?.consulta.etapa === 'inicial') associacao.consultar(nome)
          }}
          className={estiloCampo}
        />
        <ErroCampo campo="nome" mensagem={erros.nome} />
      </div>

      {associacao && <ProdutoDoPerfil associacao={associacao} nome={nome} buscando={buscando} />}

      <fieldset className="min-w-0 space-y-3">
        <legend className="mb-2 font-semibold text-marinho">CNAEs desejados</legend>
        <PesquisaCnae
          atributos={atributosCampo('cnae', 'cnae-ajuda')}
          estiloCampo={estiloCampo}
          selecionados={cnaes}
          onAlterar={(codigos) => {
            setCnaes(codigos)
            limparValidacao('cnae')
          }}
        />
        <ErroCampo campo="cnae" mensagem={erros.cnae} />
      </fieldset>

      <div className="grid gap-5 border-y border-divisor py-6 sm:grid-cols-2">
        <div>
          <label htmlFor="porte" className="mb-2 block text-sm font-semibold">Porte empresarial</label>
          <select
            {...atributosCampo('porte')}
            name="porte"
            required
            value={porte}
            onChange={(evento) => {
              setPorte(evento.target.value)
              limparValidacao('porte')
            }}
            className={estiloCampo}
          >
            <option value="">Selecione o porte</option>
            {porteIndisponivel && <option value={porte}>Código salvo {porte} (selecione um porte disponível)</option>}
            {portesPerfil.map(({ codigo, rotulo }) => (
              <option key={codigo} value={codigo}>{rotulo}</option>
            ))}
          </select>
          <ErroCampo campo="porte" mensagem={erros.porte} />
        </div>

        <div>
          <PesquisaMunicipio
            atributos={atributosCampo('municipio', 'municipio-ajuda')}
            codigo={municipio}
            estiloCampo={estiloCampo}
            onAlterar={(codigo) => {
              setMunicipio(codigo)
              limparValidacao('municipio')
            }}
          />
          <ErroCampo campo="municipio" mensagem={erros.municipio} />
        </div>
      </div>

      <OrigemProspeccao
        modoHttp={modo === 'http'}
        configuracao={configuracaoOrigem}
        catalogo={catalogo}
        atributosCampo={atributosCampo}
        estiloCampo={estiloCampo}
        renderizarErro={(campo) => <ErroCampo campo={campo} mensagem={erros[campo]} />}
        onAlterar={(campo, valor) => {
          setConfiguracaoOrigem((atual) => ({ ...atual, [campo]: valor }))
          setErros((atuais) => ({ ...atuais, municipioOrigem: undefined, latitude: undefined, longitude: undefined, raio: undefined }))
          onAlterar()
        }}
      />

      {perfilInicial && totalizarPesos(pesos) !== 100 && (
        <p role="status" className="text-sm font-medium text-erro">
          Para buscar com este perfil, ajuste os pesos para números inteiros de 0 a 100 com soma 100. Os valores originais continuam nos perfis salvos.
        </p>
      )}
      <PesosPerfil
        iniciarAvancado={!!perfilInicial && totalizarPesos(pesos) !== 100}
        pesos={pesos}
        erros={erros}
        atributosCampo={atributosCampo}
        estiloCampo={estiloCampo}
        renderizarErro={(campo) => <ErroCampo campo={campo} mensagem={erros[campo]} />}
        onEditar={(chave, valor) => {
          setPesos((atuais) => ({ ...atuais, [chave]: valor }))
          limparValidacao(chave, 'totalPesos')
        }}
        onEscolher={(valores) => {
          setPesos(valores)
          setErros(({ peso_cnae, peso_porte, peso_localizacao, totalPesos, ...demais }) => demais)
          onAlterar()
        }}
      />

      {modo === 'http' && (
        <p id="aviso-gravacao-perfil" className="text-sm text-suave">
          O perfil de cliente ideal descreve as empresas que você quer encontrar. Ao buscar empresas, a API cadastra
          ou atualiza o perfil pelo nome informado.
        </p>
      )}
      <button
        type="submit"
        aria-describedby={modo === 'http' ? 'aviso-gravacao-perfil' : undefined}
        disabled={buscando}
        className={`${estiloBotao} min-h-11 w-full bg-turquesa text-marinho hover:bg-turquesa/80 disabled:cursor-wait disabled:bg-acao-suave disabled:text-acao sm:w-auto`}
      >
        Buscar empresas
      </button>
    </form>
  )
}
