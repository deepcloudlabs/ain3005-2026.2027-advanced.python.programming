# HR Workspace

A React client for the Flask and FastAPI HR services in the parent folder. Find, hire, edit, and remove employees;
upload photos; search and sort the directory; and receive live updates from the Flask Socket.IO service.

## Current toolchain

Stable releases were checked against the npm registry on **30 November 2026**. Direct dependencies are pinned and
`package-lock.json` records the complete installation.

| Package | Version |
|---|---|
| React / React DOM | 19.3.1 |
| Vite / React plugin | 8.4.0 / 6.3.0 |
| Bootstrap | 5.3.9 |
| Socket.IO client | 4.8.4 |
| ESLint | 10.16.0 |
| Vitest / jsdom | 5.1.2 / 31.0.1 |
| Playwright | 1.65.1 |

Create React App / `react-scripts` has been replaced by Vite. This remains a client-rendered JavaScript application
so the context, reducer, and API concepts remain easy to follow. JSX files use the `.jsx` extension and the automatic
JSX transform. The app uses React 19 context providers, Strict Mode, and deferred directory search.

## Run locally

Use **Node.js 26** (see [.nvmrc](.nvmrc)), or Node 24.15+. The supported range is defined in
[package.json](package.json); the newer test tools do not support Node 25. This upgrade was verified with Node 26.3.0.

From this folder:

```bash
npm ci
npm run dev
```

Open [http://127.0.0.1:5173](http://127.0.0.1:5173). `npm start` is retained as an alias.
If PowerShell blocks an unsigned `npm.ps1`, use `npm.cmd` (and `npx.cmd`) instead.

Start MongoDB and one of the existing Python services separately, using the dependencies in
[../Requirements.txt](../../Requirements.txt). From the parent `module08` directory:

```bash
# Flask + Socket.IO
python hr-api.py

# Or FastAPI (HTTP only)
uvicorn hr-api-fastapi:app --reload --host 127.0.0.1 --port 7001
```

The frontend's development server proxies `/hr/api` and `/socket.io` to `http://127.0.0.1:7001`, including WebSocket
upgrades. Requests use the browser's current origin, avoiding hard-coded cross-origin URLs throughout the app.

### Configuration

Copy [.env.example](.env.example) to `.env.local` and restart Vite after changing it.

| Variable | Default | Purpose |
|---|---|---|
| `API_PROXY_TARGET` | `http://127.0.0.1:7001` | Python service reached by the Vite development proxy |
| `VITE_API_BASE_URL` | `/hr/api/v1/employees` | Complete employee API base path or URL |
| `VITE_SOCKET_URL` | empty | Socket.IO origin; empty uses the frontend origin and proxy |
| `VITE_REALTIME_ENABLED` | `true` | Set `false` when using the FastAPI service, which has no Socket.IO endpoint |

`VITE_*` settings are public, build-time browser configuration; keep credentials out of them.
The service URL used by a production build must be configured before building.

## Employee workflows and API compatibility

- **Find:** enter an 11-character identity and select Find, or select Edit in the directory.
- **Hire:** complete the new-employee form. Salary is sent as a number, with the backend's minimum of 25000;
  birth year is an integer from 1900 through the existing backend's fixed maximum of 2008.
- **Edit:** identity and birth year become read-only. Both Python services' `EmployeeUpdate` schemas omit these
  fields, so updates send only fullname, salary, IBAN, department, photo, and `full_time`. They are never silently
  included in an incompatible FastAPI request. Updated salaries may be zero, as supported by those schemas.
- **Employment status:** read old `fulltime` records when needed, but write the canonical `full_time` field.
  A false value stays false.
- **Photo:** JPEG, PNG, or WebP, at most 2 MB. Cancelling the file picker leaves the current photo unchanged.
  The server receives raw base64; the preview recognizes JPEG/PNG/WebP signatures after reading a record back.
  Empty, invalid, or unloadable photos use a small SVG avatar instead of duplicated inline base64 assets.
- **Delete:** Fire opens a confirmation dialog. A successful deletion removes the row and clears the form only
  if that employee was being edited. Deleting another row never selects it accidentally.
- **Feedback:** pending requests disable conflicting controls. HTTP errors, invalid responses, timeouts, and
  backend unavailability produce inline messages. A failed request never produces a success notification.

The Python services acknowledge POST/PUT with `{ "status": "ok" }`, rather than returning the saved employee.
The client follows a successful write with GET to retrieve the canonical record and refreshes the directory.
If the write succeeds but the read fails, the message explicitly distinguishes those outcomes.

The frontend supports the **module08** API contract. The separately refactored module07 employee API has different
fields and validation rules; it is not a drop-in backend for this application. No Python backend changes are
required by this frontend refactor.

### Realtime and request lifecycle

A provider owns one Socket.IO connection for its mounted lifetime and removes every listener and disconnects
during cleanup, including React Strict Mode's development remount cycle. It listens for `hire`, `update`, and
`fire`, and refreshes after reconnection.

Events invalidate the directory rather than applying event payloads: the current Flask update endpoint emits
the document from **before** the update. An open form is preserved so incoming events do not discard unsaved edits.
If another client deletes the selected employee, a later save will report the backend's 404.

A newer list request aborts and supersedes the older one. Reads cannot overwrite later results even if a mocked
or unusual transport completes after abort. Events arriving during a write queue a refresh until the operation
finishes. In-flight requests are aborted on unmount, and each request has a ten-second deadline.
Cancelling an HTTP request does not undo a mutation the server has already accepted.

Realtime failure leaves REST operations and manual refresh usable. Disable realtime for HTTP-only deployments.

## Code map

| File | Responsibility |
|---|---|
| [src/main.jsx](src/main.jsx) | Strict Mode root and application composition |
| [src/HrApp.jsx](src/HrApp.jsx) | Workspace layout, feedback, team summary, delete dialog |
| [src/providers/hr-provider.jsx](src/providers/hr-provider.jsx) | Request coordination and socket lifecycle |
| [src/providers/hr-context.js](src/providers/hr-context.js) | Separate state and action contexts and guarded hooks |
| [src/reducers/hr-reducer.js](src/reducers/hr-reducer.js) | Pure state transitions; no alerts, network calls, or payload mutations |
| [src/model/employee.js](src/model/employee.js) | Form defaults, API normalization, payload validation, photo encoding |
| [src/utils/api-utils.js](src/utils/api-utils.js) | HTTP status checks, Flask/FastAPI error parsing, cancellation, deadlines |
| [src/components/EmployeeForm.jsx](src/components/EmployeeForm.jsx) | Accessible editor and form validation |
| [src/components/EmployeesCard.jsx](src/components/EmployeesCard.jsx) | Search, derived sorting, responsive employee table |
| [src/styles.css](src/styles.css) | Responsive workspace styling and reduced-motion support |

Unused table wrappers, obsolete prop-types/defaultProps declarations, reducer alerts, and duplicated avatar blobs
have been removed. Derived sorting does not mutate the employee list; salary and `birth_year` use numeric ordering.

## Verification

```bash
npm run lint
npm test
npm run build
# Or run all three:
npm run check

# First browser-test run:
npx playwright install chromium
npm run test:e2e
```

Vitest and Testing Library cover the HTTP boundary, validation, reducers, CRUD workflows, cancellation, stale
responses, Strict Mode cleanup, realtime invalidation, and photo handling. Browser tests exercise real Chromium
on desktop and mobile layouts using mocked API responses. They do not write to MongoDB or prove the live Python
services are healthy.

Playwright starts and stops its own Vite server on port 4173. Screenshots and failure traces are written under
ignored `test-results/`. The normal development server uses port 5173.

To inspect the production bundle locally:

```bash
npm run build
npm run preview
```

The output is `dist/`. For deployment, serve these static files and configure a same-origin reverse proxy for
`/hr/api` and `/socket.io`, or set the public API/socket origins before building and configure backend CORS.
Vite's development proxy is not a production deployment. The sibling services are local teaching applications;
their authentication and deployment policy are outside this frontend refactor.

## References

- [React 19.3 release](https://react.dev/blog/2026/09/09/react-19-3)
- [Create React App migration guidance](https://react.dev/blog/2025/02/14/sunsetting-create-react-app)
- [Vite guide](https://vite.dev/guide/)
