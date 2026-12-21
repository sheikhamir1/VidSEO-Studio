import { CheckCircle2, Copy, XCircle } from 'lucide-react';
import { Link } from 'react-router-dom';

import { ROUTES } from '../../constants';
import { cn } from '../../utils/cn';
import Button from '../ui/Button';
import { Card, CardBody, CardHeader } from '../ui/Card';
import { LoadingBlock } from '../ui/Spinner';

/**
 * Actionable setup checklist. Each failing row says exactly what to run, so a
 * fresh clone can be fixed without reading source code.
 */
const CHECKS = [
  {
    key: 'database',
    label: 'PostgreSQL reachable',
    fix: 'docker compose up -d postgres && alembic upgrade head',
  },
  {
    key: 'ffmpeg',
    label: 'FFmpeg installed',
    fix: 'sudo apt-get install -y ffmpeg   # or: brew install ffmpeg',
  },
  {
    key: 'ffprobe',
    label: 'FFprobe installed',
    fix: 'FFprobe ships with FFmpeg - reinstall FFmpeg if it is missing.',
  },
];

const PROVIDER_KEY_ENV = {
  gemini: 'GEMINI_API_KEY',
  openai: 'OPENAI_API_KEY',
  openrouter: 'OPENROUTER_API_KEY',
  nvidia: 'NVIDIA_API_KEY',
  'openai-compatible': 'OPENAI_COMPATIBLE_BASE_URL',
};

/** Provider rows are built from the backend status so every configured
 * provider appears dynamically - never a hardcoded Gemini-only row. */
function providerRows(status) {
  const providers = status?.providers;
  if (Array.isArray(providers) && providers.length) {
    return providers.map((provider) => {
      if (provider.id === 'mock') {
        return {
          key: `provider:${provider.id}`,
          label: 'AI provider (mock - deterministic offline mode)',
          ok: true,
          detail: null,
          fix: '',
        };
      }
      const keyEnv = provider.api_key_env || PROVIDER_KEY_ENV[provider.id] || 'AI_API_KEY';
      const isCompatible = provider.id === 'openai-compatible';
      const label = isCompatible
        ? `OpenAI-compatible endpoint ${provider.configured ? 'configured' : 'not configured'}`
        : `${provider.label} API key ${provider.configured ? 'configured' : 'missing'}`;
      const fix = isCompatible
        ? 'echo "OPENAI_COMPATIBLE_BASE_URL=http://localhost:1234/v1" >> .env   # then restart the backend'
        : `echo "${keyEnv}=your-key" >> .env   # then restart the backend`;
      return {
        key: `provider:${provider.id}`,
        label,
        ok: Boolean(provider.configured),
        detail: provider.configured
          ? null
          : isCompatible
            ? 'Set OPENAI_COMPATIBLE_BASE_URL in .env (API key only if needed) and restart the backend.'
            : `Set ${keyEnv} in .env and restart the backend.`,
        fix,
      };
    });
  }
  // Fallback for older backend payloads.
  const provider = status?.ai_provider || 'gemini';
  const keyEnv = PROVIDER_KEY_ENV[provider] || 'AI_API_KEY';
  const ok = Boolean(status?.ai_key_configured);
  return [
    {
      key: 'ai_key_configured',
      label: `${provider} API key ${ok ? 'configured' : 'missing'}`,
      ok,
      detail: ok ? null : `Set ${keyEnv} in .env and restart the backend.`,
      fix: `echo "${keyEnv}=your-key" >> .env   # then restart the backend`,
    },
  ];
}

export function DependencyChecklist({ status, isLoading }) {
  if (isLoading) return <LoadingBlock label="Checking dependencies…" />;

  const baseRows = CHECKS.map((check) => {
    const value = status?.[check.key];
    const ok = typeof value === 'object' ? Boolean(value?.ok) : Boolean(value);
    const detail = typeof value === 'object' ? value?.detail : null;
    return { ...check, ok, detail };
  });
  const rows = [...baseRows, ...providerRows(status)];

  return (
    <Card>
      <CardHeader
        title="Setup checklist"
        description="The pipeline needs FFmpeg, a reachable database and at least one configured AI provider."
        actions={
          <Link to={ROUTES.newAnalysis}>
            <Button variant="ghost" size="xs">
              Start an analysis
            </Button>
          </Link>
        }
      />
      <CardBody className="space-y-3">
        <ul className="space-y-2">
          {rows.map((row) => (
            <li
              key={row.key}
              className={cn(
                'rounded-md border p-3',
                row.ok ? 'border-border' : 'border-danger/40 bg-danger/5',
              )}
            >
              <div className="flex items-center gap-2">
                {row.ok ? (
                  <CheckCircle2 className="h-4 w-4 shrink-0 text-success" aria-hidden="true" />
                ) : (
                  <XCircle className="h-4 w-4 shrink-0 text-danger" aria-hidden="true" />
                )}
                <span className="text-sm font-medium">{row.label}</span>
              </div>
              {!row.ok && (
                <div className="mt-2 space-y-2">
                  {row.detail && <p className="text-xs text-danger">{row.detail}</p>}
                  {row.fix && (
                    <div className="flex items-center gap-2">
                      <code className="mono flex-1 overflow-x-auto rounded border border-border bg-surface-2 px-2 py-1 text-xs">
                        {row.fix}
                      </code>
                      <Button
                        variant="ghost"
                        size="xs"
                        icon={Copy}
                        onClick={() => navigator.clipboard?.writeText(row.fix)}
                      >
                        Copy
                      </Button>
                    </div>
                  )}
                </div>
              )}
            </li>
          ))}
        </ul>

        {status && (
          <p className="text-xs text-muted">
            {status.queued_jobs} queued · {status.active_jobs} active · worker{' '}
            {status.worker?.alive ? 'alive' : 'not running'}
            {status.worker?.heartbeat_age_seconds !== null &&
            status.worker?.heartbeat_age_seconds !== undefined
              ? ` (heartbeat ${Math.round(status.worker.heartbeat_age_seconds)}s ago)`
              : ''}
          </p>
        )}
      </CardBody>
    </Card>
  );
}

export default DependencyChecklist;
