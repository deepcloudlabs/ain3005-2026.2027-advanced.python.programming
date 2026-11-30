const numericColumns = new Set(['salary', 'birth_year']);
const collator = new Intl.Collator('en', { sensitivity: 'base', numeric: true });

export function sortEmployees(employees, { key, direction }) {
  const factor = direction === 'asc' ? 1 : -1;
  return [...employees].sort((left, right) => {
    const comparison = numericColumns.has(key)
      ? Number(left[key]) - Number(right[key])
      : collator.compare(String(left[key]), String(right[key]));
    return comparison * factor || collator.compare(left.identity, right.identity);
  });
}
