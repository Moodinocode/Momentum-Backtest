export function Card({ title, action, children, className = '' }) {
  return (
    <div
      className={
        'rounded-[12px] bg-surface border border-border shadow-[0_1px_2px_rgba(15,23,42,0.04)] ' +
        className
      }
    >
      {(title || action) && (
        <div className="flex items-center justify-between px-5 pt-4 pb-2">
          {title && <h2 className="text-[15px] font-semibold text-ink">{title}</h2>}
          {action}
        </div>
      )}
      <div className="px-5 pb-5">{children}</div>
    </div>
  )
}
