import { Info } from 'lucide-react';

import Select from '../ui/Select';
import { LoadingBlock } from '../ui/Spinner';

/**
 * Global model registry picker used by Settings.
 *
 * Native dropdowns keep the card compact even when a provider exposes hundreds
 * of models (for example OpenRouter). The parent persists the selection and
 * applies it to every new analysis until it is changed.
 */
export function ModelSelector({
  providers = [],
  provider,
  value,
  onProviderChange,
  onModelChange,
  isLoading = false,
  disabled = false,
}) {
  if (isLoading) return <LoadingBlock label="Loading model registry…" />;

  const activeProvider = providers.find((entry) => entry.id === provider) || providers[0] || null;
  const providerModels = activeProvider?.models || [];
  const selectableModels = providerModels.filter((model) => model.selectable);
  const unavailableCount = providerModels.length - selectableModels.length;
  const providerConfigured = Boolean(activeProvider?.configured);

  const providerOptions = providers.map((entry) => ({
    value: entry.id,
    label: `${entry.label}${entry.configured ? '' : ' - not configured'}`,
  }));

  const modelOptions = selectableModels.map((model) => ({
    value: model.id,
    label: `${model.label}${model.is_default ? ' (default)' : ''}`,
  }));

  const placeholder = !activeProvider
    ? 'Choose a provider first'
    : !providerConfigured
      ? 'Configure the provider first'
      : selectableModels.length === 0
        ? 'No selectable models'
        : 'Choose a model';

  return (
    <div className="min-w-0 space-y-3">
      <Select
        label="Provider"
        options={providerOptions}
        value={activeProvider?.id || ''}
        placeholder={providers.length ? 'Choose a provider' : 'No providers'}
        onChange={(event) => onProviderChange?.(event.target.value)}
        disabled={disabled || isLoading}
        hint="Global default provider for every new analysis."
      />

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

      {activeProvider?.models_error && (
        <p className="flex items-start gap-1.5 rounded-md border border-warning/30 bg-warning/5 p-2.5 text-xs text-warning">
          <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          <span>
            Could not load the live model list from this provider: {activeProvider.models_error}{' '}
            Showing configured models only.
          </span>
        </p>
      )}

      <Select
        label="Model"
        options={modelOptions}
        value={value || ''}
        placeholder={placeholder}
        onChange={(event) => onModelChange?.(event.target.value)}
        disabled={disabled || isLoading || !providerConfigured || selectableModels.length === 0}
        hint="Global default for every new analysis. Existing analyses keep the model they were created with."
      />

      {activeProvider && providerConfigured && unavailableCount > 0 && (
        <p className="text-xs text-muted">
          {unavailableCount} additional model(s) for {activeProvider.label} are not selectable because
          they are text-only or the provider key is missing.
        </p>
      )}

      {activeProvider && !providerConfigured && (
        <p className="text-xs text-muted">
          You can also add model ids to{' '}
          <span className="mono">{activeProvider.allowed_models_env || '*_ALLOWED_MODELS'}</span> in .env.
        </p>
      )}
    </div>
  );
}

export default ModelSelector;
