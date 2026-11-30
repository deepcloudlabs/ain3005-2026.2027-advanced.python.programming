import { useCallback, useEffect, useMemo, useReducer, useRef } from 'react';
import { io } from 'socket.io-client';
import { config } from '../config.js';
import { employeePayload, validateIdentity } from '../model/employee.js';
import hrReducer, { initialState } from '../reducers/hr-reducer.js';
import { employeeApi } from '../utils/api-utils.js';
import { HrActionsContext, HrStateContext } from './hr-context.js';

export default function HrProvider({
  children, api = employeeApi, socketFactory = io, realtimeEnabled = config.realtimeEnabled,
}) {
  const [state, dispatch] = useReducer(hrReducer, undefined, initialState);
  const listRequest = useRef(null);
  const operation = useRef(null);
  const refreshQueued = useRef(false);

  const feedback = useCallback((kind, message, source = 'operation') => {
    dispatch({ type: 'feedback', feedback: { kind, message, source } });
  }, []);

  const refresh = useCallback(async () => {
    if (operation.current) {
      refreshQueued.current = true;
      return;
    }
    listRequest.current?.abort();
    const controller = new AbortController();
    listRequest.current = controller;
    dispatch({ type: 'list/loading', loading: true });
    try {
      const employees = await api.list(controller.signal);
      if (!controller.signal.aborted && listRequest.current === controller) {
        dispatch({ type: 'list/received', employees });
      }
    } catch (error) {
      if (!controller.signal.aborted) feedback('danger', error.message, 'list');
    } finally {
      if (!controller.signal.aborted && listRequest.current === controller) {
        dispatch({ type: 'list/loading', loading: false });
        listRequest.current = null;
      }
    }
  }, [api, feedback]);

  const runOperation = useCallback(async (name, task, reload = false) => {
    // The ref closes the double-click gap before React renders disabled controls.
    if (operation.current) return;
    const controller = new AbortController();
    operation.current = controller;
    if (listRequest.current) refreshQueued.current = true;
    listRequest.current?.abort();
    dispatch({ type: 'list/loading', loading: false });
    dispatch({ type: 'operation/start', operation: name });
    let succeeded = false;
    try {
      await task(controller.signal);
      succeeded = true;
    } catch (error) {
      if (!controller.signal.aborted) feedback('danger', error.message);
    } finally {
      if (operation.current === controller) operation.current = null;
      if (!controller.signal.aborted) {
        dispatch({ type: 'operation/finish' });
        const shouldRefresh = (reload && succeeded) || refreshQueued.current;
        refreshQueued.current = false;
        if (shouldRefresh) void refresh();
      }
    }
  }, [feedback, refresh]);

  const find = useCallback((identity) => runOperation('find', async (signal) => {
    const employee = await api.find(validateIdentity(identity), signal);
    if (signal.aborted) return;
    dispatch({ type: 'draft/select', employee });
    feedback('success', 'Employee loaded.');
  }), [api, feedback, runOperation]);

  const save = useCallback((draft, identity = null) => runOperation(identity ? 'save' : 'hire', async (signal) => {
    const payload = employeePayload(draft, { update: identity !== null });
    const key = identity ?? payload.identity;
    if (identity) await api.update(identity, payload, signal);
    else await api.hire(payload, signal);
    if (signal.aborted) return;
    dispatch({ type: 'employee/acknowledged', identity: key });
    // Both Python APIs return a status object after writes. Re-read the
    // canonical employee instead of treating that acknowledgement as a row.
    try {
      const employee = await api.find(key, signal);
      if (signal.aborted) return;
      dispatch({ type: 'employee/saved', employee });
      feedback('success', identity ? 'Employee updated.' : 'Employee hired.');
    } catch (error) {
      if (signal.aborted) return;
      feedback('warning', `The employee was saved, but could not be reloaded. ${error.message}`);
    }
  }, true), [api, feedback, runOperation]);

  const fire = useCallback((identity) => runOperation('fire', async (signal) => {
    const key = validateIdentity(identity);
    await api.fire(key, signal);
    if (signal.aborted) return;
    dispatch({ type: 'employee/removed', identity: key });
    feedback('success', 'Employee removed.');
  }, true), [api, feedback, runOperation]);

  useEffect(() => {
    void refresh();
    return () => {
      listRequest.current?.abort();
      operation.current?.abort();
      operation.current = null;
      refreshQueued.current = false;
    };
  }, [refresh]);

  useEffect(() => {
    if (!realtimeEnabled) return;
    const socket = socketFactory(config.socketUrl, { autoConnect: false });
    const connected = () => {
      dispatch({ type: 'connection', status: 'connected' });
      void refresh(); // Reconcile events missed while disconnected.
    };
    const disconnected = () => dispatch({ type: 'connection', status: 'reconnecting' });
    const unavailable = () => dispatch({ type: 'connection', status: 'unavailable' });
    // The Flask update event contains the PRE-update document; invalidate
    // the list rather than applying that stale payload.
    const changed = () => { void refresh(); };
    const listeners = {
      connect: connected, disconnect: disconnected, connect_error: unavailable,
      hire: changed, update: changed, fire: changed,
    };
    for (const [event, handler] of Object.entries(listeners)) socket.on(event, handler);
    socket.connect();
    return () => {
      for (const [event, handler] of Object.entries(listeners)) socket.off(event, handler);
      socket.disconnect();
    };
  }, [realtimeEnabled, socketFactory, refresh]);

  const actions = useMemo(() => ({
    refresh, find, save, fire,
    change: (name, value) => dispatch({ type: 'draft/change', name, value }),
    select: (employee) => dispatch({ type: 'draft/select', employee }),
    reset: () => dispatch({ type: 'draft/reset' }),
    sortBy: (key) => dispatch({ type: 'sort', key }),
    dismissFeedback: () => dispatch({ type: 'feedback', feedback: null }),
    reportError: (message) => feedback('danger', message),
  }), [refresh, find, save, fire, feedback]);

  return (
    <HrStateContext value={{ ...state, connection: realtimeEnabled ? state.connection : 'disabled' }}>
      <HrActionsContext value={actions}>{children}</HrActionsContext>
    </HrStateContext>
  );
}
