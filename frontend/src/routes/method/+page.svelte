<script>
  import { onMount } from 'svelte';
  import { get, ledgerLink, number } from '$lib/data.js';

  let summary = $state(null);
  let method = $state(null);
  let error = $state('');
  let strict = $derived(method?.answers.find((score) => !score.seeded) ?? method?.answers[0]);
  let seeded = $derived(method?.answers.find((score) => score.seeded));
  let command = $derived(method ? [
    'python -m scripts.precompute',
    method.national_input ? `--report /path/to/${method.report}` : '',
    method.answer_report ? `--answer-report /path/to/${method.answer_report}` : '',
    method.handlers ? `--handlers /path/to/${method.handlers}` : ''
  ].filter(Boolean).join(' ') : '');

  onMount(() => {
    Promise.all([get('/api/summary'), get('/api/method')]).then(([totals, details]) => {
      summary = totals;
      method = details;
    }).catch((reason) => { error = reason.message; });
  });
</script>

<svelte:head><title>Method | Both Ends</title></svelte:head>
<header class="page-heading">
  <a href="/" class="breadcrumb">Overview</a>
  <h1>How the records are compared</h1>
  <p class="subtle">Two EPA forms, one facility pair, one reporting cycle. Every figure here can be rebuilt from the public files.</p>
</header>

{#if error}
  <p role="alert" class="rule-box error">{error}</p>
{:else if !method || !summary || !strict}
  <p role="status" class="rule-box section">Loading validation results…</p>
{:else}
  <div class="method-grid">
    <section class="section" aria-labelledby="coverage">
      <h2 id="coverage">Reconciliation check</h2>
      <p class="score num"><a href={ledgerLink('confirmed')}>{summary.agreement_pct}%</a></p>
      <p><a href={ledgerLink('confirmed')}>{number(summary.within_10pct)} pairs</a> agree within 10% out of
        <a href={ledgerLink('two-sided')}>{number(summary.seen_by_both)} with positive tonnage on both forms</a>.</p>
      <p class="subtle">Published coverage: {summary.scope}, {summary.cycle} cycle. The national gate requires 50% agreement within 10%.</p>
      {#if method.national_input && !method.national_gate.passed}
        <p>National input reached {method.national_gate.agreement_pct}%. The release includes only states that cleared the gate.</p>
      {/if}
    </section>
    <section class="section" aria-labelledby="answer">
      <h2 id="answer">EPA answer key</h2>
      <p class="score num"><a href="#answer-rows">{strict.correct} / {strict.total}</a></p>
      <p>{strict.label}: {strict.abstained} abstentions, {strict.wrong} wrong, <a href="#candidate-ids">{number(strict.candidates)} candidate IDs</a>.</p>
      {#if seeded && seeded !== strict}
        <p class="subtle">With EPA’s known correct IDs added to the pool, {seeded.correct} resolved, {seeded.abstained} abstained and {seeded.wrong} were wrong ({seeded.candidates} candidates).</p>
      {/if}
    </section>
  </div>

  <section id="answer-rows" class="section method-section">
    <details>
      <summary>View the {strict.total} answer-key rows</summary>
      {#each method.answers.slice().reverse() as run}
        <h3>{run.seeded ? 'Candidate pool with EPA’s known correct IDs' : 'Observed receiver IDs only'}</h3>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th scope="col">Reported ID</th><th scope="col">EPA correction</th><th scope="col">Proposed ID</th><th scope="col">Result</th></tr></thead>
            <tbody>
              {#each run.rows as row (row.reported + row.expected)}
                <tr><td>{row.reported}</td><td>{row.expected}</td><td>{row.proposed ?? '—'}</td><td>{row.outcome}</td></tr>
              {/each}
            </tbody>
          </table>
        </div>
      {/each}
    </details>
    <p class="subtle">Appendix F, Attachment 1 of the EPA’s January 2025 National Capacity Assessment supplies the corrections. The starter transcription includes 58 cases and omits three with the same truncated ID printed twice. <a href={method.answer_source}>Open Appendix F</a></p>
  </section>

  <section id="candidate-ids" class="section method-section">
    <details>
      <summary>View the candidate receiver IDs</summary>
      {#each method.answers.slice().reverse() as run}
        <h3>{run.seeded ? 'Pool with EPA’s known correct IDs' : 'Observed receiver IDs only'}</h3>
        <p class="mono">{run.candidate_ids.join(', ')}</p>
      {/each}
    </details>
  </section>

  <section class="section method-section">
    <h2>Planted reporting errors</h2>
    <p>The original seeded test changes every pair for one facility at a time in the 2023 RI, NH and DE sample. The factor counts as recovered when its log₁₀ error is below 0.05.</p>
    <div class="table-wrap">
      <table class="data-table">
        <thead><tr><th scope="col">Partners</th><th scope="col" class="number">Trials</th><th scope="col" class="number">Side found</th><th scope="col" class="number">Factor recovered</th><th scope="col" class="number">Other flags</th></tr></thead>
        <tbody>
          {#each method.planted as row}
            <tr><th scope="row">{row.group}</th><td class="number">{row.trials}</td><td class="number">{row.found}</td><td class="number">{row.factor_ok}</td><td class="number">{row.false}</td></tr>
          {/each}
        </tbody>
      </table>
    </div>
    <p><a href="/api/planted.csv">Download all 300 trials (CSV)</a></p>
  </section>

  <section class="section method-section reading">
    <h2>What the comparison can establish</h2>
    <p>The ledger joins federal off-site GM rows and WR rows on shipper ID, receiver ID and report cycle. “Tons confirmed” sums shipper tons for pairs within 10%, using shipper tons as the denominator. “No matching receipt on record” sums shipper tons where the pair’s WR total is zero.</p>
    <p>The model estimates reporting offsets in each connected component of the two-sided trade graph. A published flag requires a factor beyond 10<sup>0.2</sup> in either direction and support from at least two independent partners. A flag is a hypothesis to check with the underlying filings. The app preserves the reported facility IDs.</p>
    <p>The Biennial Report aggregates site activity for a reporting year. Facility participation, report revisions, exclusions and ID differences all affect matching. Annual tonnage comparisons cannot establish custody of individual shipments. <a href="https://usepa.github.io/hwip/data/waste-report-faq/">Read the EPA reporting FAQ</a></p>
    <p>The interactive map shows up to 50 large geocoded pairs in each status. Coordinates come from the public EPA Handler export. Arcs show reporting relationships and approximate direction. The ledger contains the full published set.</p>
  </section>

  <section class="section method-section">
    <h2>Reproduce this release</h2>
    <p>Install <span class="mono">requirements-build.txt</span> and download the named EPA archives.</p>
    <pre><code>{command}</code></pre>
    <p>Run <code class="mono">python validate.py</code> for the original seeded benchmark and <code class="mono">python -m pytest -q</code> for engine tests.</p>
  </section>
{/if}

<style>
  .method-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
  .method-grid section { background: var(--deck); border: 1px solid var(--fine); border-radius: var(--radius-panel); padding: 26px 28px; display: grid; gap: 10px; align-content: start; }
  .method-grid h2 { margin: 0; font-size: 1.15rem; font-stretch: 112%; color: var(--slate); font-weight: 600; letter-spacing: -0.01em; }
  .score { font-stretch: 125%; font-weight: 800; font-size: clamp(3rem, 6vw, 4.8rem); letter-spacing: -0.04em; line-height: 1; margin: 4px 0 6px; }
  .score a { text-decoration: none; color: var(--verdigris); }
  .score a:hover { text-decoration: underline; text-decoration-thickness: 2px; }
  .method-section { border-top: 1px solid var(--fine); padding-top: 28px; margin-top: 40px; }
  .method-section p { margin: 12px 0; max-width: 76ch; }
  .method-section .table-wrap { margin-top: 14px; }
  details h3 { margin: 18px 0 10px; }
  details .mono { color: var(--slate); font-size: .88rem; line-height: 1.7; }
  pre { background: var(--deck); border: 1px solid var(--fine); border-radius: var(--radius-inner); padding: 18px 20px; white-space: pre-wrap; overflow-wrap: anywhere; font-size: .88rem; line-height: 1.6; color: var(--verdigris); }
  code.mono { font-size: .9em; padding: 2px 6px; background: var(--deck); border-radius: 6px; }
  @media(max-width: 620px) { .method-grid { grid-template-columns: 1fr; } .method-grid section { padding: 20px; } }
</style>
