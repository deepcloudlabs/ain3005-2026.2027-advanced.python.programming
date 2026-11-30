import { useEffect, useRef } from 'react';

export default function ConfirmDelete({ employee, onCancel, onConfirm }) {
  const dialog = useRef(null);
  useEffect(() => {
    const element = dialog.current;
    element.showModal();
    return () => element.close();
  }, []);

  return (
    <dialog ref={dialog} className="confirm-dialog" aria-labelledby="delete-title"
      aria-describedby="delete-description" onCancel={onCancel}>
      <h2 id="delete-title">Fire employee?</h2>
      <p id="delete-description">This removes <strong>{employee.fullname || employee.identity}</strong> from the employee directory.</p>
      <div className="d-flex justify-content-end gap-2">
        <button type="button" className="btn btn-outline-secondary" autoFocus onClick={onCancel}>Cancel</button>
        <button type="button" className="btn btn-danger" onClick={onConfirm}>Fire employee</button>
      </div>
    </dialog>
  );
}
