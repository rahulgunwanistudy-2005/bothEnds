<script>
  import { page } from '$app/state';
  import LedgerRows from '$lib/LedgerRows.svelte';
  import { get, facilityLink, pairLink, stateName, number } from '$lib/data.js';

  let id = $derived(page.params.id);
  let role = $derived(page.url.searchParams.get('role') === 'receiver' ? 'receiver' : 'shipper');
  let index = $derived(Math.max(1, Number.parseInt(page.url.searchParams.get('page') || '1', 10) || 1));
  let site = $state(null);
  let error = $state('');
  let selected = $derived(site?.selected_role ?? role);
  let info = $derived(site?.roles.find((item) => item.side === selected));
  let finding = $derived(site?.findings.find((item) => item.side === selected));

  $effect(() => {
    let live = true;
    site = null;
    error = '';
    get(`/api/facility/${encodeURIComponent(id)}?role=${role}&page=${index}`)
      .then((value) => { if (live) site = value; })
      .catch((reason) => { if (live) error = reason.message; });
    return () => { live = false; };
  });
</script>

<svelte:head><title>{site?.handler_name ?? 'Facility'} | Both Ends</title></svelte:head>
<header class="page-heading">
  <a class="breadcrumb" href="/ledger">‹ Records</a>
  <h1>{site?.handler_name ?? 'Facility ledger'}</h1>
  <p class="subtle"><span class="mono">{id}</span>{#if site} / {site.location_city ? `${site.location_city}, ` : ''}{stateName(site.state)}{/if}</p>
</header>

{#if error}
  <p class="rule-box error" role="alert">{error}</p>
{:else if !site}
  <p class="rule-box section" role="status">Loading facility records…</p>
{:else}
  <section class="section" aria-labelledby="records-heading">
    <div class="role-bar toolbar">
      <h2 id="records-heading">Compare both ends</h2>
      {#if site.roles.length > 1}
        <nav class="toolbar" aria-label="Facility role">
          {#each site.roles as item}
            <a class="button" class:outline={selected !== item.side} aria-current={selected === item.side ? 'page' : undefined}
               href={facilityLink(id, item.side)}>As {item.side}</a>
          {/each}
        </nav>
      {/if}
    </div>
    <div class="comparison" aria-label="Facility record comparison">
      <div class:marked={finding?.side === 'shipper'}>
        <span class="subtle">GM form</span>
        <h3>{selected === 'shipper' ? 'They say shipped' : 'Partners say shipped'}</h3>
        {#if finding?.side === 'shipper'}<strong>Likely clerical slip</strong>{/if}
      </div>
      <div class:marked={finding?.side === 'receiver'}>
        <span class="subtle">WR form</span>
        <h3>{selected === 'shipper' ? 'Partners say received' : 'They say received'}</h3>
        {#if finding?.side === 'receiver'}<strong>Likely clerical slip</strong>{/if}
      </div>
    </div>
    {#if finding}
      <div class="finding rule-box">
        <p>The model flags the <strong>{finding.side} record</strong> at <strong class="num">{finding.factor}×</strong> its inferred baseline. <strong>{finding.partners} partners</strong> support the estimate.</p>
        {#if finding.fingerprint}<p>Possible explanation: {finding.fingerprint}.</p>{/if}
        <details><summary>Open the supporting record pairs</summary>
          <ul>{#each finding.evidence as key}<li><a href={pairLink(key)}>Record pair {key}</a></li>{/each}</ul>
        </details>
      </div>
    {:else if !info?.partners}
      <p class="finding rule-box"><strong>No partner to compare.</strong> This side has no partners with positive tonnage reported by both ends.</p>
    {:else}
      <p class="finding rule-box"><strong>Abstained.</strong> {info.partners === 1 ? 'Only one partner has positive tonnage at both ends.' : 'The model found no consistent offset strong enough to flag this side.'}</p>
    {/if}
    <p class="count subtle">{number(info?.pairs ?? 0)} record pairs for this facility as {selected}</p>
    <LedgerRows rows={site.rows} facility={id} role={selected} />
    {#if (info?.pairs ?? 0) > site.page_size || index > 1}
      <nav class="pagination" aria-label="Facility ledger pages">
        {#if index > 1}<a href={`${facilityLink(id, selected)}&page=${index - 1}`} class="button outline">Previous</a>{:else}<span></span>{/if}
        <span>Page {index} of {Math.max(1, Math.ceil((info?.pairs ?? 0) / site.page_size))}</span>
        {#if index * site.page_size < (info?.pairs ?? 0)}<a href={`${facilityLink(id, selected)}&page=${index + 1}`} class="button outline">Next</a>{:else}<span></span>{/if}
      </nav>
    {/if}
  </section>
{/if}

<style>
  h1 { overflow-wrap: anywhere; max-width: 26ch; }
  .role-bar { justify-content: space-between; margin-bottom: 13px; }
  .role-bar h2 { margin: 0; }
  .comparison { display: grid; grid-template-columns: 1fr 1fr; border: 1px solid var(--rule); background: var(--sheet); }
  .comparison > div { padding: 14px; border-top: 3px solid transparent; }
  .comparison > div + div { border-left: 1px solid var(--rule); }
  .comparison .marked { border-top-color: var(--dark); background: #e7ece2; }
  .comparison h3 { margin-top: 4px; }
  .comparison strong { display: block; font-size: .9rem; margin-top: 7px; }
  .finding { margin-top: 10px; }
  .finding details { margin-top: 8px; }
  .finding ul { display: flex; gap: 8px 23px; flex-wrap: wrap; }
  .count { margin: 20px 0 8px; }
</style>
