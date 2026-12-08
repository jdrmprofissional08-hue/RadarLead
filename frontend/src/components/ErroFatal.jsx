import { Component } from 'react'

export default class ErroFatal extends Component {
  constructor(props) {
    super(props)
    this.state = { erro: null }
  }

  static getDerivedStateFromError(erro) {
    return { erro }
  }

  componentDidCatch(erro, info) {
    console.error('[RadarLead] Erro de interface:', erro, info)
  }

  render() {
    if (!this.state.erro) return this.props.children

    return (
      <main style={{ maxWidth: 800, margin: '50px auto', padding: 24 }}>
        <h1>Erro na interface do RadarLead</h1>
        <p>A tela apresentou um problema, mas os dados n?o foram apagados.</p>

        <pre style={{ whiteSpace: 'pre-wrap', color: 'crimson' }}>
          {String(this.state.erro?.message || 'Erro desconhecido')}
        </pre>

        <button onClick={() => window.location.reload()}>
          Recarregar p?gina
        </button>
      </main>
    )
  }
}
