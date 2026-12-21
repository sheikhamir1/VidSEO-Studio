import { AudioLines, Info } from 'lucide-react';

import { cn } from '../../utils/cn';
import Badge from '../ui/Badge';
import { LoadingBlock } from '../ui/Spinner';

/**
 * Provider + model picker driven by the backend model registry.
 *
 * Every provider declared in the backend env is listed with its configured
 * state. Models that cannot accept audio, or whose provider key is missing,
 * are shown as unavailable rather than silently offered.
 */
export function ModelSelector({
  providers = [],
  provider,
  value,
  onProviderChange,
  onModelChange,
  defaultProvider,
  isLoading = false,
  disabled = false,
}) {
  if (isLoading) return <LoadingBlock label="Loading model registry…" />;

  const activeProvider =
    providers.find((entry) => entry.id === provider) ||
    providers.find((entry) => entry.id === defaultProvider) ||
    providers[0] ||
    null;
  const providerModels = activeProvider?.models || [];
  const selectableModels = providerModels.filter((model) => model.selectable);
  const unavailableModels = providerModels.filter((model) => !model.selectable);

  return (
    <div className="min-w-0 space-y-3">
      <div>
        <p className="mb-1.5 text-xs font-medium uppercase tracking-wide text-muted">Provider</p>
        <div className="flex flex-wrap gap-2">
          {providers.map((entry) => {
            const selected = entry.id === activeProvider?.id;
            return (
              <button
                key={entry.id}
                type="button"
                disabled={disabled}
                onClick={() => onProviderChange?.(entry.id)}
                aria-pressed={selected}
                className={cn(
                  'flex items-center gap-1.5 rounded-md border px-2.5 py-1.5 text-sm transition-colors disabled:cursor-not-allowed disabled:opacity-60',
                  selected ? 'border-accent bg-accent/8 font-medium' : 'border-border hover:bg-surface-2',
                )}
              >
                <span>{entry.label}</span>
                {entry.is_active && <Badge variant="accent">default</Badge>}
                {!entry.configured && <Badge variant="warning">not configured</Badge>}
              </button>
            );
          })}
        </div>
      </div>

      {activeProvider && !activeProvider.configured && (
        <p className="flex items-start gap-1.5 rounded-md border border-warning/30 bg-warning/5 p-2.5 text-xs text-warning">
          <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          <span>
            {activeProvider.id === 'openai-compatible'
              ? 'Set OPENAI_COMPATIBLE_BASE_URL in .env (and OPENAI_COMPATIBLE_API_KEY only if your endpoint needs one), then restart the backend.'
              : `Set ${activeProvider.api_key_env || 'the provider API key'} in .env, then restart the backend to use this provider.`}
          </span>
        </p>
      )}

      {activeProvider && (
        <div className="space-y-2">
          <p className="text-xs font-medium uppercase tracking-wide text-muted">Models</p>
          {activeProvider.models_error && (
            <p className="flex items-start gap-1.5 rounded-md border border-warning/30 bg-warning/5 p-2.5 text-xs text-warning">
              <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              <span>
                Could not load the live model list from this provider: {activeProvider.models_error}{' '}
                Showing configured models only.
              </span>
            </p>
          )}
          {providerModels.length === 0 && (
            <p className="text-xs text-muted">
              {activeProvider.configured
                ? 'The provider returned no models.'
                : 'This provider is not configured, so its model list cannot be loaded.'}{' '}
              You can also add model ids to{' '}
              <span className="mono">{activeProvider.allowed_models_env || '*_ALLOWED_MODELS'}</span>{' '}
              in .env.
            </p>
          )}
          <div className="grid gap-2 sm:grid-cols-2">
            {[...selectableModels, ...unavailableModels].map((model) => {
              const selected = model.id === value && activeProvider.id === provider;
              const isSelectable = Boolean(model.selectable);
              return (
                <button
                  key={`${activeProvider.id}:${model.id}`}
                  type="button"
                  disabled={disabled || !isSelectable}
                  onClick={() => onModelChange?.(model.id)}
                  className={cn(
                    'min-w-0 rounded-md border p-3 text-left transition-colors disabled:cursor-not-allowed disabled:opacity-60',
                    selected ? 'border-accent bg-accent/8' : 'border-border hover:bg-surface-2',
                  )}
                  aria-pressed={selected}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="truncate text-sm font-medium">{model.label}</span>
                    <div className="flex shrink-0 items-center gap-1">
                      {model.is_default && <Badge variant="accent">default</Badge>}
                      {model.discovered && <Badge variant="info">from provider</Badge>}
                      {!model.supports_audio && <Badge variant="warning">text only</Badge>}
                      {model.supports_audio && !model.provider_configured && (
                        <Badge variant="warning">needs key</Badge>
                      )}
                      {!model.capability_known && !model.discovered && (
                        <Badge variant="warning">unverified</Badge>
                      )}
                      {!model.is_configured && <Badge variant="warning">not enabled</Badge>}
                    </div>
                  </div>
                  <p className="mono mt-1 truncate text-xs text-muted">{model.id}</p>
                  <p className="mt-1 flex items-center gap-1.5 text-xs text-muted">
                    <AudioLines className="h-3 w-3 shrink-0" aria-hidden="true" />
                    {model.discovered && !model.capability_known
                      ? 'listed by provider · audio support not verified'
                      : model.supports_audio
                        ? 'audio input supported'
                        : 'audio input not supported'}
                    {model.supports_structured_output ? ' · structured output' : ''}
                  </p>
                  {model.notes && <p className="mt-1 text-xs text-muted">{model.notes}</p>}
                </button>
              );
            })}
          </div>

          {unavailableModels.length > 0 && (
            <p className="flex items-start gap-1.5 text-xs text-muted">
              <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              {unavailableModels.length} model(s) for {activeProvider.label} cannot be selected: this
              pipeline requires audio input and a configured provider key/endpoint.
            </p>
          )}
        </div>
      )}

      {defaultProvider && activeProvider && activeProvider.id !== defaultProvider && (
        <p className="text-xs text-muted">
          Default provider is{' '}
          <span className="mono">
            {providers.find((entry) => entry.id === defaultProvider)?.label || defaultProvider}
          </span>{' '}
          (from AI_PROVIDER in .env).
        </p>
      )}
    </div>
  );
}

export default ModelSelector;
