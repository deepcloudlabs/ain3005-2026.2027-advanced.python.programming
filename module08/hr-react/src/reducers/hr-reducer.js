import { emptyDraft, employeeToDraft } from '../model/employee.js';

export function initialState() {
  return {
    draft: emptyDraft(), selectedIdentity: null, employees: [],
    sort: { key: 'fullname', direction: 'asc' },
    loading: true, pending: null, feedback: null, connection: 'connecting',
  };
}

export default function hrReducer(state, action) {
  switch (action.type) {
    case 'draft/change':
      return { ...state, draft: { ...state.draft, [action.name]: action.value } };
    case 'draft/select':
      return { ...state, draft: employeeToDraft(action.employee),
        selectedIdentity: action.employee.identity, feedback: null };
    case 'draft/reset':
      return { ...state, draft: emptyDraft(), selectedIdentity: null, feedback: null };
    case 'list/loading':
      return { ...state, loading: action.loading };
    case 'list/received':
      return { ...state, employees: action.employees, loading: false,
        feedback: state.feedback?.source === 'list' ? null : state.feedback };
    case 'employee/saved': {
      const employees = state.employees.filter((employee) => employee.identity !== action.employee.identity);
      return { ...state, employees: [...employees, action.employee],
        draft: employeeToDraft(action.employee), selectedIdentity: action.employee.identity };
    }
    case 'employee/acknowledged':
      return { ...state, selectedIdentity: action.identity,
        draft: { ...state.draft, identity: action.identity } };
    case 'employee/removed': {
      const reset = state.draft.identity === action.identity;
      return { ...state,
        employees: state.employees.filter((employee) => employee.identity !== action.identity),
        ...(reset ? { draft: emptyDraft(), selectedIdentity: null } : {}),
      };
    }
    case 'operation/start':
      return { ...state, pending: action.operation, feedback: null };
    case 'operation/finish':
      return { ...state, pending: null };
    case 'feedback':
      return { ...state, feedback: action.feedback };
    case 'sort':
      return { ...state, sort: { key: action.key,
        direction: state.sort.key === action.key && state.sort.direction === 'asc' ? 'desc' : 'asc' } };
    case 'connection':
      return { ...state, connection: action.status };
    default:
      throw new Error(`Unknown HR action: ${action.type}`);
  }
}
