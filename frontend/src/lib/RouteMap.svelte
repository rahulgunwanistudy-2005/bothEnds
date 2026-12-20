<script>
  import { onMount } from 'svelte';
  import 'maplibre-gl/dist/maplibre-gl.css';
  import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?url';
  let { group, selected, onpick } = $props();
  let element;
  let map = $state.raw(null);
  let phase = $state('loading');
  let boundary;
  const layerIds = ['quiet-routes', 'conflict-routes', 'open-routes', 'endpoints'];
  const groupLayers = [['quiet-routes', 'confirmed'], ['conflict-routes', 'conflict'], ['open-glow', 'unconfirmed'], ['open-routes', 'unconfirmed']];

  const routeColor = ['match', ['get', 'group'], 'unconfirmed', '#ff7b22', 'conflict', '#d4c08e', '#6cc3ae'];
  const filterFor = (value) => ['==', ['get', 'group'], value];
  const fit = (instance) => instance.fitBounds([[-124.8, 24.4], [-66.6, 49.5]], {
    padding: {top: 24, right: 22, bottom: 24, left: 22}, duration: 0
  });
  const view = (region) => {
    if (!map) return;
    if (region === 'lower') fit(map);
    if (region === 'alaska') map.fitBounds([[-179, 50], [-129, 71.8]], {padding: 33, duration: 0});
    if (region === 'hawaii') map.fitBounds([[-161, 18.8], [-154.5, 22.5]], {padding: 33, duration: 0});
    if (region === 'territories') map.fitBounds([[-68, 17.4], [-64.2, 19]], {padding: 33, duration: 0});
    if (region === 'pacific') map.fitBounds([[142.8, 12.9], [147, 20.8]], {padding: 33, duration: 0});
  };

  onMount(() => {
    let active = true;
    let instance;
    Promise.all([import('maplibre-gl'), fetch('/_atlas.json').then((r) => {
      if (!r.ok) throw new Error('Basemap unavailable');
      return r.json();
    }), fetch('/api/routes').then((r) => {
      if (!r.ok) throw new Error('Routes unavailable');
      return r.json();
    })]).then(([lib, states, routes]) => {
      if (!active) return;
      lib.setWorkerUrl(workerUrl);
      lib.setWorkerCount(2);
      instance = new lib.Map({
        container: element,
        attributionControl: false,
        dragRotate: false,
        pitchWithRotate: false,
        scrollZoom: false,
        minZoom: 1,
        maxZoom: 12,
        style: {
          version: 8,
          sources: { states: { type: 'geojson', data: states }, routes: { type: 'geojson', data: routes } },
          layers: [
            { id: 'water', type: 'background', paint: { 'background-color': '#0a181d' } },
            { id: 'land', type: 'fill', source: 'states', paint: { 'fill-color': '#132a31' } },
            { id: 'state-borders', type: 'line', source: 'states', paint: { 'line-color': '#25434c', 'line-width': .8 } },
            { id: 'quiet-routes', type: 'line', source: 'routes', filter: filterFor('confirmed'), layout: { 'line-cap': 'round' },
              paint: { 'line-color': '#6cc3ae', 'line-opacity': .5, 'line-width': 1.1 } },
            { id: 'conflict-routes', type: 'line', source: 'routes', filter: filterFor('conflict'),
              paint: { 'line-color': '#d4c08e', 'line-opacity': .62, 'line-width': 1.2, 'line-dasharray': [3, 2.5] } },
            { id: 'open-glow', type: 'line', source: 'routes', filter: filterFor('unconfirmed'), layout: { 'line-cap': 'round' },
              paint: { 'line-color': '#ff7b22', 'line-opacity': .28, 'line-width': 7, 'line-blur': 5 } },
            { id: 'open-routes', type: 'line', source: 'routes', filter: filterFor('unconfirmed'), layout: { 'line-cap': 'round' },
              paint: { 'line-color': '#ff7b22', 'line-opacity': .95, 'line-width': 1.8 } },
            { id: 'endpoints', type: 'circle', source: 'routes', filter: ['==', ['geometry-type'], 'Point'],
              paint: { 'circle-radius': ['match', ['get', 'group'], 'unconfirmed', 3, 2.3], 'circle-color': routeColor, 'circle-opacity': .9,
                       'circle-stroke-color': '#0a181d', 'circle-stroke-width': 1 } },
            { id: 'selected-glow', type: 'line', source: 'routes', filter: ['==', ['get', 'pair_id'], -1], layout: { 'line-cap': 'round' },
              paint: { 'line-color': routeColor, 'line-width': 12, 'line-opacity': .3, 'line-blur': 6 } },
            { id: 'selected-route', type: 'line', source: 'routes', filter: ['==', ['get', 'pair_id'], -1], layout: { 'line-cap': 'round' },
              paint: { 'line-color': '#e9efec', 'line-width': 3 } }
          ]
        }
      });
      instance.addControl(new lib.NavigationControl({ showCompass: false }), 'bottom-right');
      instance.touchZoomRotate.disableRotation();
      instance.on('load', () => {
        if (!active) return;
        fit(instance);
        map = instance;
        if (boundary?.value !== 'lower') view(boundary?.value);
        phase = routes.features.length ? 'ready' : 'empty';
      });
      instance.on('error', () => { if (active && phase === 'loading') phase = 'error'; });
      instance.on('mousemove', (event) => {
        if (phase !== 'ready') return;
        const { x, y } = event.point;
        instance.getCanvas().style.cursor = instance.queryRenderedFeatures([[x - 5, y - 5], [x + 5, y + 5]], { layers: layerIds }).length ? 'pointer' : '';
      });
      instance.on('click', (event) => {
        if (phase !== 'ready') return;
        const { x, y } = event.point;
        const hit = instance.queryRenderedFeatures([[x - 5, y - 5], [x + 5, y + 5]], { layers: layerIds })[0];
        if (hit) onpick(hit.properties);
      });
    }).catch(() => { if (active) phase = 'error'; });
    return () => { active = false; instance?.remove(); };
  });

  $effect(() => {
    if (!map) return;
    for (const [id, kind] of groupLayers) {
      map.setLayoutProperty(id, 'visibility', group === 'all' || group === kind ? 'visible' : 'none');
    }
    const point = ['==', ['geometry-type'], 'Point'];
    map.setFilter('endpoints', group === 'all' ? point : ['all', point, filterFor(group)]);
    map.setFilter('selected-route', ['==', ['get', 'pair_id'], selected ?? -1]);
    map.setFilter('selected-glow', ['==', ['get', 'pair_id'], selected ?? -1]);
  });
</script>

<div class="map-frame">
  <div class="map" role="region" aria-label="Map of reported facility pairs" bind:this={element}></div>
  <div class="map-tools">
    <label class="map-region">
      <span class="sr-only">Map region</span>
      <select bind:this={boundary} onchange={(event) => view(event.currentTarget.value)} disabled={phase === 'loading' || phase === 'error'}>
        <option value="lower">Contiguous U.S.</option>
        <option value="alaska">Alaska</option>
        <option value="hawaii">Hawaii</option>
        <option value="territories">Puerto Rico and U.S. Virgin Islands</option>
        <option value="pacific">Guam and Northern Mariana Islands</option>
      </select>
    </label>
  </div>
  {#if phase === 'loading'}
    <p class="map-message" role="status">Loading routes…</p>
  {:else if phase === 'error'}
    <p class="map-message" role="status">The map did not load. Use the route list or open the records.</p>
  {:else if phase === 'empty'}
    <p class="map-message" role="status">This release has no geocoded routes. Open the records to compare facilities.</p>
  {/if}
  <span class="attribution">EPA RCRAInfo / U.S. Census</span>
</div>

<style>
  .map-frame { isolation: isolate; position: relative; min-height: 520px; height: 100%; background: #0a181d; }
  .map { position: absolute; inset: 0; }
  .map-tools { position: absolute; z-index: 1; top: 14px; right: 14px; }
  .map-region select { font-size: .84rem; min-height: 34px; padding-block: 5px; max-width: 190px; background-color: color-mix(in srgb, var(--base) 82%, transparent); backdrop-filter: blur(8px); }
  .map-message { position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%); width: max-content; max-width: calc(100% - 30px); background: var(--deck); color: var(--slate); padding: 12px 16px; border: 1px solid var(--seam); border-radius: var(--radius-inner); }
  .attribution { position: absolute; bottom: 8px; left: 12px; color: var(--dim); font-size: .72rem; pointer-events: none; }
  :global(.maplibregl-ctrl-group) { border-radius: 12px !important; background: var(--deck) !important; border: 1px solid var(--seam); box-shadow: none !important; overflow: hidden; }
  :global(.maplibregl-ctrl-group button + button) { border-top: 1px solid var(--seam) !important; }
  :global(.maplibregl-ctrl-group button .maplibregl-ctrl-icon) { filter: invert(1) brightness(1.4); }
  :global(.maplibregl-ctrl-group button:hover) { background: var(--deck-raised) !important; }
  @media (max-width: 620px) { .map-frame { min-height: 340px; } .map-tools { top: auto; bottom: 34px; right: auto; left: 12px; } }
</style>
