<script>
  import { exactTons, facilityLink, pairLink, status } from './data.js';
  let { rows, facility = '', role = 'shipper' } = $props();
</script>

{#if !rows.length}
  <p class="empty">No record pairs in this view.</p>
{:else}
  <div class="table-wrap">
    <table class="data-table">
      <thead>
        <tr>
          {#if !facility || role === 'receiver'}<th scope="col">Shipper</th>{/if}
          {#if !facility || role === 'shipper'}<th scope="col">Receiver</th>{/if}
          <th scope="col" class="number">Shipped (t)</th>
          <th scope="col" class="number">Received (t)</th>
          <th scope="col">Comparison</th>
        </tr>
      </thead>
      <tbody>
        {#each rows as row (row.pair_id)}
          <tr>
            {#if !facility || role === 'receiver'}
              <td>
                {#if row.shipper_id}
                  <a href={facilityLink(row.shipper_id)}>{row.shipper_name || row.shipper_id}</a>
                  <small>{row.shipper_id} {row.shipper_state}</small>
                {:else}Shipper ID not reported{/if}
              </td>
            {/if}
            {#if !facility || role === 'shipper'}
              <td>
                {#if row.receiver_id}
                  <a href={facilityLink(row.receiver_id, 'receiver')}>{row.receiver_name || row.receiver_id}</a>
                  <small>{row.receiver_id} {row.receiver_state}</small>
                {:else}Receiver ID not reported{/if}
              </td>
            {/if}
            <td class="number"><a href={pairLink(row.pair_id) + '#gm'}>{exactTons(row.shipped_tons)}</a></td>
            <td class="number"><a href={pairLink(row.pair_id) + '#wr'} class:accent={row.no_matching_receipt}>{exactTons(row.received_tons)}</a></td>
            <td><a class="status" class:accent={row.no_matching_receipt} class:disagree={row.status === 'conflict'} class:quiet={row.status === 'unannounced'} href={pairLink(row.pair_id)}>{status(row.status)}</a></td>
          </tr>
        {/each}
      </tbody>
    </table>
  </div>
{/if}

<style>
  .status { font-weight: 560; font-size: .88rem; white-space: nowrap; }
  .status.quiet { color: var(--slate); }
  td :global(a) { font-weight: 520; }
</style>
