import { RefreshCw } from 'lucide-react';
import { useEffect, useMemo, useRef, useState } from 'react';

import DependencyChecklist from '../components/settings/DependencyChecklist';
import ModelSelector from '../components/settings/ModelSelector';
import AuthPanel from '../components/settings/AuthPanel';
import ProcessingDefaults from '../components/settings/ProcessingDefaults';
import QuotaPanel from '../components/settings/QuotaPanel';
import StoragePanel from '../components/settings/StoragePanel';
import ThemePanel from '../components/settings/ThemePanel';
import Alert from '../components/ui/Alert';
import Button from '../components/ui/Button';
import { Card, CardBody, CardHeader } from '../components/ui/Card';
import KeyValue from '../components/ui/KeyValue';
import PageHeader from '../components/ui/PageHeader';
import { PRODUCT_NAME } from '../constants';
import { usePageTitle } from '../hooks/usePageTitle';
import { useJobsQuery } from '../queries/jobs';
import { useModelsQuery, useQuotaQuery, useSystemStatusQuery, useUpdateGlobalModelSelectionMutation } from '../queries/system';
import { useNewAnalysisStore } from '../stores/newAnalysisStore';
import { describeApiError } from '../utils/errors';
import { formatDateTime } from '../utils/format';

/**
 * Settings is a *status* page: the pipeline configuration lives in `.env` by
 * design, so nothing here pretends to change server behaviour.
 */
export function SettingsPage() {
  usePageTitle('Settings');

  const statusQuery = useSystemStatusQuery();
  const modelsQuery = useModelsQuery();
  const quotaQuery = useQuotaQuery();
  const jobsQuery = useJobsQuery({ page: 1, pageSize: 1 });
  const [refreshing, setRefreshing] = useState(false);
  const uploadStatus = useNewAnalysisStore((state) => state.upload.status);
  const setSelectedProvider = useNewAnalysisStore((state) => state.setSelectedProvider);
  const setSelectedModel = useNewAnalysisStore((state) => state.setSelectedModel);

  const status = statusQuery.data;
  const providers = modelsQuery.data?.providers || [];
  const defaultProvider = modelsQuery.data?.default_provider || status?.ai_provider || '';
  const globalProvider = modelsQuery.data?.global_default_provider || defaultProvider;
  const globalModel =
    modelsQuery.data?.global_default_model ||
    modelsQuery.data?.default_model ||
    status?.default_model ||
    '';
  const recentJob = useMemo(() => jobsQuery.data?.items?.[0] || null, [jobsQuery.data]);

  const [draft, setDraft] = useState({ provider: '', model: '' });
  const [lastSaved, setLastSaved] = useState({ provider: '', model: '' });
  const [saveError, setSaveError] = useState(null);
  const [saved, setSaved] = useState(false);
  const draftInitialized = useRef(false);
  const updateGlobalMutation = useUpdateGlobalModelSelectionMutation();

  const effectiveProviderId = draft.provider || globalProvider;
  const effectiveProvider =
    providers.find((entry) => entry.id === effectiveProviderId) || null;
  const effectiveModel = draft.model || globalModel;

  useEffect(() => {
    if (!modelsQuery.data || draftInitialized.current) return;
    const next = { provider: globalProvider, model: globalModel };
    setDraft(next);
    setLastSaved(next);
    draftInitialized.current = true;
  }, [modelsQuery.data, globalProvider, globalModel]);

  const saveSelection = async (next) => {
    if (!next.provider || !next.model) return;
    setSaveError(null);
    setSaved(false);
    try {
      const data = await updateGlobalMutation.mutateAsync(next);
      const persisted = {
        provider: data.global_default_provider,
        model: data.global_default_model,
      };
      setLastSaved(persisted);
      setDraft(persisted);
      setSaved(true);
      // Keep New Analysis in sync when no upload/form is in flight.
      if (uploadStatus === 'idle') {
        setSelectedProvider(persisted.provider);
        setSelectedModel(persisted.model);
      }
    } catch (error) {
      setSaveError(describeApiError(error));
      setDraft(lastSaved);
    }
  };

  const handleProviderChange = (providerId) => {
    setDraft({ provider: providerId, model: '' });
    setSaved(false);
    setSaveError(null);
  };

  const handleModelChange = (modelId) => {
    void saveSelection({ provider: draft.provider, model: modelId });
  };

  const configuredProviderLabels = useMemo(
    () =>
      (status?.providers || [])
        .filter((provider) => provider.configured)
        .map((provider) => provider.label),
    [status],
  );

  const refreshAll = async () => {
    setRefreshing(true);
    await Promise.all([statusQuery.refetch(), modelsQuery.refetch(), quotaQuery.refetch()]);
    setRefreshing(false);
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title="Settings"
        description={`Runtime status for ${PRODUCT_NAME}. Pipeline limits and AI provider keys come from the backend environment file, so there is nothing to configure in the browser.`}
        actions={
          <Button variant="outline" icon={RefreshCw} isLoading={refreshing} onClick={refreshAll}>
            Re-check
          </Button>
        }
      />

      {statusQuery.isError && (
        <Alert variant="error" title="Backend unreachable">
          Start the API locally (<code className="mono">uvicorn app.main:app --port 8001</code>) or run{' '}
          <code className="mono">docker compose up</code>, then press Re-check.
        </Alert>
      )}

      <div className="grid gap-4 lg:grid-cols-2">
        <AuthPanel />
        <DependencyChecklist status={status} isLoading={statusQuery.isLoading} />

        <Card>
          <CardHeader title="Environment" description="Read from the backend configuration." />
          <CardBody>
            <KeyValue
              columns={1}
              items={[
                { label: 'Application', value: status?.app_name || PRODUCT_NAME },
                { label: 'Environment', value: status?.app_env || '—', mono: true },
                {
                  label: 'Global default provider',
                  value: effectiveProvider
                    ? `${effectiveProvider.label} (${effectiveProviderId})`
                    : effectiveProviderId || '—',
                },
                { label: 'Global default model', value: effectiveModel || '—', mono: true },
                {
                  label: 'Configured providers',
                  value: configuredProviderLabels.length
                    ? configuredProviderLabels.join(', ')
                    : 'none',
                },
                { label: 'Data directory', value: status?.data_dir || '—', mono: true },
                {
                  label: 'Worker',
                  value: status
                    ? `${status.worker?.worker_id || 'none'} · ${
                        status.worker?.alive ? 'alive' : 'not running'
                      }`
                    : '—',
                },
                {
                  label: 'Worker heartbeat',
                  value:
                    status?.worker?.heartbeat_age_seconds !== null &&
                    status?.worker?.heartbeat_age_seconds !== undefined
                      ? `${Math.round(status.worker.heartbeat_age_seconds)}s ago`
                      : '—',
                  mono: true,
                },
                {
                  label: 'Queued / active jobs',
                  value: status ? `${status.queued_jobs} / ${status.active_jobs}` : '—',
                  mono: true,
                },
                ...(status?.worker?.last_heartbeat_at
                  ? [{ label: 'Last heartbeat', value: formatDateTime(status.worker.last_heartbeat_at) }]
                  : []),
              ]}
            />
          </CardBody>
        </Card>

        <Card>
          <CardHeader
            title="Model registry"
            description="Global default provider and model for every new analysis. Persisted on the server, so it survives refreshes until you change it."
          />
          <CardBody className="space-y-3">
            <ModelSelector
              providers={providers}
              provider={draft.provider}
              value={draft.model}
              onProviderChange={handleProviderChange}
              onModelChange={handleModelChange}
              isLoading={modelsQuery.isLoading}
              disabled={updateGlobalMutation.isPending}
            />
            {saveError ? (
              <Alert variant="error" title={saveError.title}>
                {saveError.detail || 'The global default was not changed.'}
              </Alert>
            ) : (
              <p className="text-xs text-muted" aria-live="polite">
                {updateGlobalMutation.isPending
                  ? 'Saving global default…'
                  : saved
                    ? 'Saved globally. New analyses use this selection.'
                    : 'Choose a model to save it as the global default.'}
              </p>
            )}
          </CardBody>
        </Card>

        <QuotaPanel quota={quotaQuery.data} isLoading={quotaQuery.isLoading} />

        <ProcessingDefaults job={recentJob} isLoading={jobsQuery.isLoading} />

        <ThemePanel />
      </div>

      <StoragePanel />
    </div>
  );
}

export default SettingsPage;
