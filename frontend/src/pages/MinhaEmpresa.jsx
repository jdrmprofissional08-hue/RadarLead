import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import ProdutosEmpresa from '../components/ProdutosEmpresa.jsx'
import { consultarDadosPorCnpj, consultarEmpresa, salvarEmpresa } from '../services/empresaUsuariaHttp.js'
import { empresaVazia, formatarCnpj, validarEmpresa } from '../utils/empresaUsuaria.js'

const campos = [
  { chave: 'nome', rotulo: 'Nome da empresa', autoComplete: 'organization', maxLength: 200 },
  { chave: 'cnpj', rotulo: 'CNPJ', inputMode: 'numeric' },
  { chave: 'email', rotulo: 'E-mail', type: 'email', autoComplete: 'email', maxLength: 254 },
]

function dadosDoFormulario(empresa) {
  return empresa ? { ...empresa, cnpj: formatarCnpj(empresa.cnpj) } : empresaVazia
}

function posicaoFormatada(valor, posicao, formatado, avancarSeparador) {
  let digitos = valor.slice(0, posicao).replace(/[^0-9]/g, '').length
  let indice = 0
  while (digitos > 0 && indice < formatado.length) {
    if (/[0-9]/.test(formatado[indice])) digitos -= 1
    indice += 1
  }
  if (avancarSeparador && /[./-]/.test(formatado[indice] ?? '')) indice += 1
  return indice
}

function CadastroEmpresa() {
  const [dados, setDados] = useState(empresaVazia)
  const [consulta, setConsulta] = useState({ etapa: 'carregando' })
  const [tentativa, setTentativa] = useState(0)
  const [erros, setErros] = useState({})
  const [envio, setEnvio] = useState({ etapa: 'inicial' })
  const [buscaCnpj, setBuscaCnpj] = useState({ etapa: 'inicial' })
  const emEnvio = useRef(false)
  const campoCnpj = useRef(null)
  const selecaoCnpj = useRef(null)

  useLayoutEffect(() => {
    const selecao = selecaoCnpj.current
    selecaoCnpj.current = null
    if (selecao && document.activeElement === campoCnpj.current) {
      campoCnpj.current.setSelectionRange(...selecao)
    }
  }, [dados])

  function editarCampo(chave, valor) {
    setDados((atuais) => ({ ...atuais, [chave]: valor }))
    setErros((atuais) => ({ ...atuais, [chave]: undefined }))
    setEnvio({ etapa: 'inicial' })
  }

  function editarCnpj(valor, inicio, fim, avancarSeparador = false) {
    const formatado = formatarCnpj(valor)
    selecaoCnpj.current = valor === formatado ? [inicio, fim] : [
      posicaoFormatada(valor, inicio, formatado, avancarSeparador),
      posicaoFormatada(valor, fim, formatado, avancarSeparador),
    ]
    editarCampo('cnpj', formatado)
  }

  function excluirAoLadoDoSeparador(evento) {
    if (evento.key !== 'Backspace' && evento.key !== 'Delete') return
    if (evento.altKey || evento.ctrlKey || evento.metaKey || evento.shiftKey) return
    const { value, selectionStart, selectionEnd } = evento.currentTarget
    if (selectionStart !== selectionEnd || value !== formatarCnpj(value)) return

    const paraTras = evento.key === 'Backspace'
    const separador = paraTras ? selectionStart - 1 : selectionStart
    const digito = paraTras ? separador - 1 : separador + 1
    if (!/[./-]/.test(value[separador] ?? '') || !/[0-9]/.test(value[digito] ?? '')) return

    evento.preventDefault()
    const posicao = paraTras ? digito : separador
    editarCnpj(value.slice(0, digito) + value.slice(digito + 1), posicao, posicao)
  }

  useEffect(() => {
    const controle = new AbortController()
    consultarEmpresa(controle.signal).then((empresa) => {
      if (controle.signal.aborted) return
      setDados(dadosDoFormulario(empresa))
      setConsulta({ etapa: empresa ? 'cadastrada' : 'vazia' })
    }).catch((erro) => {
      if (!controle.signal.aborted) setConsulta({ etapa: 'erro', mensagem: erro.message })
    })
    return () => controle.abort()
  }, [tentativa])

  async function preencherPorCnpj() {
    setBuscaCnpj({ etapa: 'carregando' })
    try {
      const retorno = await consultarDadosPorCnpj(dados.cnpj)
      setDados((atuais) => ({
        ...atuais,
        nome: retorno.razao_social || atuais.nome,
      }))
      setErros((atuais) => ({ ...atuais, nome: undefined, cnpj: undefined }))
      setBuscaCnpj({ etapa: 'sucesso', dados: retorno })
    } catch (erro) {
      setBuscaCnpj({ etapa: 'erro', mensagem: erro.message })
    }
  }

  async function enviar(evento) {
    evento.preventDefault()
    if (emEnvio.current) return
    const validacao = validarEmpresa(dados)
    setErros(validacao.erros)
    const primeiroCampo = Object.keys(validacao.erros)[0]
    if (primeiroCampo) {
      setEnvio({ etapa: 'inicial' })
      evento.currentTarget.elements.namedItem(primeiroCampo)?.focus()
      return
    }

    emEnvio.current = true
    setEnvio({ etapa: 'salvando' })
    try {
      const empresa = await salvarEmpresa(validacao.dados)
      setDados(dadosDoFormulario(empresa))
      setConsulta({ etapa: 'cadastrada' })
      setEnvio({ etapa: 'sucesso' })
    } catch (erro) {
      setEnvio({ etapa: 'erro', mensagem: erro.message })
    } finally {
      emEnvio.current = false
    }
  }

  if (consulta.etapa === 'carregando') {
    return <p role="status" className="mt-6 text-suave">Consultando empresa usuária…</p>
  }
  if (consulta.etapa === 'erro') {
    return (
      <>
        <div className="mt-6 rounded-xl border border-divisor bg-superficie p-5">
          <p role="alert" className="text-erro">Falha na consulta. {consulta.mensagem}</p>
          <button type="button" onClick={() => {
            setConsulta({ etapa: 'carregando' })
            setTentativa((atual) => atual + 1)
          }} className="mt-3 min-h-11 rounded-lg bg-turquesa px-4 font-semibold text-marinho">
            Tentar novamente
          </button>
        </div>
        <ProdutosEmpresa estadoEmpresa="erro" />
      </>
    )
  }

  const salvando = envio.etapa === 'salvando'
  return (
    <>
      <form noValidate onSubmit={enviar} className="mt-6 max-w-2xl space-y-4 rounded-2xl border border-divisor bg-superficie p-5 sm:p-8">
        {consulta.etapa === 'vazia' && <p className="text-suave">Nenhuma empresa cadastrada. Preencha os dados para criar o cadastro.</p>}
        <fieldset disabled={salvando} className="min-w-0 space-y-4">
          <legend className="font-semibold text-marinho">Dados da empresa</legend>
          {campos.map(({ chave, rotulo, ...atributos }) => (
            <div key={chave}>
              <label htmlFor={`empresa-${chave}`} className="mb-2 block text-sm font-semibold">{rotulo}</label>
              <input
                {...atributos}
                id={`empresa-${chave}`}
                name={chave}
                required
                value={dados[chave]}
                aria-invalid={Boolean(erros[chave])}
                aria-describedby={erros[chave] ? `erro-empresa-${chave}` : undefined}
                ref={chave === 'cnpj' ? campoCnpj : undefined}
                onKeyDown={chave === 'cnpj' ? excluirAoLadoDoSeparador : undefined}
                onChange={(evento) => {
                  const { value, selectionStart, selectionEnd } = evento.currentTarget
                  if (chave === 'cnpj') {
                    editarCnpj(value, selectionStart, selectionEnd, evento.nativeEvent.inputType === 'deleteContentForward')
                  } else {
                    editarCampo(chave, value)
                  }
                }}
                className="w-full rounded-lg border border-controle bg-superficie px-3 py-2.5 aria-invalid:border-erro"
              />
              {erros[chave] && <p id={`erro-empresa-${chave}`} className="mt-2 text-sm text-erro">{erros[chave]}</p>}
            </div>
          ))}
          <div className="flex flex-wrap gap-3">
            <button type="submit" className="min-h-11 w-full rounded-lg bg-turquesa px-4 text-sm font-semibold text-marinho disabled:opacity-60 sm:w-auto">
              Salvar empresa
            </button>
            <button
              type="button"
              onClick={preencherPorCnpj}
              disabled={buscaCnpj.etapa === 'carregando'}
              className="min-h-11 w-full rounded-lg border border-controle bg-superficie px-4 text-sm font-semibold text-marinho disabled:opacity-60 sm:w-auto"
            >
              {buscaCnpj.etapa === 'carregando' ? 'Consultando CNPJ…' : 'Preencher via BrasilAPI'}
            </button>
          </div>
          {buscaCnpj.etapa === 'sucesso' && (
            <p className="text-sm text-suave">
              Dados obtidos: {buscaCnpj.dados.razao_social}
              {buscaCnpj.dados.municipio ? ` — ${buscaCnpj.dados.municipio}/${buscaCnpj.dados.uf}` : ''}
              {buscaCnpj.dados.cnae_principal ? ` (CNAE ${buscaCnpj.dados.cnae_principal})` : ''}.
            </p>
          )}
          {buscaCnpj.etapa === 'erro' && <p className="text-sm text-erro">{buscaCnpj.mensagem}</p>}
        </fieldset>
        <div role="status" className="text-sm text-acao">
          {salvando && 'Salvando empresa…'}
          {envio.etapa === 'sucesso' && 'Dados da empresa salvos com sucesso.'}
        </div>
        {envio.etapa === 'erro' && <p role="alert" className="text-sm text-erro">{envio.mensagem}</p>}
      </form>
      <ProdutosEmpresa estadoEmpresa={consulta.etapa} empresaId={dados.id} />
    </>
  )
}

export default function MinhaEmpresa() {
  const modo = import.meta.env.VITE_RADARLEAD_MODO || 'simulado'
  return (
    <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-8 sm:px-6 sm:py-12">
      <h1 className="text-3xl font-bold tracking-tight text-marinho sm:text-4xl">Minha empresa</h1>
      <p className="mt-3 text-sm text-suave">Modo demonstração — sem autenticação de usuários</p>
      {modo === 'http' ? <CadastroEmpresa /> : (
        <>
          <p className="mt-6 rounded-xl border border-divisor bg-superficie p-5 text-suave">
            O cadastro real exige a API do RadarLead. Ative o modo HTTP para consultar e salvar os dados da empresa.
          </p>
          <ProdutosEmpresa estadoEmpresa="simulado" />
        </>
      )}
    </main>
  )
}
