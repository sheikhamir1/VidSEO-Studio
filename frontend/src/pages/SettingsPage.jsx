import { RefreshCw } from 'lucide-react';
import { useEffect, useMemo, useState } from 'react';

import DependencyChecklist from '../components/settings/DependencyChecklist';
import ModelSelector from '../components/settings/ModelSelector';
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
import { useModelsQuery, useQuotaQuery, useSystemStatusQuery } from '../queries/system';
import { useNewAnalysisStore } from '../stores/newAnalysisStore';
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
  const selectedProvider = useNewAnalysisStore((state) => state.selectedProvider);
  const setSelectedProvider = useNewAnalysisStore((state) => state.setSelectedProvider);
  const selectedModel = useNewAnalysisStore((state) => state.selectedModel);
  const setSelectedModel = useNewAnalysisStore((state) => state.setSelectedModel);

  const status = statusQuery.data;
  const providers = modelsQuery.data?.providers || [];
  const defaultProvider = modelsQuery.data?.default_provider || status?.ai_provider || '';
  const recentJob = useMemo(() => jobsQuery.data?.items?.[0] || null, [jobsQuery.data]);

  useEffect(() => {
    if (!modelsQuery.data || selectedProvider) return;
    const catalog = modelsQuery.data.providers || [];
    const preferredDefault = modelsQuery.data.default_provider || status?.ai_provider || 'gemini';
    const fallback =
      catalog.find((entry) => entry.id === preferredDefault && entry.configured) ||
      catalog.find((entry) => entry.configured) ||
      catalog.find((entry) => entry.id === preferredDefault) ||
      preferredDefault;
    setSelectedProvider(fallback);
  }, [modelsQuery.data, status?.ai_provider, selectedProvider, setSelectedProvider]);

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
                  label: 'Default provider',
                  value: status?.ai_provider_label
                    ? `${status.ai_provider_label} (${status.ai_provider})`
                    : status?.ai_provider || '—',
                },
                { label: 'Default model', value: status?.default_model || '—', mono: true },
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
            description="Pick the provider and model used for new analyses (stored per job, not globally)."
          />
          <CardBody>
            <ModelSelector
              providers={providers}
              provider={selectedProvider}
              value={selectedModel}
              defaultProvider={defaultProvider}
              onProviderChange={(providerId) => {
                setSelectedProvider(providerId);
                setSelectedModel('');
              }}
              onModelChange={setSelectedModel}
              isLoading={modelsQuery.isLoading}
            />
            <p className="mt-3 text-xs text-muted">
              Changing the selection here pre-fills the provider and model on the New Analysis page; existing
              analyses keep the model they were created with.
            </p>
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
