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
  <a class="breadcrumb" href="/ledger">All records</a>
  <h1>{site?.handler_name ?? 'Facility ledger'}</h1>
  <p class="subtle"><span class="mono">EPA ID {id}</span>{#if site}<span class="place">{site.location_city ? `${site.location_city}, ` : ''}{stateName(site.state)}</span>{/if}</p>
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
        <nav class="roles" aria-label="Facility role">
          {#each site.roles as item}
            <a aria-current={selected === item.side ? 'page' : undefined} href={facilityLink(id, item.side)}>As {item.side}</a>
          {/each}
        </nav>
      {/if}
    </div>
    <div class="comparison perforated" aria-label="Facility record comparison">
      <div class:marked={finding?.side === 'shipper'}>
        <span class="form">Shipper’s GM form</span>
        <h3>{selected === 'shipper' ? 'They say shipped' : 'Partners say shipped'}</h3>
        {#if finding?.side === 'shipper'}<strong class="slip">Likely clerical slip on this end</strong>{/if}
      </div>
      <div class:marked={finding?.side === 'receiver'}>
        <span class="form">Receiver’s WR form</span>
        <h3>{selected === 'shipper' ? 'Partners say received' : 'They say received'}</h3>
        {#if finding?.side === 'receiver'}<strong class="slip">Likely clerical slip on this end</strong>{/if}
      </div>
    </div>
    {#if finding}
      <div class="finding rule-box">
        <p class="factor"><strong class="num">{finding.factor}×</strong><span>The model flags the <strong>{finding.side} record</strong> at {finding.factor} times its inferred baseline. <strong>{finding.partners} partners</strong> support the estimate.</span></p>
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
  h1 { overflow-wrap: anywhere; max-width: 24ch; }
  .page-heading p { display: flex; flex-wrap: wrap; gap: 4px 18px; }
  .role-bar { justify-content: space-between; margin-bottom: 16px; }
  .role-bar h2 { margin: 0; }
  .roles { display: flex; gap: 2px; padding: 4px; border: 1px solid var(--seam); border-radius: 999px; }
  .roles a { padding: 6px 16px; border-radius: 999px; text-decoration: none; color: var(--slate); font-size: .9rem; text-transform: capitalize; }
  .roles a:hover { color: var(--paper); }
  .roles a[aria-current] { background: var(--paper); color: var(--base); }
  .comparison { display: grid; grid-template-columns: 1fr 1fr; border: 1px solid var(--fine); border-radius: var(--radius-panel); background: var(--deck); overflow: hidden; }
  .comparison > div { padding: 22px 24px; display: grid; gap: 6px; align-content: start; }
  .comparison > div:last-child { padding-left: 34px; }
  .comparison .marked { background: color-mix(in srgb, var(--sand) 9%, var(--deck)); }
  .form { font-size: .84rem; color: var(--slate); }
  .comparison h3 { font-stretch: 118%; font-size: 1.35rem; font-weight: 700; }
  .slip { display: inline-flex; align-items: center; gap: 8px; font-size: .88rem; color: var(--sand); }
  .slip::before { content: ''; width: 8px; height: 8px; border-radius: 50%; background: currentColor; }
  .finding { margin-top: 12px; }
  .factor { display: flex; gap: 20px; align-items: center; }
  .factor > strong { font-stretch: 125%; font-size: 2.4rem; font-weight: 800; color: var(--sand); letter-spacing: -0.03em; line-height: 1; }
  .finding p + p { margin-top: 10px; }
  .finding details { margin-top: 14px; }
  .finding ul { display: flex; gap: 8px 22px; flex-wrap: wrap; padding: 12px 0 0; margin: 0; list-style: none; }
  .count { margin: 28px 0 10px; }
  @media (max-width: 620px) {
    .comparison > div { padding: 16px; }
    .comparison > div:last-child { padding-left: 22px; }
    .comparison h3 { font-size: 1.05rem; }
    .factor { flex-direction: column; align-items: start; gap: 8px; }
  }
</style>
