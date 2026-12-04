export default function EstadoConsulta({ consulta, carregando, rotulo = 'Tentar novamente' }) {
  if (consulta.etapa === 'carregando') return <p role="status" className="mt-4 text-suave">{carregando}</p>
  if (consulta.etapa !== 'erro') return null

  return (
    <div className="mt-4 rounded-xl border border-divisor bg-superficie p-4">
      <p role="alert" className="text-erro">{consulta.mensagem}</p>
      <button type="button" onClick={consulta.tentarNovamente}
        className="mt-2 min-h-11 font-semibold text-acao underline">{rotulo}</button>
    </div>
  )
}
