/**
 * Central API & WebSocket URL resolver.
 * - On Vercel: set VITE_API_URL=https://your-service.onrender.com
 * - Locally: leave VITE_API_URL unset to use localhost:8000 / Vite proxy
 */
const rawApiUrl = (import.meta.env.VITE_API_URL || '').replace(/\/+$/, '');

export const API_BASE_URL = rawApiUrl;

export function apiUrl(path) {
  return `${API_BASE_URL}${path}`;
}

export function getWsUrl(path) {
  if (rawApiUrl) {
    const wsBase = rawApiUrl.replace(/^http/i, 'ws');
    return `${wsBase}${path}`;
  }
  const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  const host = window.location.hostname || 'localhost';
  const port = window.location.port === '3000' || window.location.port === '8000'
    ? ':8000'
    : window.location.port
    ? `:${window.location.port}`
    : '';
  return `${proto}//${host}${port}${path}`;
}
