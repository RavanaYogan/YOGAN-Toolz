---
title: YOGAN-Toolz API
colorFrom: pink
colorTo: purple
sdk: docker
app_port: 8000
pinned: false
license: other
short_description: API behind the free YOGAN-Toolz PDF, image and video tools
---

# YOGAN-Toolz API

The processing API for [YOGAN-Toolz](https://github.com/RavanaYogan/YOGAN-Toolz),
deployed automatically from the `backend/` folder of that repository by
`.github/workflows/deploy-api.yml`. Do not edit files here: changes are overwritten
on the next deploy.

Runs in hosted mode: every request needs a signed-in Supabase user, each user only
sees their own files, and files are deleted after 15 minutes. Health check: `/health`.
