# Campusly — Project Status

_Audit date: 2026-12-24. Based on the `main` branch of `mdrashik43/Dating_apps` (4 commits, latest `91ed06b`)._
_Method: read all backend source, ran `check`, `makemigrations --check`, a fresh `migrate`, the full test suite, and a live end-to-end API walkthrough (SQLite). Frontend was installed and built._

## 1. Architecture

| Layer | What exists |
|---|---|
| Backend | Django 6.1 + DRF 3.18, token auth (`rest_framework.authtoken`), custom `accounts.User` (UUID pk, email login) |
| DB | PostgreSQL by default, SQLite via `DB_ENGINE=sqlite`. Config via python-decouple |
| Frontend | React 18 + Vite, **plain JSX, no other libraries** (463-line `App.jsx`, 38-line `api.js`) |
| Storage | Photos and verification documents in `PRIVATE_MEDIA_ROOT` (local disk, outside `MEDIA_ROOT`, served only via permission-checked views) |
| Email | Signed-token confirmation links; dev backend prints them to the terminal |

### Apps
| App | Purpose | State |
|---|---|---|
| `accounts` | User, University, VerificationRequest, register/login/logout/me, email confirm/resend, staff review | Working |
| `profiles` | Profile (18+ enforced on every save), up to 6 private photos, `public_profile()` safe shape | Working |
| `mystery_game` | Clues, GameSession, Guess, start/guess/reveal/decide/abandon | Working, but simplified (see §3) |
| `matching` | Swipe, Match (ordered pair, unique), list, unmatch | Working. **No matching engine** |
| `chat` | Conversation per match, messages, unread, HTTP polling | Working (polling only) |
| `notifications` | List, mark read | Partial: only match + verification notifications are created |
| `moderation` | Block, Report, unblock | Working. Reports have no enforcement path |
| `myapp` | Empty stub from the original project | Preserved, unused |

### URL map
`admin/`, `api/health/`, `api/auth/`, `api/profiles/`, `api/game/`, `api/matches/`, `api/chat/`, `api/notifications/`, `api/moderation/`. There is deliberately no `/` route, so a browser hitting `/` gets a 404.

## 1a. Product requirement: inter-university (decided)

UIU is the first university, but Campusly is a multi-university product from the start.

- Adding a university = adding a `University` row (name + `email_domain`). No code change.
- Each profile gets a visibility setting: `only_my_university` (default) or `all_universities`.
- Two students can see each other in Guess Your Vibe / Discover only if both are verified, consenting, unblocked, and either share a university or **both** chose `all_universities`.
- The university name is shown on a profile only after reveal or match, never in anonymous clues.
- Today `mystery_game/services.py` (`candidates_for`, `is_available`) hard-filters to the same university, and `public_profile()` has no university field. Both need changing, with tests for the same-uni, cross-uni opt-in, and one-sided opt-in cases.
- Open design point: the daily game limit and block rules stay global, not per university.
- Status: implemented in M0. A student who narrows visibility after a session started can no longer be revealed (409).

## 1b. Product requirement: Anonymous Chat (decided)

Verified students are paired anonymously and talk as strangers. Each sees only the other's **gender** (taken from their profile, not typed). No name, photo, department, batch, university, or email.

- Pairing respects the inter-university setting (1a) and an optional gender preference; a pair forms only if both preferences accept each other.
- Free text chat, no images, no attachments. Rate-limited.
- **Contact-info rule (server-enforced):** until both sides agree to reveal, a message that contains contact details is rejected with a friendly 400 and is never stored or delivered. Detected: phone numbers (BD forms such as 01XXXXXXXXX and +880, Bangla digits, digits spaced or separated by dots/dashes), email addresses, URLs, `@handles`, and named platforms with an ID (WhatsApp, Telegram, Messenger, Facebook, Instagram, Snapchat and similar). A short on-screen note explains the rule.
- Either student can propose "Reveal profile". Only if **both** accept: profiles and photos become visible, a `Match` and `Conversation` are created through the existing code (transaction, same checks as Guess Your Vibe), and the contact-info rule lifts for that match.
- Leave / Block / Report at any time. Leaving excludes that pair from future anonymous pairing. Block and report reuse `moderation`, extended so the target can be an anonymous room.
- Accountability: the server always knows who is in a room. A report keeps a snapshot of the room's messages for moderators, so deleting messages does not erase evidence. Students are told this up front.
- Only verified, 18+, consenting students can join. A separate opt-in flag is needed (not the Guess Your Vibe one).

Known limit: a text filter can be bypassed by determined users (spelling digits as words, odd spacing). It lowers casual leakage; Report and Block remain the real safety net. Normalise input before matching, test against a list of bypass attempts, and tune over time.

Open questions: exact reveal timing (any time vs after N messages), and whether leaving auto-blocks. Current proposal: leaving only removes the pair from future pairing.

- Status: **M3.5 implemented** (backend, polling frontend, tests). Decided defaults: reveal can be proposed at any time; leaving only stops that pair from being matched again. Known gaps: no real-time delivery, and pairing row locks are untested on PostgreSQL.

## 2. Verified results

| Check | Result |
|---|---|
| `manage.py check` | No issues |
| `makemigrations --check` | No drift |
| Fresh `migrate` (all apps) | Clean |
| Test suite | **134 tests, all pass** (80 s; slow, likely password hashing) |
| `GET /api/health/` | 200 `{"status":"ok","database":"up"}` |
| `GET /` | 404 (expected) |
| Register with UIU email | 201, token + user returned, confirmation email emitted |
| Profile with `is_discoverable` before confirming | 400, "must be university-verified". Correct, not a bug |
| `POST /auth/email/confirm/` with the real token | 200, `email_confirmed` and `is_university_verified` become true |
| Same call with a placeholder, a pasted full URL, a token cut at `:`, or the wrong JSON key | 400 "Invalid link." |
| Profile creation after confirming | 201 |
| Under-18 date of birth | 400 |
| Logout then reuse of old token | 401 |
| Frontend `npm ci && npm run build` | Builds (161 kB JS) |

### The earlier "Invalid link." errors were not a backend bug
The token is `payload:timestamp:signature`. The confirm endpoint needs exactly the value after `?token=` in the emailed link, sent as `{"token": "..."}`. Placeholder text, a whole URL, or a token cut at a colon all correctly fail. The frontend already has a `/confirm-email` page that does this automatically.

## 3. Completed, incomplete, missing

### Completed and verified
- Registration restricted to active universities' email domains; subdomains such as `bscse.uiu.ac.bd` supported.
- Email confirmation with signed, 3-day tokens; a confirmed address on the university domain sets `is_university_verified`.
- Manual document verification fallback with private storage, magic-byte checks, 5 MB cap, owner/staff-only download, and a staff approve/reject API plus admin actions.
- 18+ enforcement, with Discover and Guess opt-in gated on verification.
- Guess Your Vibe consent chain: the profile must be discoverable and opted in, and the target must be verified, same university, unblocked, and have at least one active clue. Consent is re-checked at reveal.
- Identity hidden until reveal; `public_profile()` never exposes email, date of birth, or user id.
- Match creation inside a transaction with row locks; unique pair constraint.
- Photos are re-encoded to JPEG (EXIF stripped) and served only to the owner, the revealing player, or an active match.
- Block (also deactivates matches and sessions), report, unblock. Block list shows no names so it cannot unmask a mystery student.
- Daily game-session limit (anti-scraping), chat throttling.

### Incomplete
- **Guess Your Vibe is a skeleton.** Guesses are free text, never scored, and each guess just unlocks the next clue. There are no trait guesses, no multiple choice, and no "you guessed X of Y right" payoff. Reveal needs no guess.
- **Notifications:** message alerts are done (one unread alert per chat, opens the chat, Matches badge). Delivery is by polling every 20 s; no push or email.
- **Moderation:** reports are only listed in Django admin. No suspend or ban action, no auto-flagging after N reports.
- **Chat:** HTTP polling only; no real-time delivery or typing/online state.
- **Frontend:** a working single-file prototype, but it is not the planned stack (see §5).

### Missing entirely
- Compatibility and matching engine (Priority 2). There is no interests or personality data model, no scoring, and no Discover endpoint.
- Vibe Discovery, Personality Compatibility, Secret Crush, Friendship Mode (only a `looking_for` field exists), Conversation Starters.
- Password reset and change-password endpoints.
- Account deletion and data export.
- Channels, Redis, cloud media storage, and all deployment files (Procfile, Dockerfile, gunicorn, static serving).

## 4. Bugs and risks (ranked)

| # | Severity | Issue | Where |
|---|---|---|---|
| 1 | Mitigated in M1 (set `REDIS_URL` in production) | **Throttling uses the default per-process local-memory cache.** With more than one worker the login, resend, and chat limits are not shared and effectively multiply. Needs Redis or DB cache | `settings.py` (no `CACHES`) |
| 2 | High (before deploy) | **Uploads live on local disk.** Railway's filesystem is ephemeral, so photos and verification documents would be lost on redeploy | `accounts/storage.py` |
| 3 | Mostly fixed in M1 (still needs real HTTPS host to verify) | **No production hardening:** no `SECURE_SSL_REDIRECT`, HSTS, secure cookie flags, or proxy SSL header; no gunicorn or whitenoise in `requirements.txt` | `settings.py`, `requirements.txt` |
| 4 | Medium | **Auth tokens never expire** and `login` returns the same token on every device, so logout on one device logs out all of them. Token lifecycle needs a decision (expiring tokens or JWT with refresh) | `accounts/views.py` |
| 5 | Medium | **Account enumeration:** register says "An account with this email already exists." Mitigated only by a 10/min per-IP throttle | `accounts/serializers.py` |
| 6 | Medium | **Frontend stores the token in `localStorage`** (readable by any XSS). Acceptable for a prototype; revisit with the rebuild | `frontend/src/api.js` |
| 7 | Fixed in M1 | Unpinned `requirements.txt` (`>=`), so builds can change under you. Pin to the tested versions | `requirements.txt` |
| 8 | Low | A consent withdrawal during `REVEALED` state doesn't hide the profile until the session ends | `mystery_game/services.py` |
| 9 | Low | Confirmation tokens are reusable within 3 days (idempotent, so harmless) | `accounts/views.py` |
| 10 | Fixed in M1 | Slow tests (80 s). Use a fast hasher in test settings | tests |
| 11 | Fixed in M1 | Three build zips committed at repo root (`vibematch_*.zip`). They duplicate the source and should be removed and `*.zip` added to `.gitignore` | repo root |
| 12 | Fixed in M1 | `README.md` is one line | repo root |

No secrets are committed (`.env` and `db.sqlite3` are ignored; `.env.example` has placeholders only).

## 5. Gaps against the stated vision

- **Frontend stack:** the plan calls for TypeScript, Tailwind, shadcn/ui, Framer Motion, Axios, and TanStack Query. The current frontend uses none of them and has no routing library. **Verified mismatch with the brief:** the nav is Play / Matches / Alerts / Profile (no Home, no Discover), and none of the five brand colours (#FF5C8A, #8055F6, #FFB547, #25C7A0, #55A8F5) appear in `styles.css`. The Play tab does feature Guess Your Vibe.
- **Real-time chat:** Channels and Redis are not present.
- **Deployment:** none of the Vercel/Railway/PostgreSQL pieces are configured.

## 6. Next milestones

1. **M0: Inter-university visibility** (see 1a). **DONE**: `Profile.visibility`, game filters, `university` on revealed/matched profiles, frontend setting, 10 new tests (144 total pass).
2. **M1: Housekeeping and hardening (small).** **DONE**: bounded requirements + `requirements-prod.txt`, committed zips removed and `*.zip` ignored, real README, fast test hasher (86 s to 1.7 s), `REDIS_URL`-switchable cache, production security settings behind `DEBUG=False` (`check --deploy` leaves only the two intentional HSTS warnings).
3. **M2: Auth lifecycle.** Password reset and change, expiring tokens (or JWT refresh), per-device tokens, neutral registration errors.
4. **M3: Matching engine.** Interests and personality questionnaire models, a compatibility score, a Discover endpoint that reuses the existing consent, block, and university filters, plus tests.
5. **M3.5: Anonymous Chat** (see 1b). New `anon_chat` app: waiting queue, rooms, messages, reveal votes, contact-info filter with tests, moderation hooks. Polling first; Channels later.
6. **M4: Complete Guess Your Vibe.** Trait or multiple-choice guessing, scoring, reveal feedback, conversation starters from shared traits.
7. **M5: Frontend rebuild** on the target stack, mobile-first, with the five-tab navigation and the palette.
8. **M6: Chat, notifications, Secret Crush.** Message notifications, Channels and Redis for live chat, Secret Crush with mutual-only reveal.
9. **M7: Moderation and deployment.** Report workflow with suspend action, cloud media storage, Railway and Vercel configuration, security testing.
