<script>
  import { page } from '$app/state';
  import '@fontsource/barlow-condensed/latin-600.css';
  import '@fontsource/barlow-condensed/latin-700.css';
  import '@fontsource-variable/source-sans-3';
  import '../app.css';
  import Brand from '$lib/Brand.svelte';

  let { children } = $props();
</script>

<a class="skip" href="#main">Skip to content</a>
<header class="header">
  <div class="shell header-inner">
    <a href="/" class="brand" aria-label="Both Ends overview"><Brand /></a>
    <nav aria-label="Main">
      <a href="/" aria-current={page.url.pathname === '/' ? 'page' : undefined}>Overview</a>
      <a href="/ledger" aria-current={page.url.pathname === '/ledger' ? 'page' : undefined}>Records</a>
      <a href="/method" aria-current={page.url.pathname === '/method' ? 'page' : undefined}>Method</a>
    </nav>
  </div>
</header>
<main id="main" class="shell" tabindex="-1">
  {@render children()}
</main>
<footer class="shell footer">
  <span>Both Ends <span class="subtle">/</span> EPA Biennial Report</span>
  <a href="https://rcrapublic.epa.gov/rcra-hwip/data-access/csv-downloads">Federal data source <span aria-hidden="true">↗</span></a>
</footer>
