import { useRef, useState } from 'react'
import FormularioPerfil from '../components/FormularioPerfil.jsx'
import ListaResultados from '../components/ListaResultados.jsx'
import { obterServicoProspeccao } from '../services/prospeccao.js'

export default function PerfilProspeccao({ perfilInicial }) {
  const [busca, setBusca] = useState({ etapa: 'inicial', leads: [] })
  const [nomeDemo, setNomeDemo] = useState('')
  const [cnpjDemo, setCnpjDemo] = useState('')
  const executando = useRef(false)
  const { modo, buscarEmpresas } = obterServicoProspeccao()

  async function buscar(perfil) {
    if (executando.current) return
    executando.current = true
    setBusca({ etapa: 'carregando', leads: [] })

    try {
      const resposta = await buscarEmpresas(perfil)
      const leads = Array.isArray(resposta)
        ? resposta
        : resposta?.leads

      if (!Array.isArray(leads)) {
        throw new Error('A API n?o retornou uma lista v?lida.')
      }

      if (modo === 'http' && Number.isInteger(resposta?.id)) {
        try {
          localStorage.setItem(
            `radarlead:demo:${resposta.id}`,
            JSON.stringify({
              nome: nomeDemo.trim(),
              cnpj: cnpjDemo.trim()
            })
          )
        } catch {
          // Identifica??o de demonstra??o ? opcional.
        }
      }

      setBusca({
        etapa: 'concluida',
        leads: leads.filter(Boolean)
      })
    } catch (erro) {
      console.error('[RadarLead] Falha na busca:', erro)
      setBusca({
        etapa: 'erro',
        leads: [],
        mensagem: String(erro?.message || 'Erro desconhecido')
      })
    } finally {
      executando.current = false
    }
  }

  return (
    <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-8 sm:px-6">
      <h1 className="text-3xl font-bold text-marinho">
        Perfil de Prospecção
      </h1>

      <p className="mt-3 text-sm text-suave">
        Busca de empresas por atividade econômica, porte e município.
        Não utiliza geolocalização.
      </p>

      <section className="mt-6 rounded-xl border border-divisor bg-superficie p-5">
        <h2 className="font-semibold text-marinho">
          Empresa fictícia para apresentação
        </h2>
        <p className="mt-1 text-sm text-suave">
          Opcional. Não exige CNPJ válido.
        </p>

        <div className="mt-4 grid gap-4 sm:grid-cols-2">
          <label className="text-sm">
            Nome fictício
            <input
              className="mt-2 w-full rounded-lg border border-controle p-3"
              value={nomeDemo}
              onChange={e => setNomeDemo(e.target.value)}
              placeholder="Frutaria Teste"
            />
          </label>

          <label className="text-sm">
            CNPJ fictício
            <input
              className="mt-2 w-full rounded-lg border border-controle p-3"
              value={cnpjDemo}
              onChange={e => setCnpjDemo(e.target.value)}
              placeholder="00.000.000/0000-00"
            />
          </label>
        </div>
      </section>

      <FormularioPerfil
        perfilInicial={perfilInicial}
        modo={modo}
        associacao={null}
        onBuscar={buscar}
        buscando={busca.etapa === 'carregando'}
        onAlterar={() => setBusca({ etapa: 'inicial', leads: [] })}
      />

      {busca.etapa === 'carregando' && (
        <p role="status" className="mt-5 rounded-lg bg-acao-suave p-4">
          Buscando empresas...
        </p>
      )}

      {busca.etapa === 'erro' && (
        <div role="alert" className="mt-5 rounded-lg border border-erro p-4 text-erro">
          <strong>N?o foi poss?vel concluir a busca.</strong>
          <p className="mt-2">{busca.mensagem}</p>
        </div>
      )}

      {busca.etapa === 'concluida' && (
        <section className="mt-8 border-t border-divisor pt-6">
          <h2 className="text-2xl font-semibold text-marinho">
            Resultados da busca
          </h2>

          <p className="mt-2 text-sm text-suave">
            {busca.leads.length} empresas recomendadas.
            A pontuação mede compatibilidade, não chance de conversão.
          </p>

          <ListaResultados resultados={busca.leads} />
        </section>
      )}
    </main>
  )
}
