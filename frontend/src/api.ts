import type { Advice, Analysis, DataSourceHealthResponse, FundHistory, FundRow, Holding, Portfolio } from './types';

export function formatApiError(payload: unknown, status: number): string {
  if (typeof payload === 'string' && payload.trim()) return payload;
  if (payload && typeof payload === 'object' && 'detail' in payload) {
    const detail = (payload as { detail: unknown }).detail;
    if (typeof detail === 'string' && detail.trim()) return detail;
    if (Array.isArray(detail) && detail.length > 0) {
      const messages = detail
        .map((item) => {
          if (typeof item === 'string') return item;
          if (item && typeof item === 'object') {
            const rawMsg = String((item as { msg?: unknown }).msg || '输入格式有误').replace(/^Value error,\s*/i, '');
            const loc = Array.isArray((item as { loc?: unknown }).loc)
              ? (item as { loc: unknown[] }).loc.filter((part) => part !== 'body')
              : [];
            if (loc[0] === 'holdings' && typeof loc[1] === 'number') {
              return `第 ${loc[1] + 1} 行：${rawMsg}`;
            }
            return rawMsg;
          }
          return String(item);
        })
        .filter(Boolean);
      if (messages.length > 0) return messages.join('；');
    }
  }
  return `请求失败（${status}）`;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...init?.headers },
  });
  const contentType = response.headers.get('content-type') || '';
  const payload = contentType.includes('application/json') ? await response.json() : await response.text();
  if (!response.ok) throw new Error(formatApiError(payload, response.status));
  return payload as T;
}

export const api = {
  health: () => request<{ status: string; version: string }>('/api/health'),
  sourceHealth: () => request<DataSourceHealthResponse>('/api/data-sources'),
  portfolio: () => request<Portfolio>('/api/portfolio'),
  analysis: () => request<Analysis>('/api/analysis'),
  updatePortfolio: (holdings: Holding[]) => request<Portfolio>('/api/portfolio', { method: 'PUT', body: JSON.stringify({ holdings }) }),
  resetPortfolio: () => request<Portfolio>('/api/portfolio/reset', { method: 'POST' }),
  refresh: () => request<{ refresh_token: number }>('/api/data/refresh', { method: 'POST' }),
  fund: (code: string) => request<FundRow>(`/api/funds/${encodeURIComponent(code)}`),
  history: (code: string, days: number) => request<FundHistory>(`/api/funds/${encodeURIComponent(code)}/history?days=${days}`),
  advice: (code: string, apiKey: string, provider: string) => request<Advice>(`/api/funds/${encodeURIComponent(code)}/advice`, { method: 'POST', body: JSON.stringify({ api_key: apiKey, provider }) }),
};
