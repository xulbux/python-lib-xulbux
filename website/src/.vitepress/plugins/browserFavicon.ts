import { inBrowser } from 'vitepress';
import { onUnmounted } from 'vue';

/** Keep the `<link rel="icon">` matching the browser's `prefers-color-scheme` ordered last for live updates across all browsers. */
export function setupBrowserFavicon(): void {
  if (!inBrowser) {
    return;
  }

  const darkSchemeQuery = globalThis.matchMedia('(prefers-color-scheme: dark)');

  function syncFaviconOrder(): void {
    const targetScheme = darkSchemeQuery.matches ? 'dark' : 'light';
    const matchingLink = document.querySelector<HTMLLinkElement>(
      `link[rel="icon"][media*="${targetScheme}"]`
    );
    matchingLink?.parentNode?.append(matchingLink);
  }

  syncFaviconOrder();
  darkSchemeQuery.addEventListener('change', syncFaviconOrder);
  onUnmounted(() => {
    darkSchemeQuery.removeEventListener('change', syncFaviconOrder);
  });
}
