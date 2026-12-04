import { useEffect, useState } from 'react'

// As páginas com parâmetros remontam a consulta quando o identificador muda.
export default function useConsultaApi(carregar, parametro) {
  const [tentativa, setTentativa] = useState(0)
  const [consulta, setConsulta] = useState({ etapa: 'carregando' })

  useEffect(() => {
    const controle = new AbortController()
    carregar(controle.signal, parametro).then((dados) => {
      if (!controle.signal.aborted) setConsulta({ etapa: 'pronta', dados })
    }, (erro) => {
      if (!controle.signal.aborted) setConsulta({ etapa: 'erro', mensagem: erro.message })
    })
    return () => controle.abort()
  }, [carregar, parametro, tentativa])

  function tentarNovamente() {
    setConsulta({ etapa: 'carregando' })
    setTentativa((atual) => atual + 1)
  }

  return { ...consulta, tentarNovamente }
}
