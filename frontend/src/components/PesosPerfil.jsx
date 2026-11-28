import { useState } from 'react'
import { criterios, totalizarPesos } from '../utils/perfilProspeccao.js'

const configuracoes = [
  {
    id: 'padrao',
    nome: 'Padrão',
    descricao: 'Prioriza a atividade econômica, com porte e município-alvo como critérios complementares.',
    pesos: Object.fromEntries(criterios.map(({ chave, inicial }) => [chave, inicial])),
  },
  {
    id: 'porte',
    nome: 'Priorizar porte',
    descricao: 'Dá maior importância ao porte empresarial desejado.',
    pesos: { peso_cnae: '25', peso_porte: '50', peso_localizacao: '25' },
  },
  {
    id: 'municipio',
    nome: 'Priorizar município-alvo',
    descricao: 'Dá maior importância às empresas do município-alvo selecionado.',
    pesos: { peso_cnae: '25', peso_porte: '25', peso_localizacao: '50' },
  },
]

export default function PesosPerfil({ pesos, erros, atributosCampo, estiloCampo, renderizarErro, onEditar, onEscolher, iniciarAvancado = false }) {
  const [avancado, setAvancado] = useState(iniciarAvancado)
  const total = totalizarPesos(pesos)
  const ativa = configuracoes.find((configuracao) =>
    criterios.every(({ chave }) => Number(pesos[chave]) === Number(configuracao.pesos[chave])))
  const invalida = total !== 100

  return (
    <fieldset className="min-w-0 space-y-3">
      <legend className="font-semibold text-marinho">Pesos dos critérios</legend>
      <p className="text-sm text-suave">
        Os pesos influenciam a pontuação das empresas elegíveis. O município-alvo é uma característica desejada
        nas empresas. A origem e o raio definem o recorte geográfico. A probabilidade de conversão é uma medida
        diferente da pontuação.
      </p>
      <button id="modo-pesos" type="button" aria-expanded={avancado} aria-controls="pesos-avancados"
        aria-describedby={!avancado && invalida ? 'pesos-invalidos' : undefined}
        className="min-h-11 rounded-lg border border-controle px-3 text-sm font-semibold text-acao"
        onClick={() => setAvancado(!avancado)}>
        {avancado ? 'Voltar ao modo simples' : 'Modo avançado'}
      </button>
      {!avancado && (
        <>
          {!ativa && <p className="text-sm font-semibold">Configuração personalizada</p>}
          {invalida && (
            <p id="pesos-invalidos" role="alert" className="text-sm text-erro">
              Pesos inválidos. Corrija os valores no modo avançado ou escolha uma configuração predefinida.
            </p>
          )}
          <fieldset className="grid min-w-0 gap-3 sm:grid-cols-3">
            <legend className="mb-2 text-sm font-medium">Configurações predefinidas</legend>
            {configuracoes.map(({ id, nome, descricao, pesos: valores }) => (
              <label key={id} className="flex min-w-0 cursor-pointer items-start gap-2 rounded-lg border border-controle p-3">
                <input type="radio" name="configuracao-pesos" value={id} checked={ativa?.id === id}
                  aria-labelledby={`pesos-${id}-nome`}
                  aria-describedby={`pesos-${id}-descricao pesos-${id}-valores`}
                  className="mt-1 shrink-0" onChange={() => onEscolher(valores)} />
                <span className="min-w-0 space-y-1 text-sm">
                  <span id={`pesos-${id}-nome`} className="block font-semibold">{nome}</span>
                  {ativa?.id === id && <span aria-hidden="true" className="block font-semibold text-acao">Selecionada</span>}
                  <span id={`pesos-${id}-descricao`} className="block text-suave">{descricao}</span>
                  <span id={`pesos-${id}-valores`} className="block">
                    {criterios.map(({ chave, rotulo }) => `${rotulo} ${valores[chave]}`).join(' · ')}
                  </span>
                </span>
              </label>
            ))}
          </fieldset>
        </>
      )}
      <div id="pesos-avancados" hidden={!avancado} className="space-y-3">
        {avancado && (
          <>
            <div className="grid gap-4 sm:grid-cols-3">
              {criterios.map(({ chave, rotulo }) => (
                <div key={chave}>
                  <label htmlFor={chave} className="mb-2 block text-sm font-medium">{rotulo}</label>
                  <input {...atributosCampo(chave, erros.totalPesos && 'totalPesos-erro')}
                    name={chave} type="number" min="0" max="100" step="1" required value={pesos[chave]}
                    onChange={(evento) => onEditar(chave, evento.target.value)} className={estiloCampo} />
                  {renderizarErro(chave)}
                </div>
              ))}
            </div>
            <output htmlFor={criterios.map(({ chave }) => chave).join(' ')}
              className="block rounded-lg bg-fundo px-4 py-2.5 text-sm font-semibold text-texto">
              Total dos pesos: {total ?? 'indisponível'} de 100
            </output>
            {renderizarErro('totalPesos')}
          </>
        )}
      </div>
    </fieldset>
  )
}
