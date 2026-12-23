import { cn } from '../../utils/cn';

/**
 * Accessible boolean toggle (switch) built on a native checkbox so it keeps
 * keyboard support and works without extra dependencies.
 */
export function Toggle({ label, description, checked, onChange, disabled = false, id }) {
  const checkboxId = id || `toggle-${Math.random().toString(36).slice(2, 10)}`;
  return (
    <div className="flex items-start justify-between gap-3 rounded-md border border-border bg-surface-2 p-3">
      <div className="min-w-0">
        <label htmlFor={checkboxId} className="block text-sm font-medium text-content">
          {label}
        </label>
        {description && <p className="mt-0.5 text-xs text-muted">{description}</p>}
      </div>
      <button
        id={checkboxId}
        type="button"
        role="switch"
        aria-checked={checked}
        aria-label={label}
        disabled={disabled}
        onClick={() => onChange(!checked)}
        className={cn(
          'relative inline-flex h-5 w-9 shrink-0 items-center rounded-full transition-colors',
          'focus:outline-none focus-visible:ring-2 focus-visible:ring-accent disabled:cursor-not-allowed disabled:opacity-50',
          checked ? 'bg-accent' : 'bg-border',
        )}
      >
        <span
          className={cn(
            'inline-block h-4 w-4 transform rounded-full bg-surface shadow transition-transform',
            checked ? 'translate-x-4' : 'translate-x-0.5',
          )}
        />
      </button>
    </div>
  );
}

export default Toggle;
