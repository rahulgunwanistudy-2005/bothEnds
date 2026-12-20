<script>
  import { exactTons, facilityLink } from './data.js';
  let { pair, form, rows, finding } = $props();
  let shipped = $derived(form === 'GM');
  let id = $derived(shipped ? pair.shipper_id : pair.receiver_id);
  let amount = $derived(shipped ? pair.shipped_tons : pair.received_tons);
  let name = $derived(shipped ? pair.shipper_name : pair.receiver_name);
  let visible = $state(12);
</script>

<section id={form.toLowerCase()} aria-labelledby={`${form}-heading`} class:marked={finding}>
  <div class="heading">
    <span class="form">{shipped ? 'Shipper’s GM form' : 'Receiver’s WR form'}</span>
    <h2 id={`${form}-heading`}>{shipped ? 'They say shipped' : 'Partner says received'}</h2>
    <div class="num amount" class:none={!shipped && pair.no_matching_receipt}>{exactTons(amount)} <span>U.S. tons</span></div>
    {#if id}<p class="who"><a href={facilityLink(id, shipped ? 'shipper' : 'receiver')}>{name || id}</a> <span class="mono subtle">{id}</span></p>{/if}
  </div>
  {#if finding}
    <p class="marker"><strong>Likely clerical slip on this end.</strong> {finding.partners} partners support an estimated factor of {finding.factor}×{#if finding.fingerprint}, which matches {finding.fingerprint}{/if}. <a href={facilityLink(id, finding.side)}>See the supporting pairs</a>.</p>
  {/if}
  {#if !rows.length}
    <p class="empty">{shipped ? 'No off-site GM rows for this pair.' : 'No matching receipt on record for this pair.'}</p>
  {:else}
    <div class="table-wrap">
      <table class="data-table">
        <thead><tr><th scope="col">Federal row and waste description</th><th scope="col" class="number">Tons</th></tr></thead>
        <tbody>
          {#each rows.slice(0, visible) as row (`${row.source_file}#${row.source_record}`)}
            <tr>
              <td>
                <small class="mono">{row.source_file}, record {row.source_record}</small>
                <div>{row.description || 'Description unlisted'}</div>
                {#if row.form_code || row.management_method}<small>{row.form_code || '—'} / {row.management_method || '—'}</small>{/if}
              </td>
              <td class="number">{(shipped ? row.shipped_tons : row.received_tons) || '—'}</td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>
    {#if rows.length > visible}<button class="button outline more" onclick={() => visible += 24}>Show more rows ({rows.length - visible})</button>{/if}
  {/if}
</section>

<style>
  section { min-width: 0; scroll-margin-top: 84px; }
  .heading { padding: 4px 0 18px; display: grid; gap: 6px; }
  .form { font-size: .86rem; color: var(--slate); }
  .heading h2 { margin: 0; }
  .amount { font-stretch: 125%; font-size: clamp(2rem, 3.6vw, 2.9rem); font-weight: 800; letter-spacing: -0.035em; line-height: 1; margin: 6px 0 4px; }
  .amount.none { color: var(--orange); }
  .amount span { font-stretch: 100%; font-size: .95rem; font-weight: 400; letter-spacing: 0; color: var(--slate); white-space: nowrap; }
  .who { display: flex; flex-wrap: wrap; gap: 4px 12px; font-weight: 560; }
  .marker { margin-bottom: 14px; padding: 14px 16px; border-radius: var(--radius-inner); background: color-mix(in srgb, var(--sand) 12%, var(--deck)); border: 1px solid color-mix(in srgb, var(--sand) 35%, var(--fine)); line-height: 1.5; }
  .marker strong { color: var(--sand); }
  .empty { padding: 22px 20px; border: 1px dashed var(--seam); border-radius: var(--radius-inner); }
  .more { margin-top: 12px; }
</style>
