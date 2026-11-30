import { describe, expect, it } from 'vitest';
import { ada } from '../test/fixtures.js';
import { emptyDraft, employeePayload, employeeToDraft, normalizeEmployee, photoSource, rawPhoto } from './employee.js';

describe('employee API contract', () => {
  it('uses full_time and sends numeric values for new employees', () => {
    const payload = employeePayload({ ...employeeToDraft(ada), fullname: '  Ada Lovelace  ', full_time: false });
    expect(payload).toMatchObject({ fullname: 'Ada Lovelace', salary: 100000, birth_year: 1986, full_time: false });
    expect(payload).not.toHaveProperty('fulltime');
  });

  it('omits identity and birth_year from updates accepted by FastAPI', () => {
    const payload = employeePayload(employeeToDraft(ada), { update: true });
    expect(payload).not.toHaveProperty('identity');
    expect(payload).not.toHaveProperty('birth_year');
    expect(payload).toMatchObject({ salary: 100000, full_time: true });
  });

  it.each(['', '-1', 'Infinity', 'not a number'])('rejects invalid salary %s', (salary) => {
    expect(() => employeePayload({ ...employeeToDraft(ada), salary })).toThrow('Salary');
  });

  it('allows zero salaries on updates but enforces the hiring minimum', () => {
    const draft = { ...employeeToDraft(ada), salary: '0' };
    expect(() => employeePayload(draft)).toThrow();
    expect(employeePayload(draft, { update: true }).salary).toBe(0);
  });

  it('validates birth years and identity lengths before creating records', () => {
    expect(() => employeePayload({ ...employeeToDraft(ada), birth_year: '2009' })).toThrow('Birth year');
    expect(() => employeePayload({ ...employeeToDraft(ada), identity: 'short' })).toThrow('Identity');
    expect(emptyDraft().identity).toBe('');
  });

  it('normalizes legacy fulltime without overriding canonical false', () => {
    expect(normalizeEmployee({ ...ada, full_time: undefined, fulltime: true }).full_time).toBe(true);
    expect(normalizeEmployee({ ...ada, full_time: false, fulltime: true }).full_time).toBe(false);
    expect(() => normalizeEmployee({ ...ada, full_time: 'false' })).toThrow('employment status');
  });

  it('rejects malformed API records', () => {
    expect(() => normalizeEmployee(null)).toThrow();
    expect(() => normalizeEmployee({ ...ada, identity: undefined })).toThrow();
    expect(() => normalizeEmployee({ ...ada, salary: null })).toThrow();
  });

  it('retains image types when raw base64 photos are read back', () => {
    const png = 'iVBORw0KGgo=';
    expect(rawPhoto(`data:image/png;base64,${png}`)).toBe(png);
    expect(photoSource(png)).toBe(`data:image/png;base64,${png}`);
    expect(photoSource('UklGRg==')).toMatch(/^data:image\/webp/);
    expect(photoSource('https://external.example/photo')).toBe('/avatar.svg');
    expect(photoSource('data:image/svg+xml;base64,PHN2Zz4=')).toBe('/avatar.svg');
    expect(photoSource('')).toBe('/avatar.svg');
  });
});
