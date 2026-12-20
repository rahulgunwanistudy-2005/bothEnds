<script>
  import { page } from '$app/state';
  import LedgerRows from '$lib/LedgerRows.svelte';
  import Search from '$lib/Search.svelte';
  import { get, groups, ledgerLink, number } from '$lib/data.js';

  let filter = $derived(Object.hasOwn(groups, page.url.searchParams.get('group')) ? page.url.searchParams.get('group') : 'all');
  let state = $derived((page.url.searchParams.get('state') ?? '').substring(0, 2).toUpperCase());
  let index = $derived(Math.max(1, Number.parseInt(page.url.searchParams.get('page') || '1', 10) || 1));
  let payload = $state(null);
  let error = $state('');
  let params = $derived(new URLSearchParams({ group: filter, state, page: index }).toString());

  $effect(() => {
    let active = true;
    payload = null;
    error = '';
    get(`/api/ledger?${params}`).then((value) => { if (active) payload = value; })
      .catch((reason) => { if (active) error = reason.message; });
    return () => { active = false; };
  });
</script>

<svelte:head><title>{groups[filter]} | Both Ends</title></svelte:head>
<header class="page-heading">
  <a class="breadcrumb" href="/">‹ Overview</a>
  <h1>{groups[filter]}{state ? ` in ${state}` : ''}</h1>
  <p class="subtle">Open a tonnage or comparison to inspect the exact EPA rows for a shipper and receiver.</p>
</header>
<div class="section toolbar tools">
  <div class="toolbar">
    <label for="ledger-group">Record view</label>
    <select id="ledger-group" value={filter} onchange={(event) => { location.href = ledgerLink(event.currentTarget.value, state); }}>
      {#each Object.entries(groups) as [value, label]}<option {value}>{label}</option>{/each}
    </select>
    {#if state}<a href={ledgerLink(filter)}>Clear state filter</a>{/if}
    {#if payload?.total}<a class="button outline" href={`/api/ledger.csv?${params}`}>Download federal rows (CSV)</a>{/if}
  </div>
  <Search />
</div>
{#if error}
  <p class="rule-box error" role="alert">{error}</p>
{:else if !payload}
  <p class="rule-box section" role="status">Loading record pairs…</p>
{:else}
  <p class="section summary">{number(payload.total)} record pairs</p>
  <LedgerRows rows={payload.rows} />
  {#if payload.total > payload.page_size || index > 1}
    <nav class="pagination" aria-label="Ledger pages">
      {#if index > 1}<a class="button outline" href={`${ledgerLink(filter, state)}&page=${index - 1}`}>Previous</a>{:else}<span></span>{/if}
      <span>Page {index} of {Math.max(1, Math.ceil(payload.total / payload.page_size))}</span>
      {#if index * payload.page_size < payload.total}<a class="button outline" href={`${ledgerLink(filter, state)}&page=${index + 1}`}>Next</a>{:else}<span></span>{/if}
    </nav>
  {/if}
{/if}
<style>
  .tools { justify-content: space-between; }
  select { min-height: 42px; background: var(--sheet); border: 1px solid var(--rule); padding: 8px; max-width: 100%; }
  .summary { color: var(--muted); padding-bottom: 9px; }
</style>
