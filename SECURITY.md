# Security Policy

YOGAN-Toolz handles confidential documents, so security reports are taken seriously
and handled privately.

## Supported versions

| Version | Supported |
|---|---|
| 2.0.x | Yes |
| < 2.0 | No, please upgrade |

Fixes land on `main` and ship in the next release.

## Reporting a vulnerability

**Do not open a public issue, pull request or discussion for a security problem.**

Report it privately through GitHub:

1. Go to the [Security tab](https://github.com/RavanaYogan/YOGAN-Toolz/security).
2. Click **Report a vulnerability**.
3. Describe the issue, the affected version or commit, and steps to reproduce.
   A proof-of-concept file or request is welcome.

What to expect:

- Acknowledgement within 3 days.
- An assessment and a planned fix date within 10 days.
- Credit in the release notes and the security advisory, unless you prefer to stay
  anonymous.

Please give a reasonable time to ship a fix before disclosing publicly.

## Scope

In scope, for example:

- A file, password or filename leaving the machine, or reaching a log, an error
  message or another local account.
- Path traversal, arbitrary file read or write through uploads, ZIP entries or
  result downloads.
- Code execution through a crafted PDF, image, video or archive.
- The Pinterest or Instagram downloaders fetching anything other than that platform's
  own hosts.
- Bypassing output validation, so a broken or unexpected file is offered for
  download.
- In hosted mode: one user reaching another user's uploads or results, using the
  API without a valid Supabase session, forging or reusing download tokens, or
  bypassing the rate limit.
- Weakening of Protect PDF encryption (expected: AES-256).

Out of scope, by design (see [the confidentiality model](DOCUMENTATION.md#4-data-and-confidentiality-model)):

- **No authentication when self-hosted.** Without `YOGAN_AUTH_REQUIRED`, the API
  trusts any process running as your user, which is why it binds to `127.0.0.1`.
  Exposing a self-hosted API with `--host 0.0.0.0` or a reverse proxy is unsupported;
  use hosted mode ([DEPLOY.md](DEPLOY.md)) instead.
- Deleted files are unlinked, not securely wiped.
- Passwords stay in browser memory for the session, never in `localStorage` or
  `sessionStorage`.
- Unlock PDF is not a password cracker and only removes protection from a PDF you
  can already open.
- Vulnerabilities in third-party packages with no exploitable path in this project.
  Report those upstream; a dependency bump PR is still welcome.

## Hardening already in place

- Workspace outside `/tmp`, `umask(0o077)`: directories `0700`, files `0600`.
- Idle files purged after 15 minutes.
- Filenames logged as digests, passwords never logged, stored or echoed.
- FastAPI's default 422 handler replaced so submitted values are never reflected.
- Every output reopened and validated before it can be downloaded.
- Docker ports bound to `127.0.0.1` only.

Details: [DOCUMENTATION.md, section 4](DOCUMENTATION.md#4-data-and-confidentiality-model).
