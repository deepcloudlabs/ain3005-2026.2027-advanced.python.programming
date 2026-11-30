import { expect, test } from '@playwright/test';

const ada = { identity: '11111111110', fullname: 'Ada Lovelace', salary: 100000,
  iban: 'TR12345', birth_year: 1986, department: 'IT', full_time: true, photo: '' };
const grace = { ...ada, identity: '22222222220', fullname: 'Grace Hopper',
  salary: 80000, department: 'FINANCE', full_time: false, birth_year: 1990 };

test.beforeEach(async ({ page }) => {
  const employees = new Map([ada, grace].map((employee) => [employee.identity, { ...employee }]));
  await page.route('**/hr/api/v1/employees**', async (route) => {
    const request = route.request();
    const identity = decodeURIComponent(new URL(request.url()).pathname.split('/employees')[1].slice(1));
    const method = request.method();
    if (method === 'GET') {
      return route.fulfill({ json: identity ? employees.get(identity) : [...employees.values()] });
    }
    if (method === 'POST') {
      const employee = request.postDataJSON();
      if (employees.has(employee.identity)) return route.fulfill({ status: 409, json: { message: 'Employee already exists.' } });
      employees.set(employee.identity, employee);
      return route.fulfill({ status: 201, json: { status: 'ok' } });
    }
    if (method === 'PUT') {
      const update = request.postDataJSON();
      if ('identity' in update || 'birth_year' in update || 'fulltime' in update) {
        return route.fulfill({ status: 422, json: { detail: 'Unsupported update field.' } });
      }
      employees.set(identity, { ...employees.get(identity), ...update });
      return route.fulfill({ json: { status: 'ok' } });
    }
    if (method === 'DELETE') {
      const employee = employees.get(identity);
      employees.delete(identity);
      return route.fulfill({ json: employee });
    }
    return route.fulfill({ status: 405 });
  });
});

test('find, update, hire, search, and delete employees', async ({ page }) => {
  const errors = [];
  page.on('pageerror', (error) => errors.push(error.message));
  await page.goto('/');
  await expect(page.getByText(ada.fullname, { exact: true })).toBeVisible();
  await page.getByLabel('Identity number').fill(ada.identity);
  await page.getByRole('button', { name: 'Find', exact: true }).click();
  await expect(page.getByLabel('Full name')).toHaveValue(ada.fullname);
  await page.getByLabel('Salary', { exact: true }).fill('125000');
  await page.getByLabel('Full-time employee').uncheck();
  await page.getByRole('button', { name: 'Save changes' }).click();
  await expect(page.getByText('Employee updated.')).toBeVisible();
  await expect(page.getByRole('row').filter({ hasText: ada.identity })).toContainText('125,000');
  await page.getByRole('button', { name: 'New employee', exact: true }).click();
  await page.getByLabel('Identity number').fill('33333333330');
  await page.getByLabel('Full name').fill('Margaret Hamilton');
  await page.getByLabel('IBAN', { exact: true }).fill('TR98765');
  await page.getByRole('button', { name: 'Hire employee' }).click();
  await expect(page.getByText('Employee hired.')).toBeVisible();
  await page.getByRole('searchbox').fill('Margaret');
  await expect(page.getByRole('table').getByRole('row')).toHaveCount(2);
  await page.getByRole('button', { name: 'Fire Margaret Hamilton' }).click();
  await page.getByRole('dialog').getByRole('button', { name: 'Fire employee' }).click();
  await expect(page.getByText('Employee removed.')).toBeVisible();
  await expect(page.getByLabel('Identity number')).toHaveValue('');
  await page.getByRole('searchbox').clear();
  await expect(page.getByRole('table').getByRole('row')).toHaveCount(3);
  expect(errors).toEqual([]);
});

test('photo upload and desktop layout', async ({ page }, testInfo) => {
  await page.goto('/');
  await page.getByRole('button', { name: `Edit ${ada.fullname}` }).click();
  await page.getByLabel('Employee photo').setInputFiles({
    name: 'portrait.png', mimeType: 'image/png',
    buffer: Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jqXcAAAAASUVORK5CYII=', 'base64'),
  });
  await expect(page.getByRole('button', { name: 'Remove photo' })).toBeVisible();
  await page.getByRole('button', { name: 'Save changes' }).click();
  await expect(page.getByText('Employee updated.')).toBeVisible();
  await expect(page.getByAltText('Employee portrait')).toHaveAttribute('src', /^data:image\/png;base64,/);
  await page.screenshot({ path: testInfo.outputPath('desktop.png'), fullPage: true });
});

test('mobile layout keeps the form usable and the table scroll contained', async ({ page }, testInfo) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'New employee' })).toBeVisible();
  await page.getByLabel('Identity number').fill(ada.identity);
  await page.getByRole('button', { name: 'Find', exact: true }).click();
  await expect(page.getByLabel('Full name')).toHaveValue(ada.fullname);
  const fitsViewport = await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth);
  expect(fitsViewport).toBe(true);
  await page.screenshot({ path: testInfo.outputPath('mobile.png'), fullPage: true });
});

test('server errors are visible and do not report success', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: `Edit ${ada.fullname}` }).click();
  await page.route('**/hr/api/v1/employees/' + ada.identity, async (route) => {
    if (route.request().method() === 'PUT') {
      return route.fulfill({ status: 503, json: { detail: { message: 'Database unavailable.' } } });
    }
    return route.fallback();
  });
  await page.getByRole('button', { name: 'Save changes' }).click();
  await expect(page.getByRole('alert')).toContainText('Database unavailable.');
  await expect(page.getByText('Employee updated.')).toHaveCount(0);
});
