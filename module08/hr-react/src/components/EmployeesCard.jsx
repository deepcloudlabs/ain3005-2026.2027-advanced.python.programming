import { useDeferredValue, useMemo, useState } from 'react';
import { useHrActions, useHrState } from '../providers/hr-context.js';
import { sortEmployees } from '../utils/sorting-utils.js';
import { Avatar } from './common/Photo.jsx';

const salaryFormat = new Intl.NumberFormat('en', { maximumFractionDigits: 2 });

export default function EmployeesCard({ onFire }) {
  const { employees, sort, loading, pending, selectedIdentity } = useHrState();
  const { refresh, select, sortBy } = useHrActions();
  const [query, setQuery] = useState('');
  const deferredQuery = useDeferredValue(query);
  const visibleEmployees = useMemo(() => {
    const term = deferredQuery.trim().toLowerCase();
    const filtered = employees.filter((employee) =>
      [employee.fullname, employee.identity, employee.department].some((value) => value.toLowerCase().includes(term)));
    return sortEmployees(filtered, sort);
  }, [employees, sort, deferredQuery]);

  function heading(key, label) {
    const active = sort.key === key;
    return (
      <th scope="col" aria-sort={active ? (sort.direction === 'asc' ? 'ascending' : 'descending') : 'none'}>
        <button type="button" className="sort-button" onClick={() => sortBy(key)}>
          {label}<span aria-hidden="true">{active ? (sort.direction === 'asc' ? ' ↑' : ' ↓') : ' ↕'}</span>
        </button>
      </th>
    );
  }

  return (
    <section className="workspace-panel directory-panel" aria-labelledby="directory-heading">
      <header className="panel-heading">
        <div>
          <p className="eyebrow">YOUR TEAM</p>
          <h2 id="directory-heading">Employee directory <span className="count-pill">{employees.length}</span></h2>
        </div>
        <button type="button" className="btn btn-sm btn-outline-secondary" disabled={loading || Boolean(pending)}
          onClick={() => { void refresh(); }}>{loading ? 'Refreshing…' : 'Refresh'}</button>
      </header>
      <div className="directory-toolbar">
        <label htmlFor="employee-search" className="visually-hidden">Search employees</label>
        <input id="employee-search" type="search" className="form-control" value={query}
          placeholder="Search by name, identity or department" onChange={(event) => setQuery(event.target.value)} />
        <span className="directory-count">{visibleEmployees.length} shown</span>
      </div>
      {loading && <p className="loading-message" role="status">Loading employees…</p>}
      <div className="table-responsive" tabIndex={0} role="region" aria-label="Employee table" aria-busy={loading}>
        <table className="table employee-table">
          <caption className="visually-hidden">Employee records. Use Edit to load a record into the form.</caption>
          <thead>
            <tr>
              {heading('fullname', 'Employee')}
              {heading('department', 'Department')}
              <th scope="col">Contract</th>
              {heading('salary', 'Salary')}
              {heading('birth_year', 'Birth year')}
              <th scope="col">IBAN</th>
              <th scope="col" className="text-end">Actions</th>
            </tr>
          </thead>
          <tbody>
            {visibleEmployees.map((employee) => (
              <tr key={employee.identity} className={selectedIdentity === employee.identity ? 'selected-row' : ''}>
                <td>
                  <div className="employee-name-cell">
                    <Avatar photo={employee.photo} name={employee.fullname} />
                    <div><strong>{employee.fullname}</strong><span>{employee.identity}</span></div>
                  </div>
                </td>
                <td><span className="department-badge">{employee.department}</span></td>
                <td><span className={`contract-badge ${employee.full_time ? 'full-time' : 'part-time'}`}>
                  {employee.full_time ? 'Full-time' : 'Part-time'}</span></td>
                <td className="numeric-cell">{salaryFormat.format(employee.salary)}</td>
                <td className="numeric-cell">{employee.birth_year}</td>
                <td className="iban-cell">{employee.iban}</td>
                <td>
                  <div className="row-actions">
                    <button type="button" className="btn btn-sm btn-outline-primary" disabled={Boolean(pending)}
                      aria-label={`Edit ${employee.fullname}`} onClick={() => select(employee)}>Edit</button>
                    <button type="button" className="btn btn-sm btn-outline-danger" disabled={Boolean(pending)}
                      aria-label={`Fire ${employee.fullname}`} onClick={() => onFire(employee)}>Fire</button>
                  </div>
                </td>
              </tr>
            ))}
            {!loading && visibleEmployees.length === 0 && (
              <tr><td colSpan={7} className="empty-directory">
                <strong>{query ? 'No matching employees' : 'No employees to show'}</strong>
                <p>{query ? 'Try a different name, identity or department.' : 'Hire an employee or refresh the directory.'}</p>
              </td></tr>
            )}
          </tbody>
        </table>
      </div>
      <footer className="directory-footer">Select Edit to view and update an employee's details.</footer>
    </section>
  );
}
