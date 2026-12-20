import { Component, type ErrorInfo, type ReactNode } from 'react'

interface Props {
  fallbackTitle?: string
  children: ReactNode
}

interface State {
  hasError: boolean
  message: string
}

export class SceneErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false, message: '' }

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, message: error.message || '3D rendering error' }
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    console.error('3D Scene ErrorBoundary caught:', error, info)
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="h-full w-full flex items-center justify-center bg-panel border border-critical/50 rounded-lg p-6 text-center">
          <div className="max-w-md space-y-2">
            <div className="text-sm font-semibold text-critical">
              {this.props.fallbackTitle ?? '3D Viewport Error'}
            </div>
            <p className="text-xs text-muted">{this.state.message}</p>
            <button
              onClick={() => this.setState({ hasError: false, message: '' })}
              className="px-3 py-1.5 rounded bg-charcoal border border-line text-xs text-ink hover:bg-line cursor-pointer"
            >
              Retry 3D Render
            </button>
          </div>
        </div>
      )
    }
    return this.props.children
  }
}
