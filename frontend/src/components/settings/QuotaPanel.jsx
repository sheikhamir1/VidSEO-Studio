import { Gauge, Info } from 'lucide-react';

import { formatNumber } from '../../utils/format';
import { Card, CardBody, CardHeader } from '../ui/Card';
import StatCard from '../ui/StatCard';
import { LoadingBlock } from '../ui/Spinner';

/**
 * Actual application-tracked usage: requests and tokens this app has already
 * spent today. There are no quota/limit values here - pacing is configured
 * separately and only slows the worker down.
 */
export function QuotaPanel({ quota, isLoading }) {
  if (isLoading) return <LoadingBlock label="Loading usage…" />;
  if (!quota) return null;

  return (
    <Card>
      <CardHeader
        icon={Gauge}
        title="API usage (tracked locally)"
        description="Requests and tokens this application has actually sent to the AI provider today."
      />
      <CardBody className="space-y-4">
        <div className="grid gap-3 sm:grid-cols-2">
          <StatCard label="Requests today" value={formatNumber(quota.requests_today)} />
          <StatCard label="Tokens today" value={formatNumber(quota.tokens_today)} />
          <StatCard label="Requests / minute" value={formatNumber(quota.rolling_minute_requests)} />
          <StatCard label="Tokens / minute" value={formatNumber(quota.rolling_minute_tokens)} />
        </div>

        <div className="space-y-1.5 text-xs text-muted">
          <p className="flex items-start gap-1.5">
            <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            <span>
              One AI request at a time; minimum interval {quota.min_interval_seconds}s. Pacing slows
              processing down, it never fails a job.
            </span>
          </p>
          {quota.estimated_next_request_tokens != null && (
            <p>
              Estimated next Map request: about{' '}
              {formatNumber(quota.estimated_next_request_tokens)} input tokens (estimate, not usage).
            </p>
          )}
        </div>
      </CardBody>
    </Card>
  );
}

export default QuotaPanel;
