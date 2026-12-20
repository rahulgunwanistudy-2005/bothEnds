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
    <span class="subtle">{form} · {shipped ? 'Shipper’s record' : 'Receiver’s record'}</span>
    <h2 id={`${form}-heading`}>{shipped ? 'They say shipped' : 'Partner says received'}</h2>
    <div class="num amount">{exactTons(amount)} <span>U.S. tons</span></div>
    {#if id}<a href={facilityLink(id, shipped ? 'shipper' : 'receiver')}>{name || id}</a> <span class="mono subtle">{id}</span>{/if}
  </div>
  {#if finding}
    <p class="marker"><strong>Likely clerical slip.</strong> {finding.factor}× estimated factor across {finding.partners} supporting partners. <a href={facilityLink(id, finding.side)}>See supporting pairs</a>.</p>
  {/if}
  {#if !rows.length}
    <p class="empty">{shipped ? 'No off-site GM rows for this pair.' : 'No matching receipt on record for this pair.'}</p>
  {:else}
    <div class="table-wrap">
      <table class="data-table">
        <thead><tr><th scope="col">Federal row and description</th><th scope="col" class="number">Tons</th></tr></thead>
        <tbody>
          {#each rows.slice(0, visible) as row (`${row.source_file}#${row.source_record}`)}
            <tr>
              <td>
                <small class="mono">{row.source_file} / {row.source_record}</small>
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
  section { min-width: 0; background: var(--sheet); border-top: 3px solid var(--rule); scroll-margin-top: 12px; }
  section.marked { border-top-color: var(--dark); }
  .heading { padding: 12px 13px 15px; }
  .heading h2 { margin: 3px 0 7px; }
  .amount { font-family: var(--display); font-size: 2.4rem; font-weight: 600; line-height: 1; margin-bottom: 8px; }
  .amount span { font-family: 'Source Sans 3 Variable', sans-serif; font-size: .96rem; font-weight: 400; white-space: nowrap; }
  .marker { background: #e7ece2; padding: 9px 13px; }
  .empty { padding-inline: 13px; }
  .more { margin: 10px; }
</style>
