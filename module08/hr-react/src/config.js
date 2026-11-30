export const config = Object.freeze({
  apiBaseUrl: (import.meta.env.VITE_API_BASE_URL || '/hr/api/v1/employees').replace(/\/$/, ''),
  socketUrl: import.meta.env.VITE_SOCKET_URL || undefined,
  realtimeEnabled: import.meta.env.VITE_REALTIME_ENABLED !== 'false',
});
