export const groups = {
  all: 'All record pairs',
  shipped: 'Tons shipped',
  confirmed: 'Tons confirmed',
  unconfirmed: 'No matching receipt on record',
  conflict: 'Records disagree',
  'two-sided': 'Pairs with both records',
  'within-one': 'Within 1%'
};

const figures = new Intl.NumberFormat('en-US', { maximumFractionDigits: 1 });
const precise = new Intl.NumberFormat('en-US', { maximumFractionDigits: 12 });

export const number = (value) => figures.format(value);
export const tons = (value) => value !== 0 && Math.abs(value) < 0.1 ? precise.format(value) : figures.format(value);
export const exactTons = (value) => precise.format(value);
export const status = (value) => ({
  match: 'Agrees within 1%',
  close: 'Agrees within 10%',
  conflict: 'Records disagree',
  no_receipt: 'No matching receipt on record',
  receiver_silent: 'No matching receipt on record',
  unannounced: 'No shipped tons on record'
}[value] ?? value);

export const stateName = (value) => value || 'Location unlisted';
export const facilityLink = (id, role = 'shipper') => `/facility/${encodeURIComponent(id)}?role=${role}`;
export const pairLink = (id) => `/pair/${id}`;
export const ledgerLink = (group = 'all', state = '') =>
  `/ledger?group=${encodeURIComponent(group)}${state ? `&state=${encodeURIComponent(state)}` : ''}`;

export async function get(path, fetcher = fetch) {
  const response = await fetcher(path);
  if (!response.ok) {
    if (response.status === 404) throw new Error('This record could not be found in the release.');
    throw new Error('The records did not load. Reload this page to try again.');
  }
  return response.json();
}
