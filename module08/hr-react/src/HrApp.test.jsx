import { StrictMode } from 'react';
import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import HrApp from './HrApp.jsx';
import HrProvider from './providers/hr-provider.jsx';
import { ada, deferred, grace, memoryApi, socketDouble } from './test/fixtures.js';

function renderApp(api = memoryApi(), options = {}) {
  const result = render(<HrProvider api={api} realtimeEnabled={false} {...options}><HrApp /></HrProvider>);
  return { ...result, api, user: userEvent.setup() };
}

describe('employee workflows', () => {
  it('loads the directory and supports searching and numeric sorting', async () => {
    const { user } = renderApp();
    expect(await screen.findByText(ada.fullname)).toBeVisible();
    await user.click(screen.getByRole('button', { name: /Salary/ }));
    const rows = within(screen.getByRole('table')).getAllByRole('row');
    expect(rows[1]).toHaveTextContent(grace.fullname);
    await user.type(screen.getByRole('searchbox'), 'IT');
    expect(screen.getByText(ada.fullname)).toBeVisible();
    expect(screen.queryByText(grace.fullname)).not.toBeInTheDocument();
  });

  it('finds an employee and updates with the canonical API payload', async () => {
    const { user, api } = renderApp();
    await screen.findByText(ada.fullname);
    await user.type(screen.getByLabelText('Identity number'), ada.identity);
    await user.click(screen.getByRole('button', { name: 'Find', exact: true }));
    await screen.findByRole('heading', { name: 'Edit employee' });
    expect(screen.getByLabelText('Full name')).toHaveValue(ada.fullname);
    expect(screen.getByLabelText('Identity number')).toHaveAttribute('readonly');
    expect(screen.getByLabelText('Birth year')).toHaveAttribute('readonly');
    await user.clear(screen.getByLabelText('Salary'));
    await user.type(screen.getByLabelText('Salary'), '120000.50');
    await user.click(screen.getByLabelText('Full-time employee'));
    await user.click(screen.getByRole('button', { name: 'Save changes' }));
    await screen.findByText('Employee updated.');
    const [, payload] = api.update.mock.calls[0];
    expect(payload).toMatchObject({ salary: 120000.5, full_time: false });
    expect(payload).not.toHaveProperty('identity');
    expect(payload).not.toHaveProperty('birth_year');
    expect(screen.getByText('120,000.5')).toBeVisible();
  });

  it('hires a new employee and refreshes the list after a status-only response', async () => {
    const { user, api } = renderApp(memoryApi([]));
    await screen.findByText('No employees to show');
    await user.type(screen.getByLabelText('Identity number'), ada.identity);
    await user.type(screen.getByLabelText('Full name'), ada.fullname);
    await user.type(screen.getByLabelText('IBAN'), ada.iban);
    await user.click(screen.getByRole('button', { name: 'Hire employee' }));
    await screen.findByText('Employee hired.');
    expect(screen.getByText(ada.fullname)).toBeVisible();
    expect(api.hire.mock.calls[0][0]).toMatchObject({
      identity: ada.identity, salary: 25000, birth_year: 2000, full_time: true,
    });
    expect(screen.getByRole('button', { name: 'Save changes' })).toBeEnabled();
  });

  it('requires confirmation and deletes a row without changing a different edited employee', async () => {
    const { user, api } = renderApp();
    await screen.findByText(ada.fullname);
    await user.click(screen.getByRole('button', { name: `Edit ${ada.fullname}` }));
    await user.click(screen.getByRole('button', { name: `Fire ${grace.fullname}` }));
    expect(api.fire).not.toHaveBeenCalled();
    expect(screen.getByLabelText('Full name')).toHaveValue(ada.fullname);
    const dialog = screen.getByRole('dialog');
    await user.click(within(dialog).getByRole('button', { name: 'Cancel' }));
    expect(api.fire).not.toHaveBeenCalled();
    await user.click(screen.getByRole('button', { name: `Fire ${grace.fullname}` }));
    await user.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Fire employee' }));
    await screen.findByText('Employee removed.');
    expect(screen.queryByText(grace.fullname)).not.toBeInTheDocument();
    expect(screen.getByLabelText('Full name')).toHaveValue(ada.fullname);
    expect(api.fire).toHaveBeenCalledTimes(1);
  });

  it('shows request errors and clears a recovered list error on refresh', async () => {
    const api = memoryApi();
    api.list.mockRejectedValueOnce(new Error('Service offline.'));
    const { user } = renderApp(api);
    expect(await screen.findByRole('alert')).toHaveTextContent('Service offline.');
    await user.click(screen.getByRole('button', { name: 'Refresh', exact: true }));
    await screen.findByText(ada.fullname);
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
    api.update.mockRejectedValueOnce(new Error('Permission denied.'));
    await user.click(screen.getByRole('button', { name: `Edit ${ada.fullname}` }));
    await user.click(screen.getByRole('button', { name: 'Save changes' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Permission denied.');
    expect(screen.queryByText('Employee updated.')).not.toBeInTheDocument();
  });

  it('suppresses duplicate submissions and disables the editor during writes', async () => {
    const api = memoryApi();
    const pending = deferred();
    api.update.mockReturnValueOnce(pending.promise);
    const { user } = renderApp(api);
    await screen.findByText(ada.fullname);
    await user.click(screen.getByRole('button', { name: `Edit ${ada.fullname}` }));
    const form = screen.getByRole('form', { name: 'Employee details' });
    act(() => { fireEvent.submit(form); fireEvent.submit(form); });
    expect(api.update).toHaveBeenCalledTimes(1);
    expect(screen.getByLabelText('Full name')).toBeDisabled();
    await act(async () => pending.resolve({ status: 'ok' }));
    await screen.findByText('Employee updated.');
  });

  it('reports successful writes separately from a failed canonical reload', async () => {
    const api = memoryApi();
    const { user } = renderApp(api);
    await screen.findByText(ada.fullname);
    await user.click(screen.getByRole('button', { name: `Edit ${ada.fullname}` }));
    api.find.mockRejectedValueOnce(new Error('Read temporarily unavailable.'));
    await user.click(screen.getByRole('button', { name: 'Save changes' }));
    expect(await screen.findByText(/was saved, but could not be reloaded/)).toBeVisible();
    expect(api.update).toHaveBeenCalledTimes(1);
  });

  it('accepts a PNG photo, supports removal, and rejects other file types', async () => {
    const { user } = renderApp();
    await screen.findByText(ada.fullname);
    const input = screen.getByLabelText('Employee photo');
    const file = new File([Uint8Array.from([137, 80, 78, 71, 13, 10, 26, 10])], 'photo.png', { type: 'image/png' });
    await user.upload(input, file);
    await waitFor(() => expect(screen.getByAltText('Employee portrait')).toHaveAttribute('src', expect.stringContaining('data:image/png')));
    await user.click(screen.getByRole('button', { name: 'Remove photo' }));
    expect(screen.getByAltText('Employee portrait')).toHaveAttribute('src', '/avatar.svg');
    fireEvent.change(input, { target: { files: [new File(['bad'], 'bad.txt', { type: 'text/plain' })] } });
    expect(screen.getByRole('alert')).toHaveTextContent('JPEG, PNG, or WebP');
    fireEvent.change(input, { target: { files: [] } });
    expect(screen.getByAltText('Employee portrait')).toHaveAttribute('src', '/avatar.svg');
  });

  it('does not offer another hire after a successful create with a failed reload', async () => {
    const api = memoryApi([]);
    api.find.mockRejectedValueOnce(new Error('Read unavailable.'));
    const { user } = renderApp(api);
    await screen.findByText('No employees to show');
    await user.type(screen.getByLabelText('Identity number'), ada.identity);
    await user.type(screen.getByLabelText('Full name'), ada.fullname);
    await user.type(screen.getByLabelText('IBAN'), ada.iban);
    await user.click(screen.getByRole('button', { name: 'Hire employee' }));
    await screen.findByText(/was saved, but could not be reloaded/);
    expect(screen.getByRole('button', { name: 'Save changes' })).toBeEnabled();
    expect(screen.queryByRole('button', { name: 'Hire employee' })).not.toBeInTheDocument();
    expect(api.hire).toHaveBeenCalledTimes(1);
  });

  it('rejects oversized photo uploads without changing the draft', async () => {
    renderApp();
    await screen.findByText(ada.fullname);
    const file = new File([new Uint8Array(2 * 1024 * 1024 + 1)], 'large.png', { type: 'image/png' });
    fireEvent.change(screen.getByLabelText('Employee photo'), { target: { files: [file] } });
    expect(screen.getByRole('alert')).toHaveTextContent('smaller than 2 MB');
    expect(screen.getByAltText('Employee portrait')).toHaveAttribute('src', '/avatar.svg');
  });
});

describe('async lifecycle and realtime updates', () => {
  it('cleans up sockets and requests during Strict Mode remounts and unmount', async () => {
    const sockets = [];
    const socketFactory = vi.fn(() => {
      const socket = socketDouble();
      sockets.push(socket);
      return socket;
    });
    const api = memoryApi();
    const { unmount } = render(
      <StrictMode><HrProvider api={api} socketFactory={socketFactory}><HrApp /></HrProvider></StrictMode>,
    );
    await screen.findByText(ada.fullname);
    expect(sockets).toHaveLength(2);
    expect(sockets[0].disconnect).toHaveBeenCalledTimes(1);
    expect(api.list.mock.calls[0][0].aborted).toBe(true);
    unmount();
    expect(sockets[1].disconnect).toHaveBeenCalledTimes(1);
    expect(sockets[1].off.mock.calls.map(([event]) => event).sort()).toEqual(
      ['connect', 'connect_error', 'disconnect', 'fire', 'hire', 'update']);
  });

  it('reloads authoritative data on events instead of applying stale update payloads', async () => {
    const socket = socketDouble();
    const api = memoryApi([ada]);
    renderApp(api, { realtimeEnabled: true, socketFactory: () => socket });
    await screen.findByText('100,000');
    api.list.mockResolvedValueOnce([{ ...ada, salary: 150000 }]);
    act(() => socket.emitFromServer('update', { ...ada, salary: 1 }));
    expect(await screen.findByText('150,000')).toBeVisible();
    expect(screen.queryByText('100,000')).not.toBeInTheDocument();
  });

  it('ignores stale list responses after a newer refresh completes', async () => {
    const first = deferred();
    const second = deferred();
    const socket = socketDouble();
    const api = memoryApi();
    api.list.mockReturnValueOnce(first.promise).mockReturnValueOnce(second.promise);
    renderApp(api, { realtimeEnabled: true, socketFactory: () => socket });
    act(() => socket.emitFromServer('hire', grace));
    await act(async () => second.resolve([grace]));
    expect(screen.getByText(grace.fullname)).toBeVisible();
    await act(async () => first.resolve([ada]));
    expect(screen.queryByText(ada.fullname)).not.toBeInTheDocument();
    expect(api.list.mock.calls[0][0].aborted).toBe(true);
  });

  it('keeps REST usable when realtime is unavailable', async () => {
    const socket = socketDouble();
    const { user } = renderApp(memoryApi(), { realtimeEnabled: true, socketFactory: () => socket });
    await screen.findByText(ada.fullname);
    act(() => socket.emitFromServer('connect_error'));
    expect(screen.getByText('Live updates unavailable')).toBeVisible();
    await user.click(screen.getByRole('button', { name: `Edit ${ada.fullname}` }));
    expect(screen.getByLabelText('Full name')).toHaveValue(ada.fullname);
  });
});
