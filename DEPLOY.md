# Deploying the hosted site

The hosted version runs in three places:

| Part | Service | What it does |
|---|---|---|
| Website and UI (Next.js) | Vercel | Public pages, SEO, sign-in screens, the tools |
| Accounts | Supabase | Google, GitHub and email + password sign-in |
| API (FastAPI, ffmpeg, tesseract) | Fly.io (Docker) | Processes files. Every request needs a signed-in user, and each user only sees their own files |

Self-hosting with `docker compose up` is unaffected: without the settings below
there is no login and files stay on the machine.

Do the steps in order. Placeholders: `<project-ref>` is your Supabase project id,
`<api-app>` your Fly app name, `<site>` your site's domain (for example
`yogan-toolz.vercel.app`, or a custom domain).

## 1. Supabase (accounts)

1. Create a project at https://supabase.com/dashboard. Pick a region near your users.
2. **Project Settings > API**: copy the **Project URL** and the **Publishable key**.
3. **Authentication > Sign In / Providers**:
   - **Email**: enabled, with "Confirm email" on.
   - **Google**: in [Google Cloud Console](https://console.cloud.google.com/apis/credentials),
     create an OAuth client ID (type "Web application"). Authorized redirect URI:
     `https://<project-ref>.supabase.co/auth/v1/callback`. Paste the client ID and
     secret into Supabase. The OAuth consent screen asks for a privacy policy URL:
     use `https://<site>/privacy`.
   - **GitHub**: in GitHub > Settings > Developer settings > OAuth Apps, create an app.
     Homepage `https://<site>`, callback `https://<project-ref>.supabase.co/auth/v1/callback`.
     Paste the client ID and secret into Supabase.
4. **Authentication > URL Configuration**:
   - Site URL: `https://<site>`
   - Redirect URLs: `https://<site>/auth/callback`, `https://<site>/reset-password`,
     and for local testing `http://localhost:3000/**`.
5. Optional but recommended before launch: **Authentication > Emails > SMTP** with your
   own email provider. Supabase's built-in sender is limited to a few emails per hour.

## 2. Fly.io (API)

```bash
curl -L https://fly.io/install.sh | sh      # installs flyctl
fly auth login
cd backend
```

Edit `backend/fly.toml`: set `app` to your app name and `YOGAN_CORS_ORIGINS` to
`'["https://<site>"]'`. Then:

```bash
fly apps create <api-app>
fly volumes create yogan_data --region sin --size 3
fly secrets set \
  YOGAN_SUPABASE_URL=https://<project-ref>.supabase.co \
  YOGAN_DOWNLOAD_TOKEN_SECRET=$(openssl rand -hex 32)
fly deploy
curl https://<api-app>.fly.dev/health        # {"status":"ok"}
```

Only if your Supabase project still uses the legacy JWT secret (Project Settings >
JWT Keys shows "Legacy JWT secret" as current), also run
`fly secrets set YOGAN_SUPABASE_JWT_SECRET=<secret>`. New projects use signing keys,
which the API fetches by itself.

The machine stops when idle and starts on the next request (a few seconds of cold
start). Set `min_machines_running = 1` in `fly.toml` to keep it warm. Keep a single
machine: the rate limiter is in memory.

## 3. Vercel (website)

1. https://vercel.com/new > import `RavanaYogan/YOGAN-Toolz`.
2. **Root Directory**: `frontend`. Framework preset: Next.js.
3. **Environment Variables** (Production):

   | Name | Value |
   |---|---|
   | `NEXT_PUBLIC_API_BASE` | `https://<api-app>.fly.dev` |
   | `NEXT_PUBLIC_SITE_URL` | `https://<site>` |
   | `NEXT_PUBLIC_SUPABASE_URL` | `https://<project-ref>.supabase.co` |
   | `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` | the publishable key |
   | `NEXT_PUBLIC_ENABLE_YOUTUBE` | `false` |

4. Deploy. If the final domain differs from what you used above, update the Supabase
   URL configuration, `YOGAN_CORS_ORIGINS` (then `fly deploy`) and
   `NEXT_PUBLIC_SITE_URL` (then redeploy on Vercel).

All `NEXT_PUBLIC_` values are baked in at build time: change one, redeploy.

## 4. Smoke test

- [ ] `https://<site>` loads, **Sign in** shows in the header.
- [ ] Create an account with email, confirm it, sign in.
- [ ] Sign in with Google and with GitHub.
- [ ] Compress a PDF, preview and download the result.
- [ ] Sign in as a second user in a private window: the first user's download link
      does not work there after it expires, and the API refuses their file ids.
- [ ] `/youtube-download` returns 404.
- [ ] `https://<site>/sitemap.xml` and `/robots.txt` load.

## 5. SEO launch checklist

Code-side SEO is built in: keyword titles and descriptions per tool, canonical URLs,
`sitemap.xml`, `robots.txt`, Open Graph image, JSON-LD (WebApplication, FAQ,
breadcrumbs) and how-to content on every tool page. Ranking then depends on
off-site signals:

1. **Custom domain**: a short `.com` or `.app` ranks and gets shared better than
   `*.vercel.app`. Add it in Vercel > Domains, then update every URL above.
2. **Google Search Console**: add the domain, verify with the HTML-tag method by
   setting `NEXT_PUBLIC_GOOGLE_SITE_VERIFICATION` on Vercel and redeploying, then
   submit `https://<site>/sitemap.xml`. Use "Request indexing" for `/`,
   `/compress-pdf`, `/merge-pdf`.
3. **Bing Webmaster Tools**: import from Search Console (also feeds DuckDuckGo).
4. **Links**: set the GitHub repo homepage to the site; list it on AlternativeTo as
   an alternative to iLovePDF and Smallpdf; post on Product Hunt, Reddit
   (r/opensource, r/selfhosted) and dev.to.
5. Expect weeks to months before ranking for broad terms like "compress pdf". Long
   phrases ("compress pdf free no watermark", "merge pdf online free private") come
   first.

## Costs

Vercel Hobby and Supabase Free are enough to start. Fly.io `shared-cpu-2x` with 2 GB
and a 3 GB volume costs roughly $10-15 a month when running full time, less with
auto-stop.
