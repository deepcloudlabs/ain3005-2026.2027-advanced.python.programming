import { vi } from 'vitest';

export const ada = {
  identity: '11111111110', fullname: 'Ada Lovelace', salary: 100000,
  iban: 'TR12345', birth_year: 1986, department: 'IT', full_time: true, photo: '',
};
export const grace = {
  ...ada, identity: '22222222220', fullname: 'Grace Hopper', salary: 80000,
  department: 'FINANCE', full_time: false, birth_year: 1990,
};

export function memoryApi(initial = [ada, grace]) {
  const rows = new Map(initial.map((employee) => [employee.identity, { ...employee }]));
  return {
    list: vi.fn(async () => [...rows.values()].map((row) => ({ ...row }))),
    find: vi.fn(async (identity) => {
      if (!rows.has(identity)) throw new Error('Employee not found.');
      return { ...rows.get(identity) };
    }),
    hire: vi.fn(async (employee) => {
      if (rows.has(employee.identity)) throw new Error('Employee already exists.');
      rows.set(employee.identity, { ...employee });
      return { status: 'ok' };
    }),
    update: vi.fn(async (identity, employee) => {
      rows.set(identity, { ...rows.get(identity), ...employee });
      return { status: 'ok' };
    }),
    fire: vi.fn(async (identity) => {
      const employee = rows.get(identity);
      rows.delete(identity);
      return employee;
    }),
  };
}

export function socketDouble() {
  const listeners = new Map();
  return {
    on: vi.fn((event, handler) => listeners.set(event, handler)),
    off: vi.fn((event) => listeners.delete(event)),
    connect: vi.fn(), disconnect: vi.fn(),
    emitFromServer: (event, payload) => listeners.get(event)?.(payload),
  };
}

export function deferred() {
  let resolve;
  let reject;
  const promise = new Promise((yes, no) => { resolve = yes; reject = no; });
  return { promise, resolve, reject };
}
