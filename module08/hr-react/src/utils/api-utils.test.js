import { afterEach, describe, expect, it, vi } from 'vitest';
import { ada } from '../test/fixtures.js';
import { employeeApi, request } from './api-utils.js';

afterEach(() => vi.unstubAllGlobals());
const json = (data, status = 200) => new Response(JSON.stringify(data), { status });

describe('HTTP boundary', () => {
  it('checks HTTP status and preserves a Flask error message', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(json({ message: 'Identity already exists' }, 409)));
    await expect(request('', { method: 'POST', body: ada })).rejects.toMatchObject({
      message: 'Identity already exists', status: 409,
    });
  });

  it('extracts nested FastAPI errors and field validation details', async () => {
    vi.stubGlobal('fetch', vi.fn()
      .mockResolvedValueOnce(json({ detail: { message: 'Employee missing' } }, 404))
      .mockResolvedValueOnce(json({ detail: [{ loc: ['body', 'salary'], msg: 'Must be positive' }] }, 422)));
    await expect(request()).rejects.toThrow('Employee missing');
    await expect(request()).rejects.toThrow('salary: Must be positive');
  });

  it('handles empty successful responses and rejects invalid JSON', async () => {
    vi.stubGlobal('fetch', vi.fn()
      .mockResolvedValueOnce(new Response(null, { status: 204 }))
      .mockResolvedValueOnce(new Response('<html>Oops</html>', { status: 502 }))
      .mockResolvedValueOnce(new Response('not-json')));
    await expect(request('', { method: 'DELETE' })).resolves.toBeNull();
    await expect(request()).rejects.toMatchObject({ status: 502 });
    await expect(request()).rejects.toThrow('invalid JSON');
  });

  it('encodes path components and sends JSON with the correct method', async () => {
    const fetch = vi.fn().mockResolvedValue(json({ status: 'ok' }));
    vi.stubGlobal('fetch', fetch);
    await employeeApi.update('one/two?three', { full_time: false });
    expect(fetch).toHaveBeenCalledWith('/hr/api/v1/employees/one%2Ftwo%3Fthree',
      expect.objectContaining({ method: 'PUT', body: '{"full_time":false}' }));
  });

  it('does not swallow caller cancellation', async () => {
    const controller = new AbortController();
    const abort = new DOMException('cancelled', 'AbortError');
    vi.stubGlobal('fetch', vi.fn().mockImplementation(async () => {
      controller.abort();
      throw abort;
    }));
    await expect(request('', { signal: controller.signal })).rejects.toBe(abort);
  });

  it('reports a deadline separately from network failure', async () => {
    const deadline = new AbortController();
    vi.spyOn(AbortSignal, 'timeout').mockReturnValue(deadline.signal);
    vi.stubGlobal('fetch', vi.fn().mockImplementation(async () => {
      deadline.abort();
      throw new DOMException('timeout', 'TimeoutError');
    }));
    await expect(request()).rejects.toThrow('timed out');
  });

  it('rejects malformed lists and normalizes valid records', async () => {
    vi.stubGlobal('fetch', vi.fn()
      .mockResolvedValueOnce(json({ status: 'ok' }))
      .mockResolvedValueOnce(json([ada])));
    await expect(employeeApi.list()).rejects.toThrow('invalid employee list');
    await expect(employeeApi.list()).resolves.toEqual([ada]);
  });

  it('reports a missing backend without exposing a raw fetch exception', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')));
    await expect(request()).rejects.toThrow('Cannot reach the HR service');
  });
});
