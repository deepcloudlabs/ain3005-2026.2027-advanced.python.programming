import { config } from '../config.js';
import { normalizeEmployee } from '../model/employee.js';

export class ApiError extends Error {
  constructor(message, status = 0) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

function errorMessage(payload, fallback) {
  if (typeof payload === 'string') return payload;
  if (Array.isArray(payload)) {
    return payload.map((item) => {
      const field = Array.isArray(item.loc) ? item.loc.filter((part) => part !== 'body').join('.') : '';
      return `${field ? field + ': ' : ''}${item.msg || 'Invalid value'}`;
    }).join('; ');
  }
  if (payload && typeof payload === 'object') {
    return errorMessage(payload.detail ?? payload.message, fallback);
  }
  return fallback;
}

export async function request(path = '', { method = 'GET', body, signal, timeout = 10000 } = {}) {
  const deadline = AbortSignal.timeout(timeout);
  const combinedSignal = signal ? AbortSignal.any([signal, deadline]) : deadline;
  let response;
  try {
    response = await fetch(`${config.apiBaseUrl}${path}`, {
      method, signal: combinedSignal,
      headers: { Accept: 'application/json', ...(body === undefined ? {} : { 'Content-Type': 'application/json' }) },
      ...(body === undefined ? {} : { body: JSON.stringify(body) }),
    });
    const text = await response.text();
    let payload = null;
    if (text) {
      try {
        payload = JSON.parse(text);
      } catch {
        throw new ApiError(response.ok ? 'The API returned invalid JSON.' : `Request failed (HTTP ${response.status}).`, response.status);
      }
    }
    if (!response.ok) {
      throw new ApiError(errorMessage(payload, `Request failed (HTTP ${response.status}).`), response.status);
    }
    return payload;
  } catch (error) {
    if (signal?.aborted) throw error;
    if (deadline.aborted) throw new ApiError('The request timed out. Please try again.');
    if (error instanceof ApiError) throw error;
    throw new ApiError('Cannot reach the HR service. Check that the API is running.');
  }
}

const employeePath = (identity) => `/${encodeURIComponent(identity)}`;

export const employeeApi = {
  async list(signal) {
    const value = await request('', { signal });
    if (!Array.isArray(value)) throw new ApiError('The API returned an invalid employee list.');
    return value.map(normalizeEmployee);
  },
  async find(identity, signal) {
    const value = await request(employeePath(identity), { signal });
    if (value === null) throw new ApiError('Employee not found.', 404);
    return normalizeEmployee(value);
  },
  hire(employee, signal) {
    return request('', { method: 'POST', body: employee, signal });
  },
  update(identity, employee, signal) {
    return request(employeePath(identity), { method: 'PUT', body: employee, signal });
  },
  fire(identity, signal) {
    return request(employeePath(identity), { method: 'DELETE', signal });
  },
};
