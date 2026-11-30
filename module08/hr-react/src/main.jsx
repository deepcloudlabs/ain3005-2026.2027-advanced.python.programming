import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import 'bootstrap/dist/css/bootstrap.min.css';
import './styles.css';
import HrApp from './HrApp.jsx';
import HrProvider from './providers/hr-provider.jsx';

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <HrProvider>
      <HrApp />
    </HrProvider>
  </StrictMode>,
);
