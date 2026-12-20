<script>
  import { onMount } from 'svelte';
  import RouteMap from '$lib/RouteMap.svelte';
  import Search from '$lib/Search.svelte';
  import { get, ledgerLink, pairLink, facilityLink, number, tons, status } from '$lib/data.js';

  let summary = $state(null);
  let failure = $state('');
  let group = $state('all');
  let picked = $state(null);
  let selected = $state(null);
  let selectionError = $state('');
  let sequence = 0;
  let list = $derived(summary?.coverage.filter((item) => item.group === (group === 'all' ? 'unconfirmed' : group)).slice(0, 5) ?? []);
  const options = [['all', 'All routes'], ['unconfirmed', 'No receipt'], ['confirmed', 'Confirmed'], ['conflict', 'Disagree']];

  // The three ways a shipped ton can end up. They add up to everything shipped.
  let parts = $derived(summary ? [
    { key: 'confirmed', group: 'confirmed', label: 'Confirmed within 10%', value: summary.confirmed_tons },
    { key: 'conflict', group: 'conflict', label: 'Receiver total differs', value: summary.shipped_tons - summary.confirmed_tons - summary.unconfirmed_tons },
    { key: 'unconfirmed', group: 'unconfirmed', label: 'No matching receipt', value: summary.unconfirmed_tons }
  ] : []);
  const share = (value) => `${((value / summary.shipped_tons) * 100).toFixed(1)}%`;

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
  <title>Both Ends | Hazardous waste records, compared from both ends</title>
  <meta name="description" content="Compare what shippers and receivers reported in the EPA Biennial Hazardous Waste Report, down to the federal rows." />
</svelte:head>

<section class="hero" aria-labelledby="overview-title">
  {#if failure}
    <h1 id="overview-title">Hazardous waste records, compared from both ends</h1>
    <p class="rule-box error" role="alert">{failure}</p>
  {:else if !summary}
    <h1 id="overview-title" class="sr-only">Hazardous waste records, compared from both ends</h1>
    <div class="hero-loading" role="status"><span class="sr-only">Loading the reported tonnage…</span><i></i><i></i><i></i></div>
  {:else}
    <a href="/method" class="chip">{summary.cycle} reporting cycle, {summary.scope.toLowerCase()} coverage</a>
    <a class="figure num" href={ledgerLink('unconfirmed')} aria-describedby="overview-title">{tons(summary.unconfirmed_tons)}</a>
    <h1 id="overview-title">tons of hazardous waste shipped in {summary.cycle} have no matching receipt on record.</h1>
    <p class="lede">Every shipment is reported twice: once by the facility that sent it, once by the facility that received it. Both Ends lines up the two records for {number(summary.pairs)} facility pairs and shows where they agree, where they differ, and where one side is silent.</p>

    <div class="balance" aria-label={`${tons(summary.shipped_tons)} U.S. tons shipped, by what the receiver reported`}>
      <div class="bar">
        {#each parts as part, i}
          <a href={ledgerLink(part.group)} class={`segment ${part.key}`} style={`flex-grow: ${part.value}; --i: ${i}`}
             aria-label={`${part.label}: ${tons(part.value)} tons, ${share(part.value)}`}></a>
        {/each}
      </div>
      <div class="readout">
        {#each parts as part}
          <a href={ledgerLink(part.group)} class={`reading ${part.key}`}>
            <span class="label">{part.label}</span>
            <strong class="num">{tons(part.value)}</strong>
            <span class="share num">{share(part.value)} of shipped tons</span>
          </a>
        {/each}
      </div>
      <p class="total"><a href={ledgerLink('shipped')}><span class="num">{tons(summary.shipped_tons)}</span> U.S. tons shipped</a>, as reported by shippers. Confirmed means the receiver’s total is within 10% of the shipper’s.</p>
    </div>
  {/if}
</section>

<section class="routes" aria-labelledby="routes-title">
  <div class="route-heading">
    <div>
      <h2 id="routes-title">Where the records meet</h2>
      <p class="subtle">The largest mapped facility pairs, from shipper to receiver. Select a route to see both records.</p>
    </div>
    <Search />
  </div>
  <div class="route-grid">
    <div class="cartography">
      <div class="filters" role="group" aria-label="Route status">
        {#each options as [value, label]}
          <button aria-pressed={group === value} class={value} onclick={() => change(value)}>{label}</button>
        {/each}
      </div>
      <RouteMap {group} selected={picked} onpick={pick} />
      <div class="legend" aria-label="Legend">
        <span><i class="line confirmed"></i> Confirmed</span>
        <span><i class="line conflict"></i> Records disagree</span>
        <span><i class="line unconfirmed"></i> No matching receipt, drawn only halfway</span>
      </div>
    </div>
    <aside aria-labelledby="review-heading">
      <div class="review-head">
        <h3 id="review-heading">{picked ? 'Selected route' : group === 'confirmed' ? 'Largest confirmed pairs' : group === 'conflict' ? 'Largest disagreements' : 'Largest with no receipt'}</h3>
        <a href={ledgerLink(group === 'all' ? 'unconfirmed' : group)}>See all</a>
      </div>
      {#if selected}
        <div class="selection">
          <span class="status" class:accent={selected.no_matching_receipt} class:disagree={selected.status === 'conflict'}>{status(selected.status)}</span>
          <div class="ends">
            <div><span class="end-label">Shipper</span><p>{selected.shipper_name || selected.shipper_id}</p><strong class="num">{tons(selected.shipped_tons)} t</strong></div>
            <div><span class="end-label">Receiver</span><p>{selected.receiver_name || selected.receiver_id}</p><strong class="num" class:accent={selected.no_matching_receipt}>{tons(selected.received_tons)} t</strong></div>
          </div>
          <div class="toolbar selected-actions">
            <a class="button" href={pairLink(selected.pair_id)}>Compare the records</a>
            {#if selected.shipper_id}<a class="button outline" href={facilityLink(selected.shipper_id)}>Shipper</a>{/if}
            <button class="button outline" onclick={() => change(group)}>Back to list</button>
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
                <span class="destination">to {item.receiver_name}</span>
                <span class="route-amount num" class:accent={item.no_matching_receipt}>{number(item.shipped_tons)} t</span>
                <span class="sr-only">Show this route</span>
              </button>
            </li>
          {/each}
        </ol>
      {/if}
      {#if summary}
        <a class="walkthrough" href={pairLink(summary.demo_pair)}>
          <span>Worked example</span>
          A pair where the model names the likely clerical slip
        </a>
      {/if}
    </aside>
  </div>
</section>

<style>
  .hero { padding: 64px 0 8px; display: grid; justify-items: start; }
  .figure {
    display: block; margin-top: 30px; color: var(--orange); text-decoration: none;
    font-stretch: 125%; font-weight: 800; letter-spacing: -0.045em; line-height: .9;
    font-size: clamp(3.6rem, 11.5vw, 10.5rem);
  }
  .figure:hover { color: var(--orange-ink); }
  h1 { margin-top: 14px; max-width: 22ch; font-size: clamp(1.7rem, 3.4vw, 2.9rem); font-weight: 700; }
  .lede { margin-top: 22px; max-width: 64ch; color: var(--slate); font-size: 1.08rem; }

  .balance { width: 100%; margin-top: 48px; }
  .bar { display: flex; gap: 4px; height: 58px; }
  .segment { display: block; min-width: 8px; border-radius: 10px; transform-origin: left center; animation: grow .9s cubic-bezier(.2, .7, .1, 1) both; animation-delay: calc(var(--i) * 140ms + 150ms); transition: filter .15s; }
  .segment:hover { filter: brightness(1.12); }
  .segment.confirmed { background: var(--verdigris); }
  .segment.conflict { background: repeating-linear-gradient(-45deg, var(--sand) 0 7px, color-mix(in srgb, var(--sand) 70%, var(--base)) 7px 10px); }
  .segment.unconfirmed { background: var(--orange); }
  @keyframes grow { from { transform: scaleX(0); opacity: .2; } to { transform: scaleX(1); opacity: 1; } }

  .readout { display: grid; grid-template-columns: repeat(3, max-content); gap: 18px clamp(32px, 6vw, 88px); margin-top: 22px; }
  .reading { min-width: 0; display: grid; gap: 4px; text-decoration: none; }
  .reading .label { display: inline-flex; align-items: center; gap: 8px; color: var(--slate); font-size: .92rem; }
  .reading .label::before { content: ''; width: 10px; height: 10px; border-radius: 3px; flex: none; }
  .reading.confirmed .label::before { background: var(--verdigris); }
  .reading.conflict .label::before { background: var(--sand); }
  .reading.unconfirmed .label::before { background: var(--orange); }
  .reading strong { font-stretch: 112%; font-size: clamp(1.4rem, 2.6vw, 2.15rem); font-weight: 700; letter-spacing: -0.02em; line-height: 1.1; }
  .reading.unconfirmed strong { color: var(--orange); }
  .reading .share { font-size: .84rem; color: var(--dim); }
  .reading:hover strong { text-decoration: underline; text-decoration-thickness: 1px; text-underline-offset: 6px; }
  .total { margin-top: 22px; padding-top: 18px; border-top: 1px solid var(--fine); color: var(--slate); font-size: .94rem; }
  .total a { color: var(--paper); }

  .hero-loading { display: grid; gap: 18px; width: 100%; margin-top: 30px; }
  .hero-loading i { display: block; height: 30px; border-radius: 10px; background: var(--deck); animation: pulse 1.4s ease-in-out infinite; }
  .hero-loading i:first-child { height: 140px; width: 60%; }
  .hero-loading i:nth-child(2) { width: 80%; }
  .hero-loading i:last-child { height: 58px; }
  @keyframes pulse { 50% { opacity: .5; } }

  .routes { margin-top: 88px; }
  .route-heading { display: flex; align-items: end; justify-content: space-between; gap: 24px; margin-bottom: 20px; }
  .route-heading p { margin-top: 8px; max-width: 60ch; }
  .route-grid { display: grid; grid-template-columns: minmax(0, 2.3fr) minmax(290px, 1fr); border: 1px solid var(--fine); border-radius: var(--radius-panel); overflow: hidden; background: var(--deck); }
  .cartography { min-width: 0; display: grid; grid-template-rows: 1fr auto; position: relative; }

  .filters { position: absolute; z-index: 2; top: 14px; left: 14px; display: flex; gap: 2px; padding: 4px; border-radius: 999px; background: color-mix(in srgb, var(--base) 82%, transparent); border: 1px solid var(--seam); backdrop-filter: blur(8px); }
  .filters button { padding: 6px 14px; background: transparent; border: 0; border-radius: 999px; font-size: .86rem; color: var(--slate); min-height: 32px; transition: color .15s, background-color .15s; }
  .filters button:hover { color: var(--paper); }
  .filters button[aria-pressed='true'] { color: var(--base); background: var(--paper); }
  .filters button.unconfirmed[aria-pressed='true'] { background: var(--orange); }
  .filters button.confirmed[aria-pressed='true'] { background: var(--verdigris); }
  .filters button.conflict[aria-pressed='true'] { background: var(--sand); }

  .legend { display: flex; flex-wrap: wrap; gap: 6px 22px; border-top: 1px solid var(--fine); padding: 12px 16px; color: var(--slate); font-size: .82rem; }
  .legend span { display: inline-flex; gap: 8px; align-items: center; }
  .line { width: 20px; border-top: 2px solid; }
  .line.confirmed { border-color: var(--verdigris); }
  .line.conflict { border-top-style: dashed; border-color: var(--sand); }
  .line.unconfirmed { border-color: var(--orange); width: 10px; margin-right: 10px; box-shadow: 0 0 6px var(--orange); }

  aside { display: flex; flex-direction: column; border-left: 1px solid var(--fine); min-width: 0; }
  .review-head { display: flex; justify-content: space-between; align-items: baseline; gap: 6px 12px; padding: 18px 20px 14px; border-bottom: 1px solid var(--fine); }
  .review-head a { font-size: .86rem; color: var(--slate); }
  .selection, .side-state { padding: 20px; }
  .side-state { color: var(--slate); }
  .ends { margin-top: 16px; display: grid; gap: 0; border: 1px solid var(--fine); border-radius: var(--radius-inner); }
  .ends > div { padding: 14px 16px; display: grid; gap: 4px; }
  .ends > div + div { border-top: 2px dashed var(--seam); }
  .end-label { font-size: .8rem; color: var(--dim); }
  .ends p { font-weight: 600; line-height: 1.3; overflow-wrap: anywhere; }
  .ends strong { font-stretch: 112%; font-size: 1.35rem; font-weight: 700; }
  .selected-actions { margin-top: 18px; }
  ol { padding: 0; margin: 0; list-style: none; }
  li { border-bottom: 1px solid var(--fine); }
  .route-pick { width: 100%; min-width: 0; display: grid; grid-template-columns: minmax(0, 1fr) auto; align-items: center; column-gap: 14px; row-gap: 3px; border: 0; text-align: left; padding: 14px 20px; background: none; transition: background-color .12s; }
  .route-pick:hover { background: var(--deck-raised); }
  .route-pick:focus-visible { outline-offset: -3px; }
  .route-names { font-weight: 600; font-size: .95rem; line-height: 1.25; overflow-wrap: anywhere; }
  .destination { grid-row: 2; color: var(--slate); font-size: .84rem; line-height: 1.3; }
  .route-amount { grid-area: 1 / 2 / span 2; white-space: nowrap; font-weight: 650; font-size: .95rem; }
  .walkthrough { display: grid; gap: 2px; margin-top: auto; padding: 16px 20px; border-top: 1px solid var(--fine); text-decoration: none; font-size: .9rem; color: var(--slate); transition: background-color .12s; }
  .walkthrough span { color: var(--paper); font-weight: 600; }
  .walkthrough:hover { background: var(--deck-raised); }

  @media (max-width: 900px) {
    .route-grid { grid-template-columns: minmax(0, 1fr); }
    aside { border-left: 0; border-top: 1px solid var(--fine); }
    .readout { grid-template-columns: max-content; }
  }
  @media (max-width: 620px) {
    .hero { padding-top: 36px; }
    .figure { margin-top: 22px; }
    .lede { font-size: 1rem; }
    .balance { margin-top: 34px; }
    .bar { height: 42px; }
    .routes { margin-top: 60px; }
    .route-heading { align-items: stretch; flex-direction: column; gap: 14px; }
    .filters { position: static; margin: 10px; border-radius: 999px; justify-content: space-between; }
    .filters button { padding: 6px 8px; font-size: .8rem; flex: 1; }
    .cartography { grid-template-rows: auto 1fr auto; }
  }
</style>
