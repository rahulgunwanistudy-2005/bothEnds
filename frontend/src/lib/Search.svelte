<script>
  import { facilityLink, get } from './data.js';
  let term = $state('');
  let results = $state([]);
  let phase = $state('idle');
  let showing = $state(false);
  let timeout;
  let revision = 0;

  function input() {
    clearTimeout(timeout);
    const q = term.trim();
    const current = ++revision;
    if (!q) {
      results = [];
      showing = false;
      phase = 'idle';
      return;
    }
    showing = true;
    phase = 'loading';
    timeout = setTimeout(async () => {
      try {
        const data = await get(`/api/facilities?q=${encodeURIComponent(q)}`);
        if (current === revision) {
          results = data;
          phase = 'ready';
        }
      } catch {
        if (current === revision) phase = 'error';
      }
    }, 160);
  }
</script>

<svelte:window onkeydown={(event) => { if (event.key === 'Escape') showing = false; }} />

<div class="search" role="search">
  <label for="facility-search" class="search-label">Find a facility</label>
  <input id="facility-search" type="search" placeholder="Facility name or EPA ID" autocomplete="off"
         bind:value={term} oninput={input} onfocus={() => { if (term.trim()) showing = true; }} />
  {#if showing}
    <div class="results">
      {#if phase === 'loading'}
        <p role="status">Searching records…</p>
      {:else if phase === 'error'}
        <p role="status">Search could not load. Try entering the name or EPA ID again.</p>
      {:else if !results.length}
        <p role="status">No facilities match “{term}”.</p>
      {:else}
        <ul aria-label="Matching facilities">
          {#each results as item (item.facility_id)}
            <li><a href={facilityLink(item.facility_id)}>{item.handler_name}
              <small>{item.facility_id}{item.location_city ? `, ${item.location_city}` : ''}{item.state ? `, ${item.state}` : ''}</small>
            </a></li>
          {/each}
        </ul>
      {/if}
    </div>
  {/if}
</div>

<style>
  .search { position: relative; width: min(360px, 100%); }
  .search-label { display: block; font-size: .84rem; color: var(--slate); margin-bottom: 6px; }
  input { width: 100%; min-height: 44px; border: 1px solid var(--seam); border-radius: 999px; background: var(--deck); padding: 9px 18px 9px 42px; color: var(--paper);
    background-image: radial-gradient(circle at 50% 50%, transparent 4.5px, var(--slate) 5px, var(--slate) 6.3px, transparent 6.8px);
    background-size: 16px 16px; background-position: 16px 50%; background-repeat: no-repeat; transition: border-color .15s; }
  input::placeholder { color: var(--dim); }
  input:hover { border-color: var(--slate); }
  input:focus-visible { outline: 0; border-color: var(--paper); }
  .results { position: absolute; z-index: 8; inset: calc(100% + 6px) 0 auto; background: var(--deck-raised); border: 1px solid var(--seam); border-radius: 14px; box-shadow: 0 18px 40px -12px #00000099; max-height: 340px; overflow: auto; }
  ul { padding: 6px; margin: 0; list-style: none; }
  a, p { display: block; padding: 10px 12px; }
  p { color: var(--slate); }
  a { text-decoration: none; border-radius: 9px; font-weight: 560; font-size: .94rem; }
  a:hover { background: var(--seam); }
  a:focus-visible { outline-offset: -2px; }
  small { color: var(--slate); display: block; font-weight: 400; margin-top: 2px; font-variant-numeric: tabular-nums; }
</style>
