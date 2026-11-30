import { useState } from 'react';
import EmployeeForm from './components/EmployeeForm.jsx';
import EmployeesCard from './components/EmployeesCard.jsx';
import ConfirmDelete from './components/ConfirmDelete.jsx';
import { useHrActions, useHrState } from './providers/hr-context.js';

const connectionLabels = {
  connected: 'Live updates connected',
  connecting: 'Connecting live updates…',
  reconnecting: 'Reconnecting live updates…',
  unavailable: 'Live updates unavailable',
  disabled: 'Manual refresh',
};

export default function HrApp() {
  const { employees, feedback, connection, pending } = useHrState();
  const { dismissFeedback, fire } = useHrActions();
  const [deleteTarget, setDeleteTarget] = useState(null);
  const fullTime = employees.filter((employee) => employee.full_time).length;

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="brand"><img src="/hr.svg" width="42" height="42" alt="" />
          <div><span className="brand-name">People & work</span><span className="brand-detail">Human resources workspace</span></div>
        </div>
        <span className={`connection-status connection-${connection}`} role="status">
          <span className="connection-dot" aria-hidden="true" />{connectionLabels[connection]}
        </span>
      </header>
      <main className="workspace">
        <div className="page-intro"><div><p className="eyebrow">PEOPLE MANAGEMENT</p>
          <h1>Your team, in one place.</h1><p>Keep employee details organized and up to date.</p></div>
          <div className="team-summary" aria-label="Team summary">
            <div><strong>{employees.length}</strong><span>Employees</span></div>
            <div><strong>{fullTime}</strong><span>Full-time</span></div>
            <div><strong>{new Set(employees.map((employee) => employee.department)).size}</strong><span>Departments</span></div>
          </div>
        </div>
        {feedback && (
          <div className={`alert alert-${feedback.kind} feedback-banner`}
            role={feedback.kind === 'danger' ? 'alert' : 'status'}>
            <span>{feedback.message}</span>
            <button type="button" className="btn-close" aria-label="Dismiss notification" onClick={dismissFeedback} />
          </div>
        )}
        {pending && <p className="visually-hidden" role="status">Processing employee request…</p>}
        <div className="workspace-grid">
          <EmployeeForm onFire={setDeleteTarget} />
          <EmployeesCard onFire={setDeleteTarget} />
        </div>
      </main>
      {deleteTarget && <ConfirmDelete employee={deleteTarget} onCancel={() => setDeleteTarget(null)}
        onConfirm={() => {
          void fire(deleteTarget.identity);
          setDeleteTarget(null);
        }} />}
    </div>
  );
}
