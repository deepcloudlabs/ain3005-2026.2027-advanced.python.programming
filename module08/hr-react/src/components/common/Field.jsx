import { useId } from 'react';

export default function Field({ label, hint, id: providedId, ...props }) {
  const generatedId = useId();
  const id = providedId || generatedId;
  return (
    <div className="form-field">
      <label className="form-label" htmlFor={id}>{label}</label>
      <input id={id} className="form-control" aria-describedby={hint ? `${id}-hint` : undefined} {...props} />
      {hint && <p id={`${id}-hint`} className="field-hint">{hint}</p>}
    </div>
  );
}
