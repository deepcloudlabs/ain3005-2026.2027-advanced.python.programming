import { describe, expect, it } from 'vitest';
import { ada, grace } from '../test/fixtures.js';
import { sortEmployees } from '../utils/sorting-utils.js';
import hrReducer, { initialState } from './hr-reducer.js';

describe('pure HR state transitions', () => {
  it('updates checkboxes from their actual checked value', () => {
    const original = initialState();
    Object.freeze(original.draft);
    const state = hrReducer(original, { type: 'draft/change', name: 'full_time', value: false });
    expect(state.draft.full_time).toBe(false);
    expect(original.draft.full_time).toBe(true);
    expect(hrReducer(state, { type: 'draft/change', name: 'full_time', value: false }).draft.full_time).toBe(false);
  });

  it('copies selected rows without mutating the payload', () => {
    const row = Object.freeze({ ...ada });
    const selected = hrReducer(initialState(), { type: 'draft/select', employee: row });
    const edited = hrReducer(selected, { type: 'draft/change', name: 'fullname', value: 'New name' });
    expect(edited.draft.fullname).toBe('New name');
    expect(row.fullname).toBe('Ada Lovelace');
  });

  it('deduplicates saved employees and keeps the editor in sync', () => {
    const state = { ...initialState(), employees: [ada, grace] };
    const saved = hrReducer(state, { type: 'employee/saved', employee: { ...ada, salary: 200000 } });
    expect(saved.employees).toHaveLength(2);
    expect(saved.draft.salary).toBe('200000');
    expect(saved.selectedIdentity).toBe(ada.identity);
  });

  it('deleting an unrelated row preserves the current draft', () => {
    let state = { ...initialState(), employees: [ada, grace] };
    state = hrReducer(state, { type: 'draft/select', employee: ada });
    state = hrReducer(state, { type: 'employee/removed', identity: grace.identity });
    expect(state.draft.fullname).toBe(ada.fullname);
    expect(state.employees).toEqual([ada]);
    state = hrReducer(state, { type: 'employee/removed', identity: ada.identity });
    expect(state.draft.identity).toBe('');
    expect(state.selectedIdentity).toBeNull();
  });

  it('sorts numeric columns without modifying state and uses birth_year consistently', () => {
    const rows = Object.freeze([ada, grace]);
    let state = hrReducer(initialState(), { type: 'sort', key: 'birth_year' });
    expect(sortEmployees(rows, state.sort)).toEqual([ada, grace]);
    state = hrReducer(state, { type: 'sort', key: 'birth_year' });
    expect(sortEmployees(rows, state.sort)).toEqual([grace, ada]);
    expect(rows).toEqual([ada, grace]);
    expect(sortEmployees(rows, { key: 'salary', direction: 'asc' })).toEqual([grace, ada]);
  });
});
