let refreshing = false;
async function refreshDirectory() {
  if (refreshing) return;
  refreshing = true;
  const target = document.getElementById('directory-status');
  try {
    const [statusResponse, feedResponse] = await Promise.all([
      fetch('status.json', {cache: 'no-store'}), fetch('feed.json', {cache: 'no-store'})
    ]);
    if (!statusResponse.ok || !feedResponse.ok) throw new Error('unavailable');
    const status = await statusResponse.json();
    const bytes = await feedResponse.arrayBuffer();
    const digest = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', bytes)), b => b.toString(16).padStart(2,'0')).join('');
    if (status.version !== 'ailee-directory-status/1' || digest !== status.public_feed_sha256) throw new Error('inconsistent deployment');
    const now = Math.floor(Date.now()/1000);
    const active = JSON.parse(new TextDecoder().decode(bytes)).filter(r => r.body.listing.entry.opt_in === true && r.body.listing.entry.expires_at > now);
    const providers = active.filter(r => r.body.listing.kind === 'provider').length;
    const free = active.filter(r => {
      const {body} = r, {entry,kind} = body.listing;
      return kind === "provider" && body.version === "ailee-service-listing/1" &&
        body.network === "mainnet" && body.issued_at <= now &&
        /^[a-f0-9]{64}$/.test(body.issuer_key) && body.issuer_key === entry.provider_id &&
        entry.capacity > 0 && Array.isArray(entry.offers) && entry.offers.length &&
        entry.offers.every(o => o.quote_sat === 0);
    });
    const requests = active.filter(r => r.body.listing.kind === 'request').length;
    document.getElementById('free-providers').textContent = free.length
      ? free.map(({body:b}) => {
          const e = b.listing.entry;
          return `${e.offers.map(o => o.driver).join(", ")} · 0 sat required · capacity ${e.capacity} · expires ${new Date(e.expires_at*1000).toISOString()}\n${b.issuer_key}`;
        }).join("\n\n")
      : "No active all-free provider listings in this observation. Private pairs remain separate.";
    target.textContent = `${providers} active provider listing(s) • ${requests} active request listing(s) • directory rebuilt ${new Date(status.generated_at*1000).toISOString()}. Feed and status bytes agree; signatures and trust still require your verifier.`;
  } catch (_) {
    document.getElementById('free-providers').textContent = 'Free listings unavailable. No connectivity check performed.';
    target.textContent = 'Directory status unavailable or inconsistent. Refresh or verify the feed independently before using it.';
  } finally {
    refreshing = false;
  }
}
refreshDirectory();
setInterval(refreshDirectory, 60000);
