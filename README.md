# uralmash-fuel-bot

Cloudflare Workers migration.

- Entry point: `src/index.js`
- Configuration: `wrangler.jsonc`
- Required Worker bindings: KV namespace `STATE`
- Required environment variables: `BOT_TOKEN`, `OWNER_ID`, `WEBHOOK_SECRET`, `SETUP_SECRET`
- Scheduled fuel monitoring: every 5 minutes.

Deploy this branch (`cloudflare-migration`) from Cloudflare Workers Builds.