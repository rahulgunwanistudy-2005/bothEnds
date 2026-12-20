<script>
  import { onMount } from 'svelte';
  import RouteMap from '$lib/RouteMap.svelte';
  import Search from '$lib/Search.svelte';
  import { get, groups, ledgerLink, pairLink, facilityLink, number, tons, status } from '$lib/data.js';

  let summary = $state(null);
  let failure = $state('');
  let group = $state('all');
  let picked = $state(null);
  let selected = $state(null);
  let selectionError = $state('');
  let sequence = 0;
  let list = $derived(summary?.coverage.filter((item) => item.group === (group === 'all' ? 'unconfirmed' : group)).slice(0, 4) ?? []);
  const options = [['all', 'All routes'], ['unconfirmed', 'No receipt'], ['confirmed', 'Confirmed'], ['conflict', 'Disagree']];

  onMount(() => { get('/api/summary').then((data) => summary = data).catch((error) => failure = error.message); });

  function change(value) {
    group = value;
    picked = null;
    selected = null;
    selectionError = '';
    sequence += 1;
  }

  async function pick(route) {
    const version = ++sequence;
    picked = Number(route.pair_id);
    selected = null;
    selectionError = '';
    try {
      const data = await get(`/api/pair/${picked}`);
      if (version === sequence) selected = data.pair;
    } catch (error) {
      if (version === sequence) selectionError = error.message;
    }
  }
</script>

<svelte:head>
  <title>Both Ends | Hazardous waste records</title>
  <meta name="description" content="Compare shipper and receiver records in the EPA Biennial Hazardous Waste Report." />
</svelte:head>

<section class="overview" aria-labelledby="overview-title">
  <div class="topline">
    <span>EPA Biennial Hazardous Waste Report</span>
    {#if summary}<a href="/method" class="chip">{summary.cycle} cycle <span class="slash">/</span> {summary.scope} coverage</a>{/if}
  </div>
  <h1 id="overview-title">The shipment ledger</h1>
  {#if failure}
    <p class="rule-box error" role="alert">{failure}</p>
  {:else if !summary}
    <p class="rule-box loading" role="status">Loading the reported tonnage…</p>
  {:else}
    <div class="weigh" aria-label="Tonnage totals">
      {#each [['shipped', summary.shipped_tons], ['confirmed', summary.confirmed_tons], ['unconfirmed', summary.unconfirmed_tons]] as [metric, value]}
        <a href={ledgerLink(metric)} class="ticket" class:accent={metric === 'unconfirmed'}>
          <span class="metric">{groups[metric]}</span>
          <strong class="num">{tons(value)}</strong>
          <span class="unit">{metric === 'unconfirmed' ? 'U.S. tons to review' : 'U.S. tons'} <span aria-hidden="true" class="arrow">↗</span></span>
        </a>
      {/each}
    </div>
    <p class="context">The shipper reported these tons. Confirmation means the receiver’s total agrees within 10%.</p>
  {/if}
</section>

<section class="routes" aria-labelledby="routes-title">
  <div class="route-heading">
    <div>
      <h2 id="routes-title">Where the records meet</h2>
      <p class="subtle">Follow the largest mapped pairs from shipper to receiver.</p>
    </div>
    <Search />
  </div>
  <div class="route-grid">
    <div class="cartography">
      <div class="map-bar">
        <div class="filters" role="group" aria-label="Route status">
          {#each options as [value, label]}
            <button aria-pressed={group === value} onclick={() => change(value)}>{label}</button>
          {/each}
        </div>
      </div>
      <RouteMap {group} selected={picked} onpick={pick} />
      <div class="legend" aria-label="Legend">
        <span><i class="line solid"></i> Confirmed</span>
        <span><i class="line dashed"></i> Records disagree</span>
        <span><i class="line short"></i> No matching receipt on record</span>
      </div>
    </div>
    <aside aria-labelledby="review-heading">
      <div class="review-head">
        <h3 id="review-heading">{picked ? 'Selected route' : group === 'confirmed' ? 'Largest confirmed pairs' : group === 'conflict' ? 'Largest disagreements' : 'Routes to review'}</h3>
        <a href={ledgerLink(group === 'all' ? 'unconfirmed' : group)}>Open ledger <span aria-hidden="true">↗</span></a>
      </div>
      {#if selected}
        <div class="selection">
          <div class:accent={selected.no_matching_receipt} class="status">{status(selected.status)}</div>
          <p class="route-names">{selected.shipper_name} <span aria-label="to">→</span> {selected.receiver_name}</p>
          <a href={pairLink(selected.pair_id)} class="subtle num">{tons(selected.shipped_tons)} tons shipped</a>
          <div class="toolbar selected-actions">
            {#if selected.shipper_id}<a class="button" href={facilityLink(selected.shipper_id)}>Open facility</a>{/if}
            <a class="button outline" href={pairLink(selected.pair_id)}>View evidence</a>
          </div>
        </div>
      {:else if picked}
        {#if selectionError}
          <p class="side-state" role="alert">{selectionError} <a href={pairLink(picked)}>Open the pair directly</a>.</p>
        {:else}
          <p class="side-state" role="status">Loading the selected route…</p>
        {/if}
      {:else if !summary}
        <p class="side-state" role="status">{failure ? 'The shortlist did not load.' : 'Loading the route list…'}</p>
      {:else if !list.length}
        <p class="side-state">No routes in this view. Choose another filter or search for a facility.</p>
      {:else}
        <ol>
          {#each list as item (item.pair_id)}
            <li>
              <button class="route-pick" onclick={() => pick(item)}>
                <span class="route-names">{item.shipper_name}</span>
                <span class="destination"><span aria-hidden="true">→</span> {item.receiver_name}</span>
                <span class="route-amount num" class:accent={item.no_matching_receipt}>{number(item.shipped_tons)} t</span>
                <span class="sr-only">Select route</span>
              </button>
            </li>
          {/each}
        </ol>
      {/if}
      {#if summary}
        <div class="walkthrough"><a href={pairLink(summary.demo_pair)}>Open a worked disagreement <span aria-hidden="true">↗</span></a></div>
      {/if}
    </aside>
  </div>
</section>

<style>
  .overview { padding-top: 26px; }
  .topline { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; color: var(--muted); font-size: .93rem; gap: 8px; }
  .topline .chip { text-decoration: none; }
  .topline .chip:hover { border-color: var(--ink); }
  .slash { color: #737d72; }
  h1 { margin-top: 9px; margin-bottom: 18px; }
  .weigh { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); border: 1px solid var(--rule); border-top: 3px solid var(--ink); background: var(--sheet); }
  .ticket { display: grid; grid-template-rows: auto 1fr auto; min-width: 0; gap: 4px; padding: 14px 22px 12px; position: relative; text-decoration: none; }
  .ticket + .ticket { border-left: 1px solid var(--rule); }
  .ticket:hover { background: #eeefe8; }
  .ticket:focus-visible { outline-offset: -4px; }
  .metric { font-size: 1rem; line-height: 1.2; font-weight: 650; }
  .ticket strong { font-family: var(--display); font-size: clamp(2rem, 5vw, 4.85rem); font-weight: 600; line-height: .94; letter-spacing: -0.025em; }
  .unit { display: flex; justify-content: space-between; align-items: center; font-size: .89rem; color: var(--muted); }
  .ticket.accent .unit { color: var(--accent); }
  .arrow { font-size: 1.03rem; }
  .context { margin-top: 9px; color: var(--muted); }
  .loading { margin-top: 16px; min-height: 127px; }
  .routes { margin-top: 27px; }
  .route-heading { display: flex; align-items: end; justify-content: space-between; gap: 20px; margin-bottom: 13px; }
  .route-heading p { margin-top: 5px; }
  .route-grid { display: grid; grid-template-columns: minmax(0, 2.25fr) minmax(265px, 1fr); border: 1px solid var(--rule); }
  .cartography { min-width: 0; display: grid; grid-template-rows: auto 1fr auto; }
  .map-bar { display: flex; background: #e8ebe2; border-bottom: 1px solid var(--rule); }
  .filters { display: flex; min-width: 0; width: 100%; }
  button { color: var(--ink); }
  .filters button { padding: 9px 14px; background: transparent; border: 0; border-right: 1px solid var(--rule); line-height: 1.2; min-height: 40px; }
  .filters button[aria-pressed='true'] { color: #fff; background: var(--dark); }
  .filters button:not([aria-pressed='true']):hover { background: #dce1d7; }
  .filters button:focus-visible { outline-offset: -3px; }
  .legend { display: flex; flex-wrap: wrap; gap: 5px 20px; border-top: 1px solid var(--rule); background: var(--sheet); padding: 10px 12px; color: var(--muted); font-size: .83rem; }
  .legend span { display: inline-flex; gap: 6px; align-items: center; }
  .line { width: 18px; border-top: 2px solid #83948a; }
  .line.dashed { border-top-style: dashed; border-top-color: #52675b; }
  .line.short { border-top-color: var(--accent); width: 10px; margin-right: 8px; }
  aside { display: flex; flex-direction: column; border-left: 1px solid var(--rule); min-width: 0; background: var(--sheet); }
  .review-head { display: flex; justify-content: space-between; align-items: baseline; flex-wrap: wrap; gap: 4px 12px; padding: 13px 15px 10px; border-bottom: 1px solid var(--fine); }
  .review-head a, .walkthrough a { font-size: .88rem; color: var(--muted); }
  .selection, .side-state { padding: 15px; }
  .selection .status { margin-bottom: 9px; }
  .selected-actions { margin-top: 20px; }
  ol { padding: 0; margin: 0; list-style: none; }
  li { border-bottom: 1px solid var(--fine); }
  .route-pick { width: 100%; min-width: 0; display: grid; grid-template-columns: minmax(0, 1fr) auto; align-items: center; column-gap: 9px; row-gap: 3px; border: 0; text-align: left; padding: 14px 15px; background: none; }
  .route-pick:hover { background: #eeefe8; }
  .route-pick:focus-visible { outline-offset: -3px; }
  .route-names { font-weight: 650; line-height: 1.2; overflow-wrap: anywhere; }
  .destination { grid-row: 2; color: var(--muted); font-size: .88rem; line-height: 1.2; }
  .route-amount { grid-area: 1 / 2 / span 2; white-space: nowrap; font-weight: 650; }
  .walkthrough { padding: 12px 15px; margin-top: auto; border-top: 1px solid var(--fine); }
  @media (max-width: 850px) {
    .route-grid { grid-template-columns: minmax(0, 1fr); }
    aside { border-left: 0; border-top: 1px solid var(--rule); }
  }
  @media (max-width: 620px) {
    .overview { padding-top: 17px; }
    h1 { margin-bottom: 13px; }
    .ticket { padding: 8px 7px 7px; gap: 6px; }
    .metric { font-size: .78rem; min-height: 2.4em; }
    .ticket strong { font-size: clamp(1.55rem, 5.85vw, 2.4rem); }
    .unit { font-size: .67rem; gap: 2px; line-height: 1.03; }
    .arrow { font-size: .79rem; }
    .context { font-size: .91rem; }
    .route-heading { align-items: stretch; flex-direction: column; gap: 11px; }
    .filters button { padding: 7px 9px; font-size: .88rem; flex: 1; }
    .filters button:last-child { border-right: 0; }
  }
</style>
