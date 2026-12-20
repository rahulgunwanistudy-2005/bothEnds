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

  const routeColor = ['match', ['get', 'group'], 'unconfirmed', '#a43d2b', 'conflict', '#52675b', '#83948a'];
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
            { id: 'water', type: 'background', paint: { 'background-color': '#e6ebe5' } },
            { id: 'land', type: 'fill', source: 'states', paint: { 'fill-color': '#f5f4ea' } },
            { id: 'state-borders', type: 'line', source: 'states', paint: { 'line-color': '#b7c1b7', 'line-width': .85 } },
            { id: 'quiet-routes', type: 'line', source: 'routes', filter: filterFor('confirmed'),
              paint: { 'line-color': '#83948a', 'line-opacity': .48, 'line-width': 1.05 } },
            { id: 'conflict-routes', type: 'line', source: 'routes', filter: filterFor('conflict'),
              paint: { 'line-color': '#52675b', 'line-opacity': .55, 'line-width': 1.15, 'line-dasharray': [3, 3] } },
            { id: 'open-routes', type: 'line', source: 'routes', filter: filterFor('unconfirmed'),
              paint: { 'line-color': '#a43d2b', 'line-opacity': .81, 'line-width': 1.6 } },
            { id: 'endpoints', type: 'circle', source: 'routes', filter: ['==', ['geometry-type'], 'Point'],
              paint: { 'circle-radius': ['match', ['get', 'group'], 'unconfirmed', 2.6, 2.1], 'circle-color': routeColor, 'circle-opacity': .72 } },
            { id: 'selected-route', type: 'line', source: 'routes', filter: ['==', ['get', 'pair_id'], -1],
              paint: { 'line-color': routeColor, 'line-width': 3.5 } }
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
    for (const [id, kind] of [['quiet-routes', 'confirmed'], ['conflict-routes', 'conflict'], ['open-routes', 'unconfirmed']]) {
      map.setLayoutProperty(id, 'visibility', group === 'all' || group === kind ? 'visible' : 'none');
    }
    const point = ['==', ['geometry-type'], 'Point'];
    map.setFilter('endpoints', group === 'all' ? point : ['all', point, filterFor(group)]);
    map.setFilter('selected-route', ['==', ['get', 'pair_id'], selected ?? -1]);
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
  .map-frame { isolation: isolate; position: relative; min-height: 430px; height: 100%; background: var(--map-water); }
  .map { position: absolute; inset: 0; }
  .map-tools { position: absolute; z-index: 1; top: 11px; left: 11px; }
  .map-region select { padding: 5px 22px 5px 7px; font-size: .83rem; background: var(--sheet); border: 1px solid #a9b3a8; color: var(--ink); max-width: 155px; }
  .map-message { position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%); width: max-content; max-width: calc(100% - 30px); background: var(--sheet); padding: 10px 14px; border: 1px solid var(--rule); }
  .attribution { position: absolute; bottom: 6px; left: 8px; color: #454e47; font-size: .7rem; pointer-events: none; }
  :global(.maplibregl-ctrl-group) { border-radius: 0; }
  @media (max-width: 620px) { .map-frame { min-height: 320px; } }
</style>
