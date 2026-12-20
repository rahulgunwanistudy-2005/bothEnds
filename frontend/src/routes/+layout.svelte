<script>
  import { page } from '$app/state';
  import '@fontsource-variable/archivo/wdth.css';
  import '../app.css';
  import Brand from '$lib/Brand.svelte';

  let { children } = $props();
  const links = [['/', 'Overview'], ['/ledger', 'Records'], ['/method', 'Method']];
</script>

<a class="skip" href="#main">Skip to content</a>
<header class="header">
  <div class="shell header-inner">
    <a href="/" class="brand" aria-label="Both Ends overview"><Brand /></a>
    <nav aria-label="Main">
      {#each links as [href, label]}
        <a {href} aria-current={page.url.pathname === href ? 'page' : undefined}>{label}</a>
      {/each}
    </nav>
  </div>
</header>
<main id="main" class="shell" tabindex="-1">
  {@render children()}
</main>
<footer class="shell footer">
  <span>Both Ends compares public records from the EPA Biennial Hazardous Waste Report.</span>
  <a href="https://rcrapublic.epa.gov/rcra-hwip/data-access/csv-downloads">EPA RCRAInfo downloads</a>
</footer>
