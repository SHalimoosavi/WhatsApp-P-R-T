# Verification and test expectations

This document describes the read-only checks in `scripts/`. Commands do not install software or change user configuration.

## Gateway checks

The scripts read `ANTHROPIC_BASE_URL`, `ANTHROPIC_AUTH_TOKEN`, and optionally `ANTHROPIC_MODEL`. Values are never printed. Gateway requests are only sent to loopback URLs accepted by the strict URL validator: `localhost`, `127.0.0.1`, and bracketed IPv6 loopback `[::1]`, optionally with a port and path. Userinfo and lookalike hostnames are rejected. Both routes use the token in the Claude Code-compatible `Authorization: Bearer` header. Curl uses both `--connect-timeout` and `--max-time`.

The `POST /v1/messages` request and route-only probe include `anthropic-version: 2023-06-01`. The authenticated `GET /v1/models` catalogue request deliberately omits that header. On one FreeLLMAPI build reported and tested by the repository owner, the header changes the catalogue response shape: without it, the endpoint returned an OpenAI-style `data` list with boolean `available` fields; with it, the endpoint returned an Anthropic-style list without availability fields. The omission is a compatibility behavior observed on that one build, not a universal FreeLLMAPI contract. Other builds may behave differently.

At the pinned FreeLLMAPI revision [`6e48fe981ad088f80ae5c6597f8bdf99c234b3f5`](https://github.com/tashfeenahmed/freellmapi/tree/6e48fe981ad088f80ae5c6597f8bdf99c234b3f5), source review confirms that the Anthropic-compatible router implements `POST /v1/messages` and that the app mounts that router under the versioned API path ([route handler](https://github.com/tashfeenahmed/freellmapi/blob/6e48fe981ad088f80ae5c6597f8bdf99c234b3f5/server/src/routes/anthropic.ts#L533-L550); [app route mounting](https://github.com/tashfeenahmed/freellmapi/blob/6e48fe981ad088f80ae5c6597f8bdf99c234b3f5/server/src/app.ts#L358-L368)). Therefore, route implementation at that exact revision is source-verified, not UNVERIFIED. This source review does not guarantee every client feature, request variant, provider response, or other upstream revision. The owner's successful Claude Code request and device-run checks are separate empirical evidence for the installed build.

### Messages API status mapping when ANTHROPIC_MODEL is set

| HTTP/response result | Script result | Exit effect |
|---|---|---|
| 2xx + valid JSON with `type: "message"` and `content` array | PASS | no failure |
| 2xx + invalid JSON or wrong response shape | WARN | no failure |
| 401 or 403 | FAIL — gateway rejected credentials | non-zero |
| 404 | FAIL — model not found or route unavailable | non-zero |
| 429 | WARN — reachable, rate-limited | zero unless another check fails |
| 5xx | FAIL — gateway/provider error | non-zero |
| Connection refused, DNS/TLS failure, timeout | FAIL — transport failure | non-zero |
| Other status codes | WARN — model success not established | zero unless another check fails |

A PASS proves that the gateway accepted and answered a request for the selected model with a structurally valid Messages response. It does **not** prove that the model is suitable for coding, instruction following, or any particular workload.

### Route-only probe when ANTHROPIC_MODEL is unset

The route-only probe POSTs an intentionally invalid empty JSON object to `/v1/messages`, with the Anthropic version header. It can elicit a route-level response, but **it cannot confirm that the token is valid**. Only a successful 2xx model request can confirm token acceptance and model response.

| HTTP/transport result | Script result | Exit effect |
|---|---|---|
| 400 | WARN — route responded; token validity not confirmed | zero |
| 401 or 403 | FAIL — gateway rejected credentials | non-zero |
| 5xx | FAIL — gateway/provider error | non-zero |
| Connection refused, DNS/TLS failure, timeout | FAIL — transport failure | non-zero |
| 404, 429, other status | WARN — route/model success not established | zero unless another check fails |

A route-only probe never reports PASS.

### Model catalogue: GET /v1/models

The authenticated catalogue GET intentionally omits `anthropic-version`. The parser recognizes two observed response shapes; neither is a universal provider guarantee.

**OpenAI-style availability catalogue**

The owner reports that, without the Anthropic version header on one FreeLLMAPI build, the response contained a top-level `data` array with model IDs and boolean `available` values. For this shape:

- `available` is the availability field used for the PASS/WARN decision.
- `unavailable_reason` and `execution_status` are optional and counted only when present.
- Missing `available` values are counted separately and cause WARN; they are not treated as unavailable.
- A PASS requires at least one entry with `available=true`.
- Catalogue availability is not a guarantee that a subsequent `POST /v1/messages` request will succeed. On one gateway build, the owner observed requests for entries marked `available=true` returning HTTP 404 (model/route not found), HTTP 502 (provider error), and HTTP 429 (rate limited). These are owner-reported observations from that build, not universal behavior or a model ranking. The catalogue flag describes what the catalogue reports; the Messages request is the actual runtime check.

**Anthropic-style model list**

The owner reports that, with the Anthropic version header on that same build, the endpoint returned an Anthropic-style top-level `data` list. Entries had `type`, `id`, `display_name`, and `created_at`, with top-level pagination metadata such as `has_more`, `first_id`, and `last_id`. This shape does not report availability. The script reports the entry count and explicitly warns that availability cannot be determined; it never invents available/unavailable counts or model availability IDs. If `has_more` is present, its value is reported. When it is true, the script explicitly says the list is paginated and not complete. When it is false or absent, the script does not infer completeness beyond the reported field.

The parser uses Python's JSON decoder and validates the top-level `data` array and entry structure. JSON key order, whitespace/line layout, nested arrays, and null values do not affect parsing. An unrecognized catalogue shape or invalid JSON produces **“Could not parse catalogue”** and no counts. If Python 3 is unavailable, the script degrades to WARN without parsing. Credentials and raw response bodies are never printed.

| Catalogue result | Script result | Exit effect |
|---|---|---|
| OpenAI-style list, at least one `available=true` | PASS — token accepted and available entry exists | no failure |
| OpenAI-style list, no `available=true` entries | WARN — no available entries | zero |
| OpenAI-style list with missing `available` values | WARN — availability missing for some entries | zero |
| Anthropic-style list | INFO — entry count and any supplied `has_more`; WARN — availability cannot be determined | zero |
| Empty list | WARN — catalogue empty | zero |
| Unrecognized shape or JSON parse failure | WARN — “Could not parse catalogue”; no counts | zero |
| 401 or 403 | FAIL — gateway rejected credentials | non-zero |
| Connection/DNS/TLS/timeout error | FAIL — catalogue transport failure | non-zero |
| Other non-200 response | WARN unless 5xx, which is FAIL | as mapped |

When `ANTHROPIC_MODEL` is unset, available catalogue IDs from an OpenAI-style response are printed for inspection only; the script does not recommend or map catalogue names to products or model families. A catalogue entry being available does not establish that it is a chat or coding model. Some catalogue entries are safety or guard classifiers. A PASS on the Messages request proves only that the gateway answered a structurally valid request for that ID; it does not prove coding suitability.

### Credentials and temporary files

The scripts set `umask 077` before creating temporary files, write the bearer header to a private temporary file, and register cleanup for EXIT, INT, and TERM. The files are removed during normal exit and handled signals. A forced process kill or device crash can bypass shell traps; temporary files are still created with restrictive permissions. No credentials are written to logs or output.

## Environment and version interpretation

`OS_RELEASE_FILE` is a test-only override used by the regression suite to point detection at a fixture. When set, it takes precedence over host-only Termux filesystem indicators; the normal runtime default remains `/etc/os-release`. The fixture suite covers Kali, Debian, and Termux with no os-release file.

Kali detection reads `/etc/os-release`; it does not require `PREFIX`. Termux detection uses Termux-specific environment/path indicators. Tool versions vary between Termux and Kali and are informational, not single-version requirements.

Inside proot, the kernel reported by `uname` is the Android host kernel, not a separate Kali kernel. This is expected and must not be interpreted as a Kali kernel version.

## Local regression tests

Run the local mock HTTP server suite from the repository root:

```bash
bash scripts/test-gateway.sh
```

The test suite uses a local loopback server and a fake sentinel token. It covers valid and invalid Messages responses, 401, 403, 404, 429, 500, timeout, connection refusal, both catalogue shapes, strict loopback URL validation, environment detection with `env -i`, and secret-sentinel output checks. The temporary mock requires `anthropic-version` to be absent on GET and present on POST, so the route-specific header behavior is regression-tested without changing the tracked mock server. It does not contact a real provider.

The single CI workflow runs `bash -n` and ShellCheck (`--severity=style`) over every `*.sh` file found in the repository, compiles Python helpers with `python3 -m py_compile`, and runs the mock regression suite. Python compilation and the regression suite use `if: always()` so their results are still reported when ShellCheck fails.

## Owner device validation

The repository owner reports running the prior PR #2 revision on both Android Termux and Kali/NetHunter proot with identical results: **50/50 checks passed in each environment**. The owner also reports live gateway status mapping observations for HTTP 200, 401, 404, 429, and 502, including wrong-token rejection and tests involving classifier models. These are owner-run observations on the owner's installed gateway, not maintainer-run tests and not a guarantee for other FreeLLMAPI builds.

The device evidence predates the latest workflow consolidation, ShellCheck source annotations, and security-review regression case. The current PR head therefore remains **UNTESTED on-device** until the owner reruns it on both Termux and Kali. The current branch's CI evidence must be evaluated separately. The catalogue availability flag is not a guarantee of successful Messages requests; the live 404, 429, and 502 outcomes demonstrate why the runtime request check remains authoritative.

## Owner-reported Android aarch64 environment

Reported versions are examples from the owner's device, not minimums or pinned requirements:

| Tool | Termux | Kali proot |
|---|---:|---:|
| Node.js | 24.22.3 | 24.22.2 |
| npm | 12.2.3 | 12.2.0 |
| Git | 2.56.1 | 2.53.0 |
| GitHub CLI | 2.105.0 | 2.106.0 |
| Claude Code | Not reported | 2.1.332 |

The owner reports that the live /v1/models response shape depends on the anthropic-version request header on one FreeLLMAPI build: the header-less response exposed availability fields, while the header-bearing response returned an Anthropic-style paginated list without availability. This is an observation for that installed build only, not a universal provider contract. A model marked available may still fail at runtime, and classifier entries must not be assumed to be coding models.
