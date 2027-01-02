# The agent-works HTTP API

The specification of the HTTP API of the agent-works service: the one layer that both the `aw` CLI and the web UI
use. It refines the "wire format" question in [open.md](open.md) and goes with [cli.md](cli.md), which defines the
commands, the JSON shapes and the error codes this API serves. When slice 1 (1a-1e) turns this into OpenSpec
requirements, the spec becomes the source of truth and this file shrinks to the reasons.

Words: MUST, SHOULD and MAY as in RFC 2119. Terms are defined in [concepts.md](concepts.md); "agent" means a named
agent unless it says sub-agent. Written 2027-01-01.

Where this file adds something cli.md lacks, it says **new** so the two can be kept in line.

## 1. Purpose, clients, scope

The service is one process per instance (D22). It owns the store (SQLite behind one store module, the only writer,
D36). Everything that reads or changes the store goes through this API.

```
  named agent / owner terminal             owner's browser
  +----------------------------+          +-------------------------------+
  | aw  (CLI)                  |          | UI starter (ui/ of the        |
  | identity: AW_INSTANCE,     |          | process repo; HTML, CSS, JS)  |
  | AW_AGENT, AW_WATCHER, cwd  |          | owner only                    |
  +-------------+--------------+          +---------------+---------------+
                | HTTP/1.1 over unix socket               | HTTP/1.1 on 127.0.0.1:<port>
                | $XDG_RUNTIME_DIR/agent-works/<i>/aw.sock| JSON API + SSE + static files
  +-------------v-----------------------------------------v---------------+
  | SERVICE agent-works@<instance>                                        |
  |   /api/v1/...   one route table, one handler per command              |
  |   handler -> module (inbox, threads, post, ...) -> store -> data obj  |
  |   data object -> JSON (schema aw.<path>/<major>)                      |
  +-----------------------------------------------------------------------+
        ^ runners: same socket, as their agent; woken by /api/v1/stream
        ^ watchers: same socket, as watcher:<name>
```

- **The CLI** talks HTTP over the unix socket. Identity comes from its environment and working directory, never
  from a token (D21). Every store-backed `aw` command is one API call (or a few, for several ids); the CLI only
  renders the data object it gets back as text, TOON or JSON (cli.md 4.4).
- **The UI starter** runs in the owner's browser, talks to `127.0.0.1:<port>` and does not use `aw`. The service
  also serves the UI's static files.
- **Runners and watchers** are CLI-like clients on the unix socket, acting as their agent or watcher.

One data object, one schema: `aw inbox list --json` and `GET /api/v1/inbox` for the same identity and parameters
MUST return the same JSON. The CLI MUST NOT add, drop or rename fields (exceptions in section 4.12).

Out of scope:

- **Remote access.** The service listens on the unix socket and on 127.0.0.1 only. Reaching the UI from another
  machine (SSH tunnel, Tailscale) is the owner's choice and the owner's tunnel (architecture section 8).
- **A public API promise** beyond the versioned schemas (section 7). There are no third-party API keys, no
  multi-user accounts, no rate limits for strangers.
- **MCP** (D6): later, if a harness needs it; it would be one more client of this API.
- Runner internals (session ids, compaction signals, memory snapshots): 1c design. Routes for them are added then,
  under the same conventions.

## 2. Transport and conventions

### 2.1 Basics

- Base path `/api/v1`. Static UI files are served from `/` on the TCP listener only.
- HTTP/1.1. Request and response bodies are JSON, `Content-Type: application/json`, UTF-8. A mutating request
  without that content type MUST fail with 415 and `bad_value` (it also blocks form-based CSRF, section 3.2).
- Requests: at most 64 KiB. The `body` field of an item is also checked against the body limit (default 16 KiB,
  cli.md 4.7) and fails with `body_too_large`.
- Every top-level JSON response object MUST carry `"schema": "aw.<path>/<major>"`, the same id as the CLI command it
  backs (`aw.inbox.list/1`).
- Times are ISO 8601 with offset (`2027-01-01T09:00:00+01:00`). Ages are never in JSON; clients derive them.
- Ids are strings with their prefix: `t42`, `i108`, `s7`. Handles are written `@em`, `@owner`, and `@em/ae15a2` for a
  sub-agent, in every response (D82); path, query and body parameters also accept the bare form (`em`). Sources
  such as `watcher:github` are not handles and stay as they are. The `AW-Agent` header value is bare (3.1). Path
  and body parameters also accept a bare number where the kind is fixed and `thread:42` (D45). A wrong prefix is
  `wrong_kind`. Where a thread is expected, an item id means its thread.
- **GET MUST NOT change state.** This is why reading an item so that it is consumed is `POST` (section 4.3).
- Query booleans are `1` or `0`; lists in a query are comma-separated (`kind=message,event`).
- Unknown query parameters and unknown body fields MUST fail with `unknown_flag` and list the valid ones, as the
  CLI does for flags (CLI-6). A newer client talking to an older service gets an explicit error, not a silent
  ignore.
- Success is 200; a creating request that created something is 201 with `Location`. A no-op is 200 with
  `"noop": true` (cli.md 4.10).

### 2.2 Lists: pagination, fields, truncation, totals

- `limit` (default 100, maximum 500; over the maximum is `bad_value`) and `cursor`. Every list response has
  `total` (matching the filter), `shown`, and `next_cursor` (**new**: an opaque string, or `null` at the end).
  Opaque cursors beat `before=<id>` because lists are ordered by more than id (important first, then oldest) and
  the order can change later without breaking clients. A cursor the service cannot read is `bad_value`.
- `all=1` has the CLI's meaning: include consumed items where the command says so. The CLI's `--all` also lifts the
  limit: it follows `next_cursor` and merges pages. A cursor is not a snapshot: items created after the first page
  may be missed; the UI learns about them from the stream (section 5).
- `fields=a,b` selects item fields; `fields=all` returns every field. Without `fields`, a list returns the field set
  of its JSON sketch in cli.md (which is wider than the 3 to 5 columns text and TOON show). An unknown field is
  `bad_value` with `valid`.
- `full=1` disables truncation. Without it, the service cuts text as the CLI does (cli.md 4.5: 100 characters in
  lists, 1500 in detail views) and marks it: `"truncated": {"body": 3840}` (field to full size). Nothing is ever
  silently omitted. The UI SHOULD ask with `full=1` when it shows a body in full.
- Aggregates where cheap, as in cli.md (`by_kind`, `oldest`). Ages such as the CLI's `oldest_age` are derived by
  clients from `oldest.created_at`, since JSON carries no ages.

### 2.3 Idempotency and dry runs

- `Idempotency-Key: <k>` on a creating request is the CLI's `--key`: the same author and key within 7 days returns
  the existing object with `"noop": true` and status 200. For `POST /events` it is the dedup key per source.
- **New:** the same author and key with a different request (another body, recipient or time) MUST fail with 409
  `key_conflict`, naming the existing id. Silently returning an unrelated item hides bugs in watchers.
- State changes (done, answer, cancel, phase set) are idempotent without a key: the same change again is a no-op;
  a different change to a settled object is an error (`already_decided`).
- `?dry_run=1` on every mutating request: full validation (ids exist, permissions, resolved times), no change, and
  the response the real call would give, with `"dry_run": true`. Ids that would be created are `null`. For
  operations outside the store (`team start|stop|restart`) the response adds `actions: ["systemctl --user ..."]`.
  The CLI's `--dry-run` maps to it, and the text prefix `dry run:` is a rendering of `dry_run: true`.

### 2.4 Errors

Every failure returns an HTTP status and the error object of cli.md 4.12 (`schema: "aw.error/1"`):

```
HTTP/1.1 404 Not Found
Content-Type: application/json

{"schema": "aw.error/1",
 "error": {"code": "not_found", "message": "no item i999 in agent-works", "hint": "aw inbox list --all"}}
```

`code`, `message` and `hint` are required; `detail`, `valid` and `did_you_mean` are optional. The hint is an `aw`
command, because agents are the clients that act on hints; the UI SHOULD show the message and MAY show the hint.
Stack traces and dependency output MUST NOT appear in responses (CLI-21); `internal` logs them server-side with a
request id, returned as `detail.request_id`.

| Code | Status | Notes |
|---|---|---|
| `unknown_command` | 404 / 405 | no such route; 405 with `Allow` when the path exists but not the method |
| `unknown_flag` | 400 | unknown query parameter or body field; `valid` lists them |
| `missing_arg` | 400 | required field missing |
| `bad_value` | 400 / 415 | wrong type, bad option, newline in a subject, bad cursor; 415 for a wrong content type |
| `bad_time` | 400 | unparsable, past or ambiguous time |
| `not_in_instance` | - | CLI-only: no request is sent |
| `unknown_agent` | 422 | a handle in the body or the `AW-Agent` header is not in team.toml |
| `service_down` | - | CLI-only: socket missing, refused or timed out (5 s). 503 is never mapped to it |
| `not_found` | 404 | id does not exist |
| `wrong_kind` | 422 | id of the wrong kind; hint names the right command |
| `forbidden` | 403 | identity may not do this (section 3.3), or identity headers on TCP |
| `already_decided` | 409 | different answer to a decided decision |
| `body_too_large` | 413 | body over the limit |
| `schema_unsupported` | 406 | API major not served (`/api/vN`); `valid` lists the served majors |
| `core_mismatch` | 412 | client version incompatible (2.6) |
| `internal` | 500 | a bug |
| `unauthenticated` (new) | 401 | TCP: no valid owner session cookie; hint `aw open` |
| `bad_origin` (new) | 403 | TCP: `Host` or `Origin` check failed (3.2) |
| `key_conflict` (new) | 409 | `Idempotency-Key` reused for a different request (2.3) |
| `stale` (new) | 412 | `If-Match` names an older version (memory edits, 4.13) |
| `unavailable` (new) | 503 | the service is starting (migrations) or stopping; `Retry-After` set |

A new code is a compatible change (cli.md 7). The CLI maps each code to its exit code (cli.md 4.13: usage codes
exit 2, the rest 1; the new codes exit 1) and prints the same object. The error code table in the service is
the only one; the CLI imports it.

### 2.5 Versioning (semver)

The API has one version, `MAJOR.MINOR.PATCH` under [Semantic Versioning 2.0.0](https://semver.org) (D69). It is
separate from the core package's version: a core release that does not touch the contract leaves it as is.

| Part | Bumped when | Examples |
|---|---|---|
| MAJOR | any incompatible change to the contract | removing or renaming a route, field or parameter; changing a type or meaning; a closed enum gaining a value; changing the error envelope, pagination or identity headers |
| MINOR | compatible additions | a new route, field, optional parameter, error code, stream event type, or value of an open enum |
| PATCH | fixes that keep the documented contract | a route that did not match its schema now does; clearer `message` or `hint` text |

- **The major is in the path and the schema ids.** `/api/v1` serves API 1.x.y; every schema id carries the same
  major (`aw.inbox.list/1`). Schemas do not have majors of their own: an incompatible change to one of them is an
  API major bump. One number is easier for a person, an agent and a customised UI to reason about than fifty.
- **Where the version is visible:** the `AW-API-Version: 1.4.0` header on every response, `api_version` in
  `GET /api/v1/meta`, and `info.version` in `/api/v1/openapi.json`.
- **Old majors stay.** After a major bump the service MUST serve the previous major (`/api/v1` beside `/api/v2`)
  for at least two minor core releases, with `Deprecation` and `Sunset` headers on the old one. A removed major
  answers 410 with `schema_unsupported` and the hint to update the UI or the CLI.
- **Clients declare a range.** The UI starter states `"api": ">=1.3,<2"` in `ui/aw-ui.json`, reads `/meta` at
  start and shows "this UI needs API >=1.3; the service serves 1.2.0" in place of breaking. The CLI ships with the
  core and is checked by the handshake (2.6).
- **One source.** The version is one constant in the code, next to the route table; the OpenAPI document and
  `/meta` read it. Every change to it gets an entry in `docs/api-changelog.md` (added, changed, deprecated,
  removed, fixed).
- **Checked, not trusted.** CI generates the OpenAPI document and compares it with the one from the last release
  tag. A breaking difference without a major bump, or any contract difference without at least a minor bump, fails
  `just check` (a tool such as `oasdiff`; the choice is for slice 0.6, D103). Contract tests (section 8) catch what the
  document cannot.
- `GET /api/v1/meta` (**new**, schema `aw.meta/1`) says what is served: `{api_version, majors: [1], core_version,
  min_client, instance, port, project: {repo_url}}`. The UI reads it at start (section 7.3).

### 2.6 CLI version handshake

- The CLI MUST send `AW-Client: aw/<version>` on every request. The service MUST refuse, with 412 `core_mismatch`,
  a client older than its `min_client` or newer than itself. Both normally run from the instance venv (D37), so a
  mismatch means a stale global `aw` that did not hand off.
- The UI does not send `AW-Client`; it is protected by schema ids and `/meta` instead.
- Runners and watchers send `AW-Client: aw-runner/<version>` and `aw-watch/<version>` and are checked the same way.

## 3. Identity and authentication

Two listeners, two rules. Identity decides permissions (section 3.3); nothing else does.

```
  unix socket (0600)                              TCP 127.0.0.1:<port>
  -----------------------------------------       -----------------------------------------
  peer uid == service uid (SO_PEERCRED)           Host and Origin checks
  AW-Watcher: <name>  -> watcher:<name>           valid aw_session_<instance> cookie  -> owner
  AW-Agent: <handle>  -> named agent              no cookie                -> 401 unauthenticated
    + AW-Subagent     -> its sub-agent (grants    any identity header      -> 403 forbidden
                         of its recorded type)
  neither             -> owner
```

### 3.1 Unix socket: the CLI, runners, watchers

- The socket is `$XDG_RUNTIME_DIR/agent-works/<instance>/aw.sock`, mode 0600, in a directory of mode 0700. The
  service SHOULD also check the peer's uid with `SO_PEERCRED` and refuse any other uid (cheap, and it keeps the
  door shut if a mode is wrong).
- The service trusts the acting identity the client sends. The CLI derives it from its environment (cli.md 4.2)
  and sends:
  - `AW-Watcher: <name>` when `AW_WATCHER` is set (acts as `watcher:<name>`);
  - `AW-Agent: <handle>` when `AW_AGENT` is set, the bare handle (`AW-Agent: em`, D82); an unknown handle is
    `unknown_agent`;
  - `AW-Subagent: <id>`, with `AW-Agent`, when the command is `aw-sub --as <id>` (D99, cli.md 6.7a): the harness's
    sub-agent id or its label (`AW-Subagent: ae15a2`). The caller sends no type, and the service ignores any it
    sends. The service looks the id up among the sub-agents the runner reported for that agent (4.8) and takes the
    type from that record; it allows only what that type's grants in `team.toml` allow (`[agents.em.subagents]`,
    D81; an unlisted type gets `default`). An id it does not know yet (the runner's report can lag the first call,
    or the harness has no stream) gets `default` and no error; once the runner reports it, its type's grants
    apply. A write is recorded as the parent's, with `data.via: {label, type}` (the agent id when there is no
    label; no type while the id is unknown). The service does not verify the id: in Claude Code the runner's hook
    checks that `--as` is the caller's own (architecture.md section 6). `AW-Subagent` without `AW-Agent` is
    `bad_value`;
  - neither for the owner. `AW-Watcher` and `AW-Agent` at once is `bad_value`.
  - `AW-Found-By: <text>` (**new**, informational): how the CLI resolved the identity (`AW_AGENT`, `AW_INSTANCE`,
    `cwd`). The service echoes it in `you.found_by`, so `aw whoami --json` equals the API response.
- The instance is not a header: each socket belongs to one instance.
- This is not security: any process of the same user can set any header (D21, cli.md section 5). It keeps honest
  clients from acting under the wrong identity by mistake.
- D56's harness guard (answering and completing items addressed to `@owner` refused in a harness without
  `AW_AGENT`, amended by D84) is CLI-side. The service does not see the harness and does not re-check it.

### 3.2 TCP: the owner's browser (D59)

The problem (cli.md 9.1, open.md): the UI is where the owner decides, and 127.0.0.1 is reachable by every local
process, agents included (same Unix user), and by every web page open in the owner's browser (through CSRF and DNS
rebinding). The TCP listener is owner-only, so it needs a way to tell the owner's browser from the rest.

The design:

```
  owner's terminal              service                              browser
  ----------------              -------                              -------
  aw open  ----- socket ----->  POST /api/v1/ui/login-links
                                (owner identity; D56 guard in aw)
                                mint one-time token, 60 s, single use
           <---- url ---------  {url: http://127.0.0.1:8411/login?t=...}
  opens url in the browser -------------------------------------->  GET /login?t=...
                                check token, burn it          <----
                                Set-Cookie: aw_session_<instance>=<signed>; HttpOnly;
                                  SameSite=Strict; Path=/; Max-Age=7776000
                                303 -> /                       ---->  UI loads, calls /api/v1/...
```

- **Owner secret.** At first start the service creates `~/.local/state/agent-works/<instance>/owner.secret`
  (32 random bytes, mode 0600). The cookie is named per instance, because browsers do not separate cookies by port
  and two instances on 127.0.0.1 would otherwise overwrite each other's login (D87). Session cookies are HMAC-signed with it (session id, issue time), so sessions
  survive service restarts and deploys. Rotating the secret (`aw open --revoke-all`, **new**) logs out every
  browser.
- **Login.** `aw open` (**new** CLI command, owner only, D56 guard applies) calls `POST /api/v1/ui/login-links`
  over the socket, prints the URL and opens it with `xdg-open` unless `--print`. That route MUST exist on the
  socket only and MUST refuse agents and watchers. `GET /login?t=` exists on TCP only; the token is single use and
  expires after 60 s; the response sets the cookie and redirects, so the token does not stay in the address bar.
- **The owner's channel** (D89): every write the owner makes records `data.channel`, `ui` (the TCP listener with a
  session) or `cli` (the socket), so the owner can tell their own actions from something else acting as the owner.
- **Sign in once per browser, never a password.** A session is renewed on use: any request with a valid cookie
  that is more than a day old gets a fresh `Set-Cookie`, so a session only ends after 90 days without any use, or
  with `aw open --revoke-all`. A tab that stays open for weeks keeps working, across sleep and service restarts.
  A new browser or device (a phone over Tailscale) gets its link from `aw open --print`.
- **Every API request on TCP** MUST carry a valid `aw_session_<instance>` cookie, else 401 `unauthenticated` with the hint
  `aw open`. Static UI files do not need it, so the UI shows "run `aw open`" and never a password form.
- **Host check** (DNS rebinding): `Host` MUST be `127.0.0.1:<port>` or `localhost:<port>`, or a name listed in
  `instance.toml` `[ui] allowed_hosts` (for the owner's tunnel). Else 403 `bad_origin`.
- **Origin check** (CSRF): every non-GET request MUST have an `Origin` equal to an allowed `http://<host>`; a GET
  with an `Origin` (including `/api/v1/stream`) MUST match too. SameSite=Strict, the JSON content type and the
  absence of CORS headers are the other layers. The service MUST NOT send `Access-Control-Allow-*` headers.
- **Response headers** on TCP: `Content-Security-Policy: default-src 'self'; frame-ancestors 'none';
  object-src 'none'`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, and `Cache-Control:
  no-store` on `/api/`.
- **Identity headers rejected.** A TCP request carrying `AW-Agent`, `AW-Watcher` or `AW-Subagent` MUST fail with 403
  `forbidden`, with or without a cookie. Agents belong on the socket.

What this is and is not:

- It **is** browser safety: a web page cannot read or change anything, and a rebinding attack fails on Host.
- It **is** a guard rail for agents: an agent that tries `curl 127.0.0.1:<port>` gets 401, and an agent that runs
  `aw open` gets `forbidden` (`AW_AGENT` set, or D56 in a harness).
- It **is not** isolation. A same-user process can read `owner.secret` or the browser's cookie store, or run `aw`
  without `AW_AGENT` outside a harness. Agents are told not to, and the owner sees what they do, but nothing stops a
  determined one.
- Real isolation needs agents to run as a **separate Unix user** (or in a sandbox without access to the owner's
  files). Then the socket's peer uid tells owner from agent, and `owner.secret` is unreadable to agents. This is a
  later option, and the design above keeps working under it.

### 3.3 Permissions

The matrix is cli.md section 5, applied by route. Permissions on items go by relationship (D84, CLI-20): the
recipient answers a decision or completes a to-do, the author withdraws it while open, a recipient consumes its own
row, participants reply. Rules by identity kind stay only where they are about the kind (the owner posts no
updates, watchers only emit events and record metrics, `reason` for agents' operations, sub-agents by grant). The
TCP listener only ever has the owner. "own" means the caller's own inbox, status or authored objects. Reads of
lists and shows are open to every identity unless the table in 4.1 says otherwise. `forbidden` errors name who may
do it and what to do instead.

## 4. Resources and endpoints

### 4.1 All endpoints

Who: O owner, A named agent, S sub-agent through `aw-sub` with the grant named (D81, D99), W watcher; "recipient"
and "author" are the item's (D84). "socket" means the route exists on the unix socket only.

| Method and path | CLI command | Who | Schema |
|---|---|---|---|
| `GET /api/v1/home` | `aw`, `aw home` | O A S W | `aw.home/1` |
| `GET /api/v1/whoami` | `aw whoami` | O A S W | `aw.home/1` (only `you`) |
| `GET /api/v1/meta` | (none) | O A S W | `aw.meta/1` (new) |
| `GET /api/v1/inbox` | `aw inbox list` | O A, S (`read`, the parent's); `of=` O only | `aw.inbox.list/1` |
| `GET /api/v1/inbox/{id}` | `aw inbox read --keep` | O A (own), S (`read`) | `aw.inbox.read/1` |
| `POST /api/v1/inbox/{id}/read` | `aw inbox read` | O A (own); S (`read`) gets it unconsumed | `aw.inbox.read/1` |
| `POST /api/v1/inbox/done` | `aw inbox done` | O A (own) | `aw.inbox.done/1` |
| `PUT /api/v1/inbox/{id}/important` | `aw inbox important` | O A (own) | `aw.inbox.important/1` |
| `GET /api/v1/threads` | `aw thread list` | O A S W | `aw.thread.list/1` |
| `GET /api/v1/threads/{id}` | `aw thread show` | O A S W | `aw.thread.show/1` |
| `POST /api/v1/threads` | `aw thread new`, `aw send` | O (to agents), A, S (`send`) | `aw.thread.new/1` |
| `POST /api/v1/threads/{id}/items` | `aw thread reply`, `aw reply` | O A (participants), S (`reply`) | `aw.thread.reply/1` |
| `POST /api/v1/posts/update` | `aw post update` | A, S (`post`) | `aw.post.update/1` |
| `POST /api/v1/posts/decision` | `aw post decision` | O (`to` required), A, S (`post`) | `aw.post.decision/1` |
| `POST /api/v1/posts/todo` | `aw post todo` | O (`to` required), A, S (`post`) | `aw.post.todo/1` |
| `GET /api/v1/decisions` | `aw decision list` | O A S W | `aw.decision.list/1` |
| `GET /api/v1/decisions/{id}` | `aw decision show` | O A S W | `aw.decision.show/1` |
| `POST /api/v1/decisions/{id}/answer` | `aw decision answer` | recipient (O or A) | `aw.decision.answer/1` |
| `POST /api/v1/decisions/{id}/withdraw` | `aw decision withdraw` | author (O or A), open | `aw.decision.withdraw/1` |
| `GET /api/v1/todos` | `aw todo list` | O A S W | `aw.todo.list/1` |
| `POST /api/v1/todos/done` | `aw todo done` | recipient (O or A) | `aw.todo.done/1` |
| `POST /api/v1/todos/{id}/withdraw` | `aw todo withdraw` | author (O or A), open | `aw.todo.withdraw/1` |
| `GET /api/v1/status` | `aw status show` | O A S W | `aw.status.show/1` |
| `GET /api/v1/status/{agent}` | `aw status show <@agent>` | O A S W | `aw.status.show/1` |
| `PUT /api/v1/status` | `aw status set` | A (own) | `aw.status.set/1` |
| `GET /api/v1/status/subs` | `aw status sub list` | O A S W | `aw.status.sub.list/1` |
| `POST /api/v1/status/subs` | `aw status sub start` | A (own) | `aw.status.sub.start/1` |
| `PUT /api/v1/status/subs/progress` | `aw status sub progress`, `aw-sub status progress` | A (own subs, `label`), S (`progress`, own line) | `aw.status.sub.progress/1` |
| `POST /api/v1/status/subs/{label}/done` | `aw status sub done` | A (own) | `aw.status.sub.done/1` |
| `GET /api/v1/events` | `aw event list` | O A S W | `aw.event.list/1` |
| `POST /api/v1/events` | `aw event emit` | O A W | `aw.event.emit/1` |
| `GET /api/v1/schedules` | `aw schedule list` | O A S W | `aw.schedule.list/1` |
| `GET /api/v1/schedules/{id}` | `aw schedule show` | O A S W | `aw.schedule.show/1` |
| `POST /api/v1/schedules` | `aw schedule add` | O (`to` required), A | `aw.schedule.add/1` |
| `POST /api/v1/schedules/{id}/cancel` | `aw schedule cancel` | O (any), A (authored or targeting it) | `aw.schedule.cancel/1` |
| `GET /api/v1/phase` | `aw phase show` | O A W | `aw.phase.show/1` |
| `PUT /api/v1/phase` | `aw phase set` | O A | `aw.phase.set/1` |
| `GET /api/v1/phase/history` | `aw phase history` | O A W | `aw.phase.history/1` |
| `GET /api/v1/metrics` | `aw metrics show` (slice 4) | O A W | `aw.metrics.show/1` |
| `GET /api/v1/metrics/{name}` | `aw metrics show <name>` | O A W | `aw.metrics.show/1` |
| `POST /api/v1/metrics/{name}/values` | `aw metrics record` | O A W | `aw.metrics.record/1` |
| `GET /api/v1/team` | `aw team list` | O A W | `aw.team.list/1` |
| `POST /api/v1/team/{agent}/start` | `aw team start` | O, A (`reason`) | `aw.team.start/1` |
| `POST /api/v1/team/{agent}/stop` | `aw team stop` | O, A (`reason`) | `aw.team.stop/1` |
| `POST /api/v1/team/{agent}/restart` | `aw team restart` | O, A (`reason`) | `aw.team.restart/1` |
| `POST /api/v1/team/{agent}/wake` | `aw team wake` | O, A (`reason`) | `aw.team.wake/1` |
| `GET /api/v1/service` | `aw service status` (when up) | O A W | `aw.service.status/1` |
| `GET /api/v1/core` | `aw core status` | O A W | `aw.core.status/1` |
| `GET /api/v1/stream` | (runner; UI) | O; A on socket | `aw.stream/1` (SSE) |
| `POST /api/v1/ui/login-links` | `aw open` (new) | O, socket | `aw.open/1` (new) |
| `POST /api/v1/ui/sessions/revoke` | `aw open --revoke-all` (new) | O, socket | `aw.open.revoke/1` (new) |
| `GET /login?t=` | (browser) | TCP only | redirect |
| `GET /api/v1/agents/{agent}/memory` | (UI; 1d) | O | `aw.memory.list/1` |
| `GET /api/v1/agents/{agent}/memory/{name}` | (UI; 1d) | O | `aw.memory.show/1` |
| `PUT /api/v1/agents/{agent}/memory/{name}` | (UI; 1d) | O (`If-Match`) | `aw.memory.edit/1` |
| `GET /api/v1/audit` | `aw audit list` | O A | `aw.audit.list/1` |
| `GET /api/v1/openapi.json` | (none) | O A W | OpenAPI 3.1 |

CLI-only, no route: `aw help`, `aw commands`, `aw --version` (from the command tree), `aw service start|stop|restart`,
`aw core sync|checkout|use` and `aw init` (section 4.12). Watchers have no inbox and get `forbidden` on inbox routes.
A sub-agent (S) gets `forbidden` on every route its grants do not name, with the hint "report to your parent; it
posts for you"; answering, completing, consuming, team routes and `ui/*` are never granted (D81).

Shape sketches below omit `schema`, as cli.md does. Common errors (`forbidden`, `unknown_flag`, `unauthenticated`,
`bad_origin`, `core_mismatch`, `internal`) apply everywhere and are not repeated.

### 4.2 Home and whoami

`GET /api/v1/home?budget=<tokens>&only=you|inbox|waiting|schedules|team` returns cli.md 6.1's object: `{you:
{handle, title, kind, instance, project, found_by, memory_dir}, phase: {name, since}, inbox: {total, items[]},
waiting_on_owner: {decisions, todos, oldest}, schedules_due: [], subagents: [], team: [], service: {state, core}}`.

- `budget`: the service cuts sections from the bottom of the fixed order (cli.md 3.2), estimating the TOON
  rendering at characters / 4, and lists what it cut in `omitted: ["team", "phase"]` (**new** field; cli.md's
  "3 more sections" line renders it). `--context bootstrap` is a CLI rendering flag and is not sent.
- The home view is tailored to the identity; for the UI it is the owner's. It MUST answer within the CLI's 300 ms
  budget (CLI-17) with room to spare: one store read transaction, no outside calls.
- `GET /api/v1/whoami` is `home?only=you`. `found_by` echoes `AW-Found-By` (3.1); on TCP it is `"ui session"`.
- Service down is handled by the CLI (degraded view from local files, exit 0); the UI shows "service not reachable".

### 4.3 Inbox

- `GET /inbox` with `kind`, `from`, `important`, `all`, `of`, plus list parameters. Returns `{of, total, shown,
  next_cursor, by_kind: {}, items: [{id, kind, from, subject, created_at, thread, important}]}`. Order: important
  first, then oldest. `of=<@agent>` (owner only) reads another inbox and never consumes. Errors: `forbidden`
  (`of` as an agent), `unknown_agent`.
- `POST /inbox/{id}/read`: returns the item in full detail (body cut at 1500 unless `full=1`) with its thread id
  and the last two items before it: `{item: {...}, thread, context: [...], consumed}`. It consumes a `message` or
  `update` for the caller; a decision or to-do is shown, not consumed. `GET /inbox/{id}` returns the same object and
  never consumes (the CLI's `--keep`; the UI's item preview).
- `POST /inbox/done` body `{ids: ["i219", "i221"]}`: consumes each (message/update read, event handled, for its
  recipient a to-do done). Returns `{results: [{id, state, noop}]}`. One bad id fails the whole call before anything
  changes (`not_found`, `wrong_kind` for a decision, with hint `aw decision answer`).
- `PUT /inbox/{id}/important` body `{important: true|false}` (`--off` sends `false`). Returns `{id, important,
  noop}`.

Only these two routes, `read` and `done`, consume items (D55). Nothing else does, in particular not `GET
/threads/{id}` and not `GET /inbox/{id}`.

### 4.4 Threads, send, reply

- `GET /threads` with `with`, `open`, `all`: threads the caller takes part in (owner: all with the owner), latest
  activity first. Items: `{id, subject, with, last, open}` (`open` = unconsumed items for the caller).
- `GET /threads/{id}?last=<n>&full=1`: `{thread: {id, subject, participants, created_at}, focus, total, shown,
  items: [{id, kind, author, created_at, body, body_format, state, new, options?, answer?}]}`. Default last 10,
  oldest first. An item id in the path shows its thread with `focus` set to that item (**new** field, renders the
  CLI's marked item). `new` (**new** field, renders `[new]`) is true for items unread by the caller. Never
  consumes (D55).
- `POST /threads` body `{to: ["@em", "@om"], body, subject?, important?}`: a new thread with one `message`. The
  subject defaults to the body's first line, cut to 72 characters. Returns 201 `{thread, item, recipients, noop}`,
  with `recipients: [{handle: "@om", title: "Operations Manager"}]` (D76).
- `POST /threads/{id}/items` body `{body, to?, important?}`: a `message` to every other participant unless `to`.
  Returns 201 `{thread, item, recipients, noop}`. The owner replying in a decision thread sends a message, not an
  answer.
- `body` is the text itself; reading stdin or `--body-file` is the CLI's job. Errors: `unknown_agent`,
  `not_found`, `body_too_large`, `bad_value` (newline in subject), `forbidden` (owner sending to `@owner`, watcher
  sending, a sub-agent without `send` or `reply`).
- A sub-agent's message (S) has `author: "@em"` and `data.via: {label, type}`; the CLI renders it as
  `@em (via ae15a2, builder)` (D81).

### 4.5 Posts

An update goes from a named agent to `@owner`; the owner gets `forbidden` with the hint to use `aw send`. A
decision or a to-do goes to `to`, default `"@owner"` (D84): agents may ask each other, and the owner may post one to
a named agent (`to` required, else `missing_arg`). A sub-agent with the `post` grant posts as its parent (D81).

- `POST /posts/update` body `{body, thread?, subject?, important?}`.
- `POST /posts/decision` body `{question, options: ["TOON", "JSON"], to?: "@om", body?, thread?, important?}`. 0 to
  6 options, one line, at most 80 characters each. A free-text answer is always possible (D20), so there is no
  flag for it.
- `POST /posts/todo` body `{text, to?, body?, thread?, important?}`.

Each returns 201 `{item, thread, kind, recipients, options?: [{key: "a", label}], noop}`; without `thread`, a new
thread. Errors: `bad_value` (more than 6 options, newline in a label or question), `unknown_agent` (`to`),
`body_too_large`, `not_found` (thread).

### 4.6 Decisions

- `GET /decisions` with `all`, `by`: the open decisions addressed to the caller, oldest first (for the owner, the
  owner's queue); with `by=<@agent>`, the open ones that agent posted. `{waiting_on, total, shown, next_cursor,
  oldest, items: [{id, question, by, to, created_at, options}]}` (`options` is the count in lists).
- `GET /decisions/{id}`: `{item: {id, question, by, to, created_at, body, body_format, state, options: [{key, label}],
  answer: {option: {key, label} | null, text, answered_at} | null, reason?}, thread}` (**new** sketch; cli.md names
  the command without a shape).
- `POST /decisions/{id}/answer` body `{option?, text?}`, by the decision's recipient only: `option` is a key
  (`"a"`), a number (`"1"`) or the exact label; `text` a free-text answer, alone or with an option. At least one is
  required (`missing_arg`). Returns `{item, state: "decided", option: {key, label} | null, text, noop}`. The answer
  reaches the author as a message in the thread, which wakes it. Same answer again: no-op; a different one: 409
  `already_decided`.
- `POST /decisions/{id}/withdraw` body `{reason}`: the author closes its open decision as `withdrawn`. Returns
  `{item, state: "withdrawn", reason, noop}`.

Errors: `wrong_kind` (not a decision), `bad_value` (no such option; `valid` lists them), `forbidden` (answering a
decision addressed to someone else, withdrawing another's, a sub-agent).

### 4.7 To-dos

- `GET /todos` with `all`, `by`: the open to-dos addressed to the caller, or with `by=<@agent>` the ones that agent
  posted. Items `{id, text, by, to, created_at}`.
- `POST /todos/done` body `{ids: [...], note?}`, by each to-do's recipient only: returns `{results: [{id, state:
  "done", noop}]}`; the author gets a message in the thread, with the note.
- `POST /todos/{id}/withdraw` body `{reason}`: as for decisions. Errors as for decisions.

### 4.8 Status and sub-agents

- `GET /status` and `GET /status/{agent}`: `{team: [{handle, title, state, doing, since, subs: [{handle, label,
  role, doing, started_at, source}]}]}`; one agent adds `next_wake` (the next schedule targeting it). A sub's
  `handle` is `@em/ae15a2`, `doing` its progress line, `source` `runner` or `agent`.
- `PUT /status` body `{state: "active"|"idle"|"blocked", doing?}`: the caller's own status; `doing` at most 120
  characters. The runner uses the same route as its agent around turns. Returns `{handle, state, doing, since,
  noop}`. The owner gets `forbidden`.
- `POST /status/subs` body `{label, role, doing}`: report a started sub-agent (D42), or label one the runner
  reported. Same label running with the same role: no-op. Returns `{agent, label, role, doing, started_at, noop}`.
  The runner uses the same routes as its agent for the sub-agents it sees in the harness stream (`task_started`,
  `task_notification`, D80), with `source: "runner"` and the harness agent id.
- `PUT /status/subs/progress` body `{label?, doing}`: a progress line, at most 120 characters. A sub-agent with the
  `progress` grant (`aw-sub --as ae15a2 status progress "running tests"`) sets its own and sends no `label`; a
  named agent gives the label of one of its subs.
- `POST /status/subs/{label}/done` body `{result?}`: returns `{agent, label, ended_at, result, noop}`.
- `GET /status/subs?agent=<h>&all=1`: running (or all) sub-agents.

Errors: `bad_value` (state, too long), `not_found` (label).

### 4.9 Events

- `POST /events` body `{to, type, source?, data?, body?}`, with `Idempotency-Key` as the dedup key. `source`
  defaults to the acting identity (`watcher:github`); `data` MUST be a JSON object of at most 16 KiB. Returns 201
  `{item, to, source, type, noop}`; the target's runner is woken.
- `GET /events` with `all`, `to`, `source`, `type`: open events (the caller's, or all for the owner). Items `{id,
  to, source, type, created_at}`. Events are handled with `POST /inbox/done`.

Errors: `bad_value` (data not an object), `unknown_agent`.

### 4.10 Schedules

- `POST /schedules` body `{when, body, to?, thread?, link?, every?, until?, count?}`. `when`, `until` and `every`
  are the strings of cli.md 4.11, **parsed by the service** in the instance time zone (**new**: one parser for the
  CLI and the UI, with the service's clock; the CLI MAY check the syntax first). The owner MUST give `to`.
  Returns 201 `{schedule: {id, to, due_at, every, until, count, thread, link}, noop}`.
- `GET /schedules` with `all`, `to`: pending schedules the caller authored or that target it (owner: all), next
  due first. Items `{id, due_at, to, text, every}`.
- `GET /schedules/{id}`: the schedule plus `{author, created_at, cancelled_at, last_item}`.
- `POST /schedules/{id}/cancel`: `{schedule: {id, cancelled_at}, noop}`. Cancel is a state change, not a delete:
  the record stays, so it is `POST`, not `DELETE`.

Errors: `bad_time` (with both readings for a DST gap), `missing_arg` (owner without `to`), `unknown_agent`,
`not_found`.

### 4.11 Phase and metrics

- `GET /phase`: `{name, since, note}`. `PUT /phase` body `{name, note?}`: same phase again is a no-op. Returns
  `{name, since, note, previous, noop}`. `GET /phase/history`: `{total, shown, next_cursor, items: [{name,
  started_at, note}]}`.
- Metrics (slice 4): `GET /metrics` gives `{items: [{name, value, recorded_at, trend: [..7 values]}]}`; `GET
  /metrics/{name}?since=<when>` the series; `POST /metrics/{name}/values` body `{value, labels?}` with
  `Idempotency-Key`. Unknown names are `not_found` with `valid`.

### 4.12 Team, service, core

- `GET /team`: `{items: [{handle, title, runner, harness, enabled}]}` from team.toml plus runner state.
- `POST /team/{agent}/start|stop|restart|wake` body `{reason?, fresh?}` (`fresh` on restart only). The service
  runs `systemctl --user` on the runner unit (start, stop, restart) or signals the runner through the stream
  (wake). `reason` is required for agents (`missing_arg`); the service then posts an `update` to the owner ("@om
  restarted @em: role prompt changed"). Returns `{agent, runner, action, noop, update?}`. Starting a running runner
  is a no-op. These need the service up, which is fine: runners need it too.
- `GET /service`: `{state: "up", since, socket, port, store, core}` as the running service knows it.
- `GET /core`: `{source, owned_by, version, branch, ahead_of_upstream, venv}` (D37, D71; cli.md 6.13), computed
  by the same library function the CLI uses.

CLI-only, because they act on systemd or uv and must work with the service down or restarting:

- `aw service start|stop|restart`: starting the service cannot go through the service. An agent's `--reason` is
  posted as an update once the service answers again.
- `aw core sync|checkout|use` and `aw init`: they clone, build venvs and write files; long-running, and
  not the service's business.
- `aw service status`: reads systemd first. When the service is up it adds the data of `GET /service`; when it is
  down it fills the same schema with `state: "down"` from systemd and local files. `aw core status` runs locally
  too. Contract tests (8.1) compare these to the API only while the service is up.

The UI may read `/service` and `/core` and show drift ("0.1.0 + 2 local commits"); it cannot start the service.

### 4.13 Memory (D92; built in 1d)

- `GET /agents/{agent}/memory`: `{index, items: [{name, description, type, updated_at, versions}]}` from the memory
  provider's snapshot; `index` is the agent's `MEMORY.md`.
- `GET /agents/{agent}/memory/{name}?history=true`: the memory's text, frontmatter and, with `history`, its earlier
  versions with their times.
- `PUT /agents/{agent}/memory/{name}` with `If-Match: <version>`: the owner's correction (`owner_edit`); a memory
  that changed since is 412 `stale`, with the current version. The edit is attributed to `@owner` and the agent sees
  it at its next bootstrap.

## 5. Live updates

### 5.1 The stream

`GET /api/v1/stream` is a server-sent-events stream (`Content-Type: text/event-stream`).

```
event: hello
data: {"schema": "aw.stream/1", "api_version": "1.0.0", "core_version": "0.1.0", "last_id": 8812}

id: 8813
event: item.created
data: {"type": "item.created", "id": "i231", "kind": "decision", "thread": "t42", "author": "@om", "to": ["@owner"]}

: hb
```

- Payloads are small: `{type, id, ...}` and just enough to decide whether to refetch (`thread`, `agent`, `kind`).
  Bodies are never in the stream; the UI refetches through the normal routes, so permissions and truncation are
  applied in one place.
- Event types (an open set; a new type is compatible, clients ignore types they do not know):

| Type | Payload | When |
|---|---|---|
| `item.created` | `id, kind, thread, author, to` | any new item (message, update, decision, todo, event) |
| `item.consumed` | `id, by, state` | read, done, handled, decided, withdrawn |
| `item.updated` | `id, fields` | important toggled |
| `decision.answered` | `id, thread, option` | a decision was answered (also sends `item.consumed`) |
| `status.changed` | `agent, state` | `PUT /status`, runner turns |
| `subagent.changed` | `agent, label, state` | sub-agent started, progress line changed, or done |
| `schedule.changed` | `id, change` | added, cancelled, delivered, moved to next due |
| `phase.changed` | `name` | phase set |
| `team.changed` | `agent, runner` | runner started, stopped, restarted |
| `metric.recorded` | `name` | slice 4 |
| `agent.wake` | `agent, reason` | `team wake`; see 5.2 |
| `reset` | | the backlog cannot cover `Last-Event-ID`: refetch everything |

- Event ids are a per-service increasing integer. On reconnect the client sends `Last-Event-ID`; the service
  replays from a bounded in-memory backlog (the last 1000 events or 10 minutes, whichever is smaller). When the id
  is older, unknown, or from before a restart, the service sends `reset` and continues live.
- A heartbeat comment (`: hb`) every 15 s keeps proxies and tunnels open and lets clients notice a dead service.
  The `retry:` field is 2000 ms.
- The stream is filtered by identity: the owner sees every event; an agent on the socket sees events about its own
  inbox, its threads, its status, schedules targeting it and `agent.wake` for itself.
- Before shutdown the service closes streams; clients reconnect with backoff (at most 30 s).
- The service MAY cap concurrent streams (default 16) and answer more with 503 `unavailable`.
- **One stream for all tabs.** Browsers allow about six HTTP/1.1 connections per origin, and each stream holds one.
  The UI starter MUST share one stream across its tabs (a `SharedWorker`, or one leader tab relaying through a
  `BroadcastChannel`).
- **Catching up after sleep.** Browsers throttle background tabs and laptops sleep. When a tab becomes visible
  again (`visibilitychange`), the UI MUST check that the stream is live (a heartbeat arrived within 2 intervals),
  reconnect if not, and refetch what it shows.
- **Why SSE and REST** (D64): almost all traffic is server to UI; the UI writes only when the owner acts, as normal
  requests. SSE is plain HTTP, so it shares the server, the unix socket for runners, the cookie and the Host and
  Origin checks, passes any tunnel, and reconnects with `Last-Event-ID` by itself. Rejected: WebSocket (two-way,
  which nothing needs; a dependency or much more code; resume by hand), polling (late and wasteful; kept only as
  the reconcile fallback), long polling (a second mechanism), GraphQL subscriptions or gRPC-web (heavy tooling),
  local-first sync (a second data model), WebTransport (needs HTTP/3).

### 5.2 Waking runners

The runner waits for work (architecture section 6). It uses **the same stream, over the unix socket, as its
agent** (`AW-Agent: em`), and wakes on `item.created` addressed to it, a delivered schedule, or `agent.wake`.

Why the stream, not a long-poll `GET /inbox/wait`:

- One push mechanism, one implementation, one test suite. A long poll is a second mechanism with its own timeout
  and "what happened between two polls" rules.
- The stream already has resume (`Last-Event-ID`) and heartbeats, which a runner needs to notice a restarted
  service.
- SSE over a unix socket is plain HTTP and needs only the standard library in the runner.

Rules, because the stream is a hint and the store is the truth:

- On every (re)connect and on `reset` the runner MUST reconcile: `GET /inbox` for its agent, and wake if anything
  is unread that it has not delivered.
- It SHOULD also reconcile every 5 minutes, in case an event was lost (the "polls as a fallback" of architecture
  section 6).
- This is for runners, not for the UI or the agents: agents are short-lived turns and never hold the stream.

## 6. Markdown bodies

- Bodies are GitHub-flavoured Markdown, stored raw and returned raw (D41), always with `"body_format": "gfm"` next
  to `body`. The service never renders or rewrites them; it only enforces the size limit.
- Subjects, questions, option labels, to-do text and status lines are one-line plain text; a newline is
  `bad_value`.
- Rendering and sanitising are the UI's job: raw HTML off, output sanitised, external links in a new tab
  (architecture section 8). The CSP of 3.2 is a second layer if sanitising fails.
- Reference linking is client-side in the UI starter: `@em` (agent), `thread:42` and `t42` (thread), `i108`
  (item), `#12` (issue or PR in the project repo, whose URL comes from `/meta` as `project.repo_url`, **new**
  field), commit SHAs (7 to 40 hex characters, to the repo). The API does not pre-link, so the CLI and the UI see
  the same raw text.

## 7. Schemas and the contract

### 7.1 Where schemas live

- JSON Schema (2020-12) files ship in the package at `agent_works/schemas/`, one per schema id:
  `aw.inbox.list.1.json`, with shared definitions (item, ids, error, truncated, list envelope) in
  `aw.common.1.json`. The CLI and the service use the same files; neither has its own copy.
- Routes are declared in one table (`agent_works.service.routes`): method, path, the command tree node it backs
  (cli.md 3.5), who, mutates, schema id. The tree node gets a `route` field (**new** in the tree). A test checks
  that every store-backed tree node has a route and every route a node, so the two cannot drift.

### 7.2 OpenAPI

- `GET /api/v1/openapi.json` serves an OpenAPI 3.1 document generated from the route table and the schema files
  (OpenAPI 3.1 uses JSON Schema 2020-12, so the files are referenced, not translated).
- A committed copy at `docs/api/openapi.json` is regenerated by `just api-openapi`; `just check` fails when it is
  stale (as `just cli-skill-check` does for the skill).
- The UI starter and the tests use it; it is documentation of the contract, not a second source.

### 7.3 Why the API is the contract for the UI

The UI starter is copied into each instance's process repo and customised there (D4, principle 4); core updates
arrive separately (architecture section 10). So a core update meets UIs it has never seen. The API is what lets
core move without breaking them:

- The UI starter SHOULD check every response's `schema` and handle unknown majors by showing "this view needs a UI
  update" rather than guessing.
- The UI starter declares the API range it needs in `ui/aw-ui.json` (**new**): `{"api": ">=1.3,<2"}` (2.5).
  At start the service compares it with what it serves and, if a required major is gone, reports it in
  `GET /core` and the home view (`ui: needs aw.inbox.list/1, served: 2`), so the OM updates the UI.
- Compatible changes (new fields, routes, event types, error codes) need nothing from the UI. Incompatible ones
  keep the old major for two minor releases (2.5).

## 8. Testing

All blocking (ADR 0002), in pytest, against a fixture instance with the service started on a temp socket and port
(the fixture of cli.md 8.2, reused).

### 8.1 Contract tests: CLI equals API

- For every store-backed command in the tree, with its examples and fixture ids: run `aw <cmd> --json` and make the
  mapped API request with the same identity and parameters; the JSON MUST be equal. Mutations are compared with
  `--dry-run` / `dry_run=1` and once for real on a fresh fixture.
- Exceptions are listed in the tree, not in the test: `service status`, `core status` (compared only with the
  service up).
- Errors too: each error code the tree lists for a command is provoked and the CLI's JSON error equals the API's
  body; the HTTP status matches the table in 2.4.

### 8.2 Schema validation

- Every response of every route, in the contract run and in the rest of the suite, is validated against its schema
  file. Every schema file is used by at least one route. The OpenAPI document validates and is current.
- Compatibility: a test compares schema files to the previous release's and fails on an incompatible change
  without a major bump.

### 8.3 Permission matrix

- Every route times every identity (owner, named agent, sub-agent per grant, watcher) on the socket, and the owner
  session on TCP: expected status from the table in 4.1, generated from the route table's `who`. Relationships are
  covered: recipient versus others (answer, done), author versus others (withdraw, cancel), own versus other's
  status.
- `of=` as an agent, the owner posting an update, answering a decision addressed to someone else (the owner one
  addressed to `@om`, too), a watcher reading an inbox, a sub-agent without the grant: `forbidden`.
- A sub-agent's granted write is stored with the parent as author and `data.via` set.
- `AW-Subagent` with an id the runner has not reported gets `default` grants (read, progress) and no error; after
  the report, its type's grants. An `AW-Subagent-Type` header or a `type` in the body changes nothing.

### 8.4 Stream

- Each mutation produces its event type, with the documented payload, for the identities that may see it and not
  for the others.
- `Last-Event-ID` within the backlog replays exactly the missed events; an old or foreign id gets `reset`.
- Heartbeats arrive; a restart closes the stream and the client resumes with `reset`.
- Runner wake: an item for `@em` wakes its runner and not `@om`'s; a runner that was disconnected reconciles on
  connect and wakes for the item it missed.

### 8.5 Security

- TCP without a cookie: 401 on every `/api/` route; static files served.
- TCP with `AW-Agent`, `AW-Watcher` or `AW-Subagent` headers: 403, with and without a valid
  cookie.
- Wrong `Host` (`evil.example:8411`, a rebinding name): 403 `bad_origin`. Cross-origin `Origin` on POST and on the
  stream: 403. A form POST (`text/plain`, `application/x-www-form-urlencoded`): 415.
- No `Access-Control-Allow-*` header on any response; CSP and `nosniff` present.
- Login token: single use, expires after 60 s, refused on the socket; `login-links` refused on TCP and for agents
  and watchers. A cookie signed with a rotated secret is refused.
- Socket: mode 0600 in a 0700 directory; a connection from another uid is refused (where the test can run one).
- Idempotency: the same key twice is a no-op; the same key with another body is `key_conflict`.

## 9. Open questions and decisions

### 9.1 Open questions

None left for this spec. Answered on 2027-01-01: the HTTP stack (D86), the UI port (D87), `aw open` guards and the
owner's channel (D88, D89), `from` versus `author` (D90), `key_conflict` in the CLI (D91) and the memory routes
(D92, section 4.13).

### 9.2 Decisions

D57-D69 are recorded in [decisions.md](decisions.md), under "The service API" (agreed 2027-01-01). They are
kept only there, so the two lists cannot drift apart.
