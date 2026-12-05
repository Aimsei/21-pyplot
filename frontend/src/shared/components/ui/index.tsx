import type { ReactNode } from 'react'

export function Card({ title, children, className = '' }: { title?: string; children: ReactNode; className?: string }) {
  return (
    <div className={`card ${className}`}>
      {title && <h3 style={{ marginTop: 0 }}>{title}</h3>}
      {children}
    </div>
  )
}

export function Badge({ children, variant = 'info' }: { children: ReactNode; variant?: 'info' | 'success' | 'warning' | 'danger' }) {
  return <span className={`badge badge-${variant}`}>{children}</span>
}

export function Alert({ children, variant = 'info' }: { children: ReactNode; variant?: 'info' | 'error' }) {
  return <div className={`alert alert-${variant}`}>{children}</div>
}

export function Spinner() {
  return <div className="spinner" role="status" aria-label="Chargement" />
}

export function Button({
  children,
  onClick,
  disabled = false,
  variant = 'default',
  type = 'button',
}: {
  children: ReactNode
  onClick?: () => void
  disabled?: boolean
  variant?: 'default' | 'primary'
  type?: 'button' | 'submit'
}) {
  return (
    <button type={type} className={`btn ${variant === 'primary' ? 'btn-primary' : ''}`} onClick={onClick} disabled={disabled}>
      {children}
    </button>
  )
}
