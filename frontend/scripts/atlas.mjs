import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { feature } from 'topojson-client';

const require = createRequire(import.meta.url);
const topology = JSON.parse(readFileSync(require.resolve('us-atlas/states-10m.json'), 'utf8'));
const states = feature(topology, topology.objects.states);
for (const item of states.features) {
  const round = (coords) => typeof coords[0] === 'number'
    ? coords.map((value) => Math.round(value * 10000) / 10000)
    : coords.map(round);
  item.geometry.coordinates = round(item.geometry.coordinates);
}
mkdirSync(new URL('../static/', import.meta.url), { recursive: true });
writeFileSync(new URL('../static/_atlas.json', import.meta.url), JSON.stringify(states));
