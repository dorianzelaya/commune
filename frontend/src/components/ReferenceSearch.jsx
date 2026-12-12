export default function ReferenceSearch({ value, onChange, label, maxLength }) {
  return (
    <div className="learn-find">
      <div className="learn-search">
        <span className="learn-search-glass" aria-hidden="true">
          <svg viewBox="0 0 24 24" width="17" height="17" fill="none"
               stroke="currentColor" strokeWidth="1.8"
               strokeLinecap="round" strokeLinejoin="round">
            <circle cx="11" cy="11" r="7" />
            <line x1="16.5" y1="16.5" x2="21" y2="21" />
          </svg>
        </span>
        <input className="parable-search learn-search-input" type="search"
               value={value} onChange={e => onChange(e.target.value)}
               placeholder={label} aria-label={label} maxLength={maxLength}
               autoComplete="off" autoCorrect="off" spellCheck={false} />
      </div>
    </div>
  )
}
