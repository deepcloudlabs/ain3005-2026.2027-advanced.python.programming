import { createContext, useContext } from 'react';

export const HrStateContext = createContext(null);
export const HrActionsContext = createContext(null);

export function useHrState() {
  const state = useContext(HrStateContext);
  if (!state) throw new Error('useHrState must be used inside HrProvider.');
  return state;
}

export function useHrActions() {
  const actions = useContext(HrActionsContext);
  if (!actions) throw new Error('useHrActions must be used inside HrProvider.');
  return actions;
}
