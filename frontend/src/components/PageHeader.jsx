export function PageHeader({ title, subtitle, action }) {
  return (
    <header className="flex items-end justify-between px-8 pt-8 pb-6">
      <div>
        <h1 className="text-[22px] font-semibold text-ink leading-tight">{title}</h1>
        {subtitle && (
          <p className="text-[13px] text-ink-muted mt-1">{subtitle}</p>
        )}
      </div>
      {action}
    </header>
  )
}
