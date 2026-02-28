import { useState } from 'react';
import { WifiOff, ChevronDown, ChevronUp, CloudCog, RefreshCw } from 'lucide-react';
import { useApiStatus, clearFailedEndpoints, type FailedEndpoint } from '@/services/api-status';
import { useQueryClient } from '@tanstack/react-query';

const METHOD_COLORS: Record<string, string> = {
  GET: 'bg-green-100 text-green-700',
  POST: 'bg-blue-100 text-blue-700',
  PUT: 'bg-amber-100 text-amber-700',
  DELETE: 'bg-red-100 text-red-700',
};

const STATUS_LABELS: Record<number, string> = {
  400: 'Bad Request',
  401: 'Unauthorized',
  403: 'Forbidden',
  404: 'Not Found',
  405: 'Method Not Allowed',
  422: 'Validation Error',
  500: 'Server Error',
  502: 'Bad Gateway',
  503: 'Service Unavailable',
  504: 'Gateway Timeout',
};

function statusLabel(ep: FailedEndpoint): string {
  if (!ep.status) return 'Network Error';
  const label = `${ep.status} ${STATUS_LABELS[ep.status] ?? ''}`.trim();
  return ep.possibleColdStart ? `${label} (warming up)` : label;
}

export function ApiStatusBanner() {
  const { failedEndpoints, hasFailures, coldStartCount, genuineErrorCount } = useApiStatus();
  const [expanded, setExpanded] = useState(false);
  const queryClient = useQueryClient();

  if (!hasFailures) return null;

  const handleRetry = () => {
    clearFailedEndpoints();
    queryClient.invalidateQueries();
  };

  // Blue banner for cold starts only, amber for genuine errors (or mixed)
  const isColdStartOnly = genuineErrorCount === 0;
  const bannerBg = isColdStartOnly ? 'bg-blue-50 border-blue-200' : 'bg-amber-50 border-amber-200';
  const bannerText = isColdStartOnly ? 'text-blue-700' : 'text-amber-700';
  const bannerHover = isColdStartOnly ? 'hover:bg-blue-100/50' : 'hover:bg-amber-100/50';
  const Icon = isColdStartOnly ? CloudCog : WifiOff;

  // Build the summary message
  let summary: string;
  if (isColdStartOnly) {
    summary = `${coldStartCount} service${coldStartCount !== 1 ? 's' : ''} warming up — this usually takes a few seconds`;
  } else if (coldStartCount === 0) {
    summary = `${genuineErrorCount} API error${genuineErrorCount !== 1 ? 's' : ''}`;
  } else {
    summary = `${genuineErrorCount} API error${genuineErrorCount !== 1 ? 's' : ''}, ${coldStartCount} service${coldStartCount !== 1 ? 's' : ''} warming up`;
  }

  const tableBorder = isColdStartOnly ? 'border-blue-200' : 'border-amber-200';
  const tableHeadBg = isColdStartOnly ? 'bg-blue-50/60 text-blue-800' : 'bg-amber-50/60 text-amber-800';
  const tableDivider = isColdStartOnly ? 'divide-blue-100' : 'divide-amber-100';
  const statusColor = isColdStartOnly ? 'text-blue-600' : 'text-amber-600';

  return (
    <div className={`${bannerBg} border-b`}>
      {/* Summary row */}
      <div className="flex items-center justify-center gap-2 px-4 py-2">
        <button
          onClick={() => setExpanded(!expanded)}
          className={`flex-1 flex items-center justify-center gap-2 text-sm ${bannerText} ${bannerHover} transition-colors cursor-pointer rounded py-0.5`}
        >
          <Icon className="w-4 h-4 flex-shrink-0" />
          <span>{summary}</span>
          {expanded ? (
            <ChevronUp className="w-4 h-4 flex-shrink-0" />
          ) : (
            <ChevronDown className="w-4 h-4 flex-shrink-0" />
          )}
        </button>
        <button
          onClick={handleRetry}
          className={`flex items-center gap-1.5 px-3 py-1 rounded-md text-xs font-medium ${bannerText} ${bannerHover} border ${tableBorder} transition-colors`}
        >
          <RefreshCw className="w-3.5 h-3.5" />
          Retry
        </button>
      </div>

      {/* Expanded endpoint list */}
      {expanded && (
        <div className="px-4 pb-3">
          <div className="max-w-3xl mx-auto">
            <div className={`rounded-lg border ${tableBorder} bg-white overflow-hidden`}>
              <table className="w-full text-sm">
                <thead>
                  <tr className={`${tableHeadBg} text-xs uppercase tracking-wider`}>
                    <th className="px-3 py-2 text-left font-medium">Method</th>
                    <th className="px-3 py-2 text-left font-medium">Endpoint</th>
                    <th className="px-3 py-2 text-left font-medium">Status</th>
                  </tr>
                </thead>
                <tbody className={`divide-y ${tableDivider}`}>
                  {failedEndpoints.map((ep) => (
                    <tr key={`${ep.method} ${ep.path}`} className="text-gray-700">
                      <td className="px-3 py-1.5">
                        <span
                          className={`inline-block px-1.5 py-0.5 rounded text-[10px] font-bold uppercase ${METHOD_COLORS[ep.method] ?? 'bg-gray-100 text-gray-600'}`}
                        >
                          {ep.method}
                        </span>
                      </td>
                      <td className="px-3 py-1.5">
                        <code className="text-xs font-mono text-gray-800">{ep.path}</code>
                      </td>
                      <td className="px-3 py-1.5">
                        <span className={`text-xs font-medium ${ep.possibleColdStart ? 'text-blue-600' : statusColor}`}>
                          {statusLabel(ep)}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
