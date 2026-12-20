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
              <small>{item.facility_id} {item.state}</small>
            </a></li>
          {/each}
        </ul>
      {/if}
    </div>
  {/if}
</div>

<style>
  .search { position: relative; width: min(320px, 100%); }
  .search-label { display: block; font-size: .86rem; font-weight: 650; margin-bottom: 4px; }
  input { width: 100%; min-height: 41px; border: 1px solid #a8b0a4; background: var(--sheet); padding: 8px 12px; color: var(--ink); border-radius: 0; }
  .results { position: absolute; z-index: 8; inset: 100% 0 auto; background: var(--sheet); border: 1px solid var(--rule); box-shadow: 0 4px 8px #222e281a; max-height: 330px; overflow: auto; }
  ul { padding: 0; margin: 0; list-style: none; }
  li + li { border-top: 1px solid var(--fine); }
  a, p { display: block; padding: 9px 11px; }
  a:focus-visible { outline-offset: -3px; }
  small { color: var(--muted); display: block; }
</style>
