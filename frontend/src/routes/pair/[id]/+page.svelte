<script>
  import { tick } from 'svelte';
  import { page } from '$app/state';
  import Evidence from '$lib/Evidence.svelte';
  import { facilityLink, get, status } from '$lib/data.js';
  import { inquiry } from '$lib/letter.js';

  let id = $derived(page.params.id);
  let data = $state(null);
  let failure = $state('');
  let showLetter = $state(false);
  let feedback = $state('');
  let letterText = $state('');
  let editor = $state();
  let letterButton = $state();
  let pair = $derived(data?.pair);
  let pairFindings = $derived(pair?.status === 'conflict'
    ? data.findings.filter((finding) => finding.evidence.includes(pair.pair_id)) : []);

  $effect(() => {
    let live = true;
    data = null;
    failure = '';
    showLetter = false;
    feedback = '';
    letterText = '';
    get(`/api/pair/${encodeURIComponent(id)}`).then(async (value) => {
      if (!live) return;
      data = value;
      await tick();
      const hash = page.url.hash.slice(1);
      if (hash === 'gm' || hash === 'wr') document.getElementById(hash)?.scrollIntoView();
    }).catch((error) => { if (live) failure = error.message; });
    return () => { live = false; };
  });

  async function openLetter() {
    if (!letterText) letterText = inquiry(pair, data.evidence);
    showLetter = true;
    await tick();
    editor?.focus();
    editor?.setSelectionRange(0, 0);
    if (editor) editor.scrollTop = 0;
  }

  async function closeLetter() {
    showLetter = false;
    feedback = '';
    await tick();
    letterButton?.focus();
  }

  async function copy() {
    try {
      await navigator.clipboard.writeText(letterText);
      feedback = 'Draft copied.';
    } catch {
      editor?.focus();
      editor?.select();
      feedback = 'Text selected. Use your keyboard’s copy command.';
    }
  }

  function download() {
    const url = URL.createObjectURL(new Blob([letterText], {type: 'text/plain;charset=utf-8'}));
    const link = document.createElement('a');
    link.href = url;
    link.download = `both-ends-${pair.report_cycle}-pair-${id}.txt`;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    feedback = 'Draft downloaded.';
  }
</script>

<svelte:head><title>Record pair {id} | Both Ends</title></svelte:head>
<header class="page-heading">
  {#if pair?.shipper_id}
    <a class="breadcrumb" href={facilityLink(pair.shipper_id)}>Shipper facility</a>
  {:else}
    <a class="breadcrumb" href="/ledger">All records</a>
  {/if}
  <h1>Both records for one route</h1>
  {#if pair}
    <p class="meta"><span class="status" class:accent={pair.no_matching_receipt} class:disagree={pair.status === 'conflict'}>{status(pair.status)}</span>
      <span class="subtle">{pair.report_cycle} cycle, record pair {id}</span>
    </p>
    <div class="toolbar">
      <button class="button" onclick={openLetter} bind:this={letterButton} aria-expanded={showLetter} aria-controls="draft">Draft inquiry</button>
      <a class="button outline" href={`/api/pair/${id}/rows.csv`}>Download federal rows (CSV)</a>
    </div>
  {/if}
</header>

{#if failure}
  <p class="rule-box error" role="alert">{failure}</p>
{:else if !pair}
  <p class="rule-box section" role="status">Loading the federal rows…</p>
{:else}
  {#if showLetter}
    <section id="draft" class="section rule-box draft" aria-labelledby="draft-heading">
      <h2 id="draft-heading">Draft inquiry</h2>
      <label class="sr-only" for="draft-editor">Editable inquiry text</label>
      <textarea id="draft-editor" bind:this={editor} bind:value={letterText} rows="13" spellcheck="false"></textarea>
      <div class="toolbar">
        <button class="button" onclick={copy}>Copy draft</button>
        <button class="button outline" onclick={download}>Download draft</button>
        <button class="button outline" onclick={closeLetter}>Close draft</button>
        <span role="status">{feedback}</span>
      </div>
    </section>
  {/if}
  {#if pair.no_matching_receipt}
    <p class="rule-box section">{pair.receiver_filed ? 'The receiver reported WR records in this release. None shows positive received tons for this pair.' : 'This release shows no federal WR filing from the receiver. The comparison has no partner record for this pair.'}</p>
  {:else if pair.status === 'conflict' && !pairFindings.length}
    <p class="rule-box section"><strong>Abstained.</strong> The records disagree, and the partner comparisons give insufficient evidence to attribute this pair’s difference to one side.</p>
  {/if}
  <div class="evidence perforated">
    <Evidence {pair} form="GM" rows={data.evidence.filter((row) => row.br_form === 'GM')}
      finding={pairFindings.find((item) => item.side === 'shipper')} />
    <Evidence {pair} form="WR" rows={data.evidence.filter((row) => row.br_form === 'WR')}
      finding={pairFindings.find((item) => item.side === 'receiver')} />
  </div>
  <p class="subtle note">Data record numbers count CSV records after the header. The download includes every column EPA published for these records.</p>
{/if}
<style>
  .meta { display: flex; flex-wrap: wrap; align-items: center; gap: 6px 18px; }
  .evidence { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 28px; margin-top: 26px; }
  .evidence::before { top: 24px; bottom: 24px; }
  .note { margin-top: 14px; font-size: .88rem; }
  .draft { border-color: var(--seam); }
  .draft h2 { margin-bottom: 14px; }
  .draft textarea { width: 100%; min-height: 300px; padding: 16px 18px; border: 1px solid var(--seam); border-radius: var(--radius-inner); background: var(--base); color: var(--paper); line-height: 1.6; font-size: .9rem; resize: vertical; font-family: ui-monospace, 'SF Mono', Menlo, monospace; }
  .draft textarea:focus-visible { outline: 0; border-color: var(--slate); }
  .draft .toolbar { margin-top: 12px; }
  .draft [role='status'] { color: var(--verdigris); font-size: .9rem; }
  @media (max-width: 760px) { .evidence { grid-template-columns: minmax(0, 1fr); gap: 16px; } .evidence::before { display: none; } }
</style>
