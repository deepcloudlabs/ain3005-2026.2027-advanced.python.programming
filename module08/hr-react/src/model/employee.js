// Keep the form contract aligned with both module08 Python APIs.
export const DEPARTMENTS = ['IT', 'SALES', 'FINANCE', 'HR'];
export const MAX_BIRTH_YEAR = 2008;

export function emptyDraft() {
  return {
    identity: '', fullname: '', salary: '25000', iban: '', birth_year: '2000',
    department: 'IT', full_time: true, photo: '',
  };
}

export function rawPhoto(value) {
  if (typeof value !== 'string') return '';
  if (value.startsWith('data:')) {
    const match = /^data:image\/(?:jpeg|png|webp);base64,([a-z0-9+/=\s]+)$/i.exec(value);
    return match ? match[1] : '';
  }
  return /^[a-z0-9+/=\s]+$/i.test(value) ? value : '';
}

export function normalizeEmployee(value) {
  if (!value || typeof value !== 'object') throw new Error('The API returned an invalid employee.');
  const identity = value.identity ?? value._id;
  if (typeof identity !== 'string' || !identity) {
    throw new Error('The API returned an employee without an identity.');
  }
  const salary = Number(value.salary);
  const birthYear = Number(value.birth_year);
  if (value.salary == null || value.birth_year == null || value.salary === '' || value.birth_year === ''
      || !Number.isFinite(salary) || !Number.isInteger(birthYear)) {
    throw new Error('The API returned invalid employee numbers.');
  }
  const fullTime = value.full_time ?? value.fulltime ?? false;
  if (typeof fullTime !== 'boolean') throw new Error('The API returned an invalid employment status.');
  return {
    identity, fullname: String(value.fullname ?? ''), salary,
    iban: String(value.iban ?? ''), birth_year: birthYear,
    department: String(value.department ?? 'IT'),
    // Read old records, but write only the API's canonical full_time field.
    full_time: fullTime,
    photo: rawPhoto(value.photo),
  };
}

export function photoSource(photo) {
  const raw = rawPhoto(photo);
  if (!raw) return '/avatar.svg';
  const type = raw.startsWith('iVBOR') ? 'png' : raw.startsWith('UklGR') ? 'webp' : 'jpeg';
  return `data:image/${type};base64,${raw}`;
}

export function employeeToDraft(employee) {
  return { ...employee, salary: String(employee.salary), birth_year: String(employee.birth_year) };
}

export function validateIdentity(identity) {
  const value = identity.trim();
  if (value.length !== 11) throw new Error('Identity must contain exactly 11 characters.');
  return value;
}

export function employeePayload(draft, { update = false } = {}) {
  const fullname = draft.fullname.trim();
  const iban = draft.iban.trim();
  const salary = Number(draft.salary);
  if (fullname.length < 3) throw new Error('Full name must contain at least 3 characters.');
  if (iban.length < 5) throw new Error('IBAN must contain at least 5 characters.');
  if (String(draft.salary).trim() === '' || !Number.isFinite(salary) || salary < (update ? 0 : 25000)) {
    throw new Error(update ? 'Salary must be a non-negative number.' : 'Salary must be at least 25000.');
  }
  if (!draft.department.trim()) throw new Error('Choose a department.');
  const payload = {
    fullname, iban, salary, department: draft.department.trim(),
    full_time: draft.full_time, photo: rawPhoto(draft.photo),
  };
  // EmployeeUpdate forbids identity/birth_year. Do not silently send fields
  // the Flask server ignores and the FastAPI server rejects.
  if (update) return payload;
  const birthYear = Number(draft.birth_year);
  if (!String(draft.birth_year).trim() || !Number.isInteger(birthYear) || birthYear < 1900 || birthYear > MAX_BIRTH_YEAR) {
    throw new Error(`Birth year must be between 1900 and ${MAX_BIRTH_YEAR}.`);
  }
  return { ...payload, identity: validateIdentity(draft.identity), birth_year: birthYear };
}
