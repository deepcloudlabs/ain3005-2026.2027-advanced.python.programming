import { useState } from 'react';
import { DEPARTMENTS, MAX_BIRTH_YEAR } from '../model/employee.js';
import { useHrActions, useHrState } from '../providers/hr-context.js';
import Field from './common/Field.jsx';
import PhotoInput from './common/Photo.jsx';

export default function EmployeeForm({ onFire }) {
  const { draft, selectedIdentity, pending } = useHrState();
  const actions = useHrActions();
  const [readingPhoto, setReadingPhoto] = useState(false);
  const busy = Boolean(pending) || readingPhoto;
  const departments = DEPARTMENTS.includes(draft.department)
    ? DEPARTMENTS : [...DEPARTMENTS, draft.department];

  function change(event) {
    const { name, value, type, checked } = event.target;
    actions.change(name, type === 'checkbox' ? checked : value);
  }

  function submit(event) {
    event.preventDefault();
    void actions.save(draft, selectedIdentity);
  }

  return (
    <section className="workspace-panel employee-panel" aria-labelledby="employee-heading">
      <header className="panel-heading">
        <div>
          <p className="eyebrow">EMPLOYEE DETAILS</p>
          <h2 id="employee-heading">{selectedIdentity ? 'Edit employee' : 'New employee'}</h2>
        </div>
        {selectedIdentity && <button type="button" className="btn btn-sm btn-outline-secondary"
          disabled={busy} onClick={actions.reset}>New employee</button>}
      </header>
      <form onSubmit={submit} aria-label="Employee details">
        <fieldset disabled={busy}>
          <PhotoInput photo={draft.photo} disabled={busy}
            onChange={(photo) => actions.change('photo', photo)} onError={actions.reportError}
            onBusyChange={setReadingPhoto} />
          <div className="identity-lookup">
            <Field name="identity" label="Identity number" value={draft.identity} onChange={change}
              placeholder="11-character identity" minLength={11} maxLength={11} required
              readOnly={Boolean(selectedIdentity)} autoComplete="off" />
            <button type="button" className="btn btn-outline-primary find-button"
              onClick={() => { void actions.find(draft.identity); }}>
              {pending === 'find' ? 'Finding…' : 'Find'}
            </button>
          </div>
          <Field name="fullname" label="Full name" value={draft.fullname} onChange={change}
            placeholder="Employee's full name" minLength={3} required autoComplete="name" />
          <div className="form-columns">
            <Field name="salary" type="number" label="Salary" value={draft.salary} onChange={change}
              min={selectedIdentity ? 0 : 25000} step="0.01" required />
            <Field name="birth_year" type="number" label="Birth year" value={draft.birth_year}
              onChange={change} min={1900} max={MAX_BIRTH_YEAR} step="1" required
              readOnly={Boolean(selectedIdentity)}
              hint={selectedIdentity ? 'Birth year cannot be changed.' : `1900–${MAX_BIRTH_YEAR}`} />
          </div>
          <Field name="iban" label="IBAN" value={draft.iban} onChange={change}
            placeholder="Bank account IBAN" minLength={5} required autoComplete="off" />
          <div className="form-field">
            <label htmlFor="department" className="form-label">Department</label>
            <select id="department" name="department" className="form-select"
              value={draft.department} onChange={change}>
              {departments.map((department) => <option key={department}>{department}</option>)}
            </select>
          </div>
          <div className="employment-option">
            <div>
              <label className="form-label mb-0" htmlFor="full-time">Full-time employee</label>
              <p className="field-hint mb-0">Turn off for a part-time contract.</p>
            </div>
            <div className="form-check form-switch">
              <input id="full-time" name="full_time" className="form-check-input" type="checkbox"
                checked={draft.full_time} onChange={change} />
            </div>
          </div>
          <div className="form-actions">
            <button type="submit" className="btn btn-primary flex-grow-1">
              {pending === 'hire' || pending === 'save' ? 'Saving…' : selectedIdentity ? 'Save changes' : 'Hire employee'}
            </button>
            {selectedIdentity
              ? <button type="button" className="btn btn-outline-danger"
                  onClick={() => onFire({ identity: selectedIdentity, fullname: draft.fullname })}>Fire employee</button>
              : <button type="button" className="btn btn-outline-secondary" onClick={actions.reset}>Clear</button>}
          </div>
        </fieldset>
      </form>
    </section>
  );
}
