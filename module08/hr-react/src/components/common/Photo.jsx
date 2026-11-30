import { useEffect, useRef } from 'react';
import { rawPhoto, photoSource } from '../../model/employee.js';

const MAX_PHOTO_BYTES = 2 * 1024 * 1024;
const allowedTypes = new Set(['image/jpeg', 'image/png', 'image/webp']);

export function Avatar({ photo, name = 'Employee', large = false }) {
  return (
    <img
      className={`avatar${large ? ' avatar-large' : ''}`}
      src={photoSource(photo)} alt={`${name} portrait`}
      width={large ? 72 : 40} height={large ? 72 : 40}
      onError={(event) => {
        if (!event.currentTarget.src.endsWith('/avatar.svg')) event.currentTarget.src = '/avatar.svg';
      }}
    />
  );
}

export default function PhotoInput({ photo, disabled, onChange, onError, onBusyChange }) {
  const reader = useRef(null);
  useEffect(() => () => {
    if (reader.current) {
      reader.current.onload = null;
      reader.current.onerror = null;
      reader.current.onloadend = null;
      reader.current.abort();
    }
  }, []);

  function readFile(event) {
    const file = event.target.files?.[0];
    event.target.value = '';
    if (!file) return;
    if (!allowedTypes.has(file.type)) {
      onError('Choose a JPEG, PNG, or WebP image.');
      return;
    }
    if (file.size > MAX_PHOTO_BYTES) {
      onError('Choose a photo smaller than 2 MB.');
      return;
    }
    reader.current?.abort();
    const nextReader = new FileReader();
    reader.current = nextReader;
    onBusyChange(true);
    nextReader.onload = () => onChange(rawPhoto(nextReader.result));
    nextReader.onerror = () => onError('The photo could not be read. Choose another file.');
    nextReader.onloadend = () => onBusyChange(false);
    nextReader.readAsDataURL(file);
  }

  return (
    <div className="photo-editor">
      <Avatar photo={photo} large />
      <div className="photo-controls">
        <label htmlFor="employee-photo" className="form-label">Employee photo</label>
        <input id="employee-photo" type="file" accept="image/jpeg,image/png,image/webp"
          className="form-control form-control-sm" disabled={disabled} onChange={readFile}
          aria-describedby="photo-help" />
        <p className="field-hint" id="photo-help">JPEG, PNG or WebP. Up to 2 MB.</p>
        {photo && <button type="button" className="btn btn-link btn-sm p-0" disabled={disabled}
          onClick={() => onChange('')}>Remove photo</button>}
      </div>
    </div>
  );
}
