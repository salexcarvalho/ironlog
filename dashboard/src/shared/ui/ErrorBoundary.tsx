/** Global error boundary (S6): catches rendering errors gracefully. */
import { Component, ErrorInfo, ReactNode } from 'react'

interface Props {
  children: ReactNode
  fallback?: ReactNode
}

interface State {
  hasError: boolean
  error: Error | null
}

export class ErrorBoundary extends Component<Props, State> {
  constructor(props: Props) {
    super(props)
    this.state = { hasError: false, error: null }
  }

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error }
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    // Log to monitoring in production
    console.error('[ErrorBoundary]', error, info.componentStack)
  }

  render() {
    if (this.state.hasError) {
      return (
        this.props.fallback ?? (
          <div className="bg-red-900/20 border border-red-800 rounded-xl p-6 m-4">
            <h3 className="text-lg font-semibold text-red-300 mb-2">Algo deu errado</h3>
            <p className="text-sm text-red-400 mb-4">
              Ocorreu um erro inesperado. Tente recarregar a página.
            </p>
            <details className="text-xs text-red-500 font-mono">
              <summary>Detalhes técnicos</summary>
              <pre className="mt-2 whitespace-pre-wrap">{this.state.error?.message}</pre>
            </details>
            <button
              onClick={() => window.location.reload()}
              className="mt-4 px-4 py-2 bg-red-900/40 text-red-300 rounded-md text-sm hover:bg-red-900/60"
            >
              Recarregar página
            </button>
          </div>
        )
      )
    }

    return this.props.children
  }
}
