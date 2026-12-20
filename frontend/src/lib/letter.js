function rowLine(row) {
  const units = row.br_form === 'GM' ? row.shipped_tons : row.received_tons;
  const rowId = [
    ['handler', row.handler_id], ['location', row.activity_location], ['source', row.source_type],
    ['sequence', row.seq_number], ['page', row.hz_pg], ['subpage', row.sub_page_num]
  ].filter(([, value]) => value).map(([label, value]) => `${label} ${value}`).join(', ');
  const cite = rowId ? ` [${rowId}]` : '';
  const codes = [row.form_code, row.management_method, row.federal_waste_codes].filter(Boolean).join(' / ');
  return `${row.source_file}, data record ${row.source_record}${cite} | ${row.br_form} | ${units || 'unlisted'} U.S. tons | ${codes || 'codes unlisted'} | ${row.description || 'description unlisted'}`;
}

export function inquiry(pair, rows) {
  const shipper = pair.shipper_id || 'ID unlisted in the export';
  const receiver = pair.receiver_id || 'ID unlisted in the export';
  const gm = rows.filter((row) => row.br_form === 'GM');
  const wr = rows.filter((row) => row.br_form === 'WR');
  const reason = pair.no_matching_receipt ? 'There is no matching receipt on record for this pair.'
    : pair.status === 'conflict' ? 'The two reported totals disagree by more than 10%.'
    : pair.status === 'unannounced' ? 'The export has a receipt total and no positive shipper total for this pair.'
    : 'I am checking the corresponding submissions for this pair.';
  return [
    `Subject: Request to review ${pair.report_cycle} Biennial Report entries for ${shipper} and ${receiver}`,
    'Dear Biennial Report coordinator,',
    `Please review the ${pair.report_cycle} EPA Biennial Report entries for shipper ${shipper} (${pair.shipper_name || 'name unlisted'}) and receiver ${receiver} (${pair.receiver_name || 'name unlisted'}).`,
    `Shipper GM total: ${pair.shipped_tons} U.S. tons. Receiver WR total in the export: ${pair.received_tons} U.S. tons. ${reason}`,
    'Could you confirm the partner EPA IDs, reporting cycle, and quantities against the submitted forms and any related records? If an entry needs correction, please identify the affected form and line and advise how it will be updated.',
    'Federal source: EPA RCRAInfo, BR_REPORTING, at https://rcrapublic.epa.gov/rcra-hwip/data-access/csv-downloads. Data record numbers exclude the CSV header.',
    `GM rows (shipper):\n${gm.length ? gm.map(rowLine).join('\n') : 'No federal off-site GM rows for this pair.'}`,
    `WR rows (receiver):\n${wr.length ? wr.map(rowLine).join('\n') : 'No federal WR rows for this pair.'}`,
    'Thank you,\n[Name]\n[Organization and contact details]'
  ].join('\n\n');
}
