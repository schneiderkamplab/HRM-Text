---
type: Technical Reference
title: Optional Mimir web search
description: Opt-in app search through a Cloudflare Worker with private D1 mapping to Jina credentials.
tags: [mimir, search, cloudflare, privacy]
status: draft
last_updated: 2026-12-14
confidence: high
---
# Optional Mimir search — unreleased 0.1.4

The Flutter app now provides a separate online-search permission, masked key
setting, and explicit search dialog. Only the query is transmitted to the Mimir
Worker and Jina. Results may be appended to the user's draft; there is no automatic
conversation upload or autonomous tool calling. Remembered Mimir keys are kept in
platform secure storage, never the chat archive or feedback export. The app has
no Jina or Cloudflare administrator credentials. Network failures and unavailable
secure storage do not prevent offline chat.

The existing feedback Worker's `/v1/search` route uses D1 `search_keys` to map
SHA-256 Mimir key hashes to Jina credentials. There are no public mapping-management
routes. Native rate limits and atomic D1 daily admission bound requests. The
requested logo-derived local test key remains outside source/assets and is
predictable: use random keys for real distribution.

See the [service runbook](../../../services/feedback/SEARCH.md) for administration,
limits, platform dependencies, deployment evidence and remaining live-provider
validation. The schema and endpoint are deployed; the requested local test
mapping was provisioned from a private credential file. A live endpoint search
returned HTTP 200 and five results. The real Mac app also retrieved five
results and inserted them into its focused draft. Search was switched off again
after testing. No 0.1.4 release or tag was created.

## Related 0.1.4 corrections

The composer regains focus after completion, cancellation or failure, after the
field is enabled again. An open dialog retains its own focus. Desktop success and
iOS cancellation/error/dialog behavior are covered by widget tests.

The local app retained an old saved stock system prompt. Exact former defaults
are now refreshed to the current concise prompt describing Danish Foundation
Models as a **Danish research collaboration**; genuinely customized prompts are
preserved. This supersedes the earlier app-page statement that saved profiles
always keep the older shipped default.

New dependency: `flutter_secure_storage` 11.2.0. macOS uses the login keychain
without data-protection/shared-keychain provisioning. Linux builds need
`libsecret-1-dev` (added to desktop CI); runtime needs `libsecret-1-0`, with a
Secret Service for persistence. Android backup is disabled to avoid restoring
encrypted credentials without their device keystore keys. The macOS release build, Flutter analysis, all 58 app tests and nine Worker
tests pass. The test key was saved through the local Mac settings UI, with search
left off; credential scans found no test key in changed source or app code/assets.
Other-platform package validation remains necessary before publishing 0.1.4.

## Key visibility — 2026-09-23

The search-key field loads the configured Mimir key and masks it with stars. An
eye button reveals/hides saved and edited values. Saving keeps the field filled
and hides it again; reopening settings also starts hidden. Forgetting clears it.
The Jina key remains server-side. A widget test covers load, edit, save, reveal,
reopen and forget.

## Model-requested searches — 2026-09-23

Superseded: the initial manual-only behavior described above. The app now supplies
an OpenAI-format `web_search(query)` function definition through the model's own
chat template when search is enabled and configured. Native generation stops at
the tool-call delimiter; the app invokes the existing Worker and resumes with an
OpenAI-style tool response. Two searches per answer, cancellation during HTTP,
malformed-call rejection and an explicit searching status bound the loop.
Queries may contain information from the conversation; settings now say so.
The Jina credential remains exclusively server-side.

Completed assistant turns carry a `toolContext` transcript, retaining complete
user/assistant pairs for the existing archive and compaction bookkeeping. Native
rendering expands it into assistant tool calls and tool responses; compaction
includes tool references as untrusted source data. Tool definitions/results
count toward context capacity. Search-enabled turns currently reset KV around
tool configuration/compaction; normal offline MixedLM caching is unchanged.

Validation: all 65 app tests, 82 native CPU text checks, compaction tests and the
Metal asynchronous runtime smoke suite with `--mixed-lm --search-tool` pass.
A separate real Q4/Metal → Worker → Jina → model test produced a tool call, live
results, and a final answer with source URLs. The full Mac UI also passed with
the selected BF16 model: one search, five results, a Danish answer and persisted
tool messages. That answer omitted source URLs despite the request, so model
citation adherence remains imperfect. See the
[runbook](../../../services/feedback/SEARCH.md) for reproducible offline tests
and remaining platform qualification. No app release was created.

## Manual search removed — 2026-09-23

Superseded: the separate search dialog and draft insertion described in the
initial implementation above. The toolbar search button and manual dialog have
been removed at the user's request. Search is now available only through the
model tool during chat, gated by **Allow online search** and a configured key.
Search settings and the masked key field remain available.

## Release authorization — 2026-09-23

The user authorized publishing 0.1.4 and preparing iOS TestFlight. This supersedes
prior unreleased-only instructions. See the [TestFlight handoff](../../../native/app/TESTFLIGHT.md):
no valid signing identities or iOS development team are configured on this Mac;
Apple signing/upload and real-device qualification remain outstanding.

TestFlight preparation also updated the iOS CocoaPods lock, replaced the launch
placeholder with Mimir artwork, and attached the secure-storage plugin's required
keychain entitlement in all Runner build modes. Signed physical-device key
persistence still needs qualification.

Release packaging evidence: 0.1.4 (build 6) packages for macOS/Android/Linux/Windows
include the corrected Q4_K_M. [CI 35839460412](https://github.com/schneiderkamplab/HRM-Text/actions/runs/35839460412)
passed 65 app tests, analysis, native policy/compaction and packaged backend probes
on Linux/Windows. Mounted macOS API smoke, Android signature/alignment, all model
hashes and desktop manifests passed. Private test credentials were absent from
all package scans. Local iOS archive passes unsigned build/asset validation;
physical-device/signing and Android Vulkan qualification remain open. Packages:
`logs/packages/release-0.1.4/`; evidence: `logs/release-0.1.4-*`.

### 0.1.4 published

[DFM Mimir 0.1.4](https://github.com/schneiderkamplab/HRM-Text/releases/tag/dfm-mimir-v0.1.4)
was published as Latest, non-prerelease, on 2026-09-23 at 09:09:51 UTC. Tag
`dfm-mimir-v0.1.4` points to `f5edf5184d96731168aea31c07d42d144da85f1d`.
All four packages and four checksum files match GitHub's recorded SHA-256/size;
the release body matches `native/app/releases/0.1.4.md`. This supersedes draft
status above. No Apple/TestFlight upload occurred; the handoff's signing and
physical-device checks remain outstanding.

## Alternative SearXNG provider — 2026-12-11

Supersedes the Mimir-key-only prerequisite above: Settings → Online → Search
now offers Mimir service (existing default) or SearXNG (no API key). Online search
remains opt-in. The default SearXNG endpoint is
`http://130.225.164.228:8000/search/search`; users can save another HTTP/HTTPS URL.
Provider/URL persist in the existing local archive; Mimir credentials stay in
secure storage/session memory and are never forwarded to SearXNG. Direct GET
requests add encoded `q` and `format=json`, retaining optional URL parameters
such as `engines=wikipedia`. The model uses the same bounded `web_search` loop.
No Cloudflare changes or automatic fallback are involved.

Responses normalize `content` into the existing description field, filter
invalid result URLs, cap response bytes at 1 MiB and output at five results,
with bounded text and a 60-second cancellable operation. Provider/URL changes,
disabling search and Stop cancel active requests. Redirects are not followed.
HTTP/JSON/provider failures leave offline chat available.

Apple ATS arbitrary-load allowance and Android cleartext permission support
user-selected HTTP endpoints, including the default IP literal. The settings
explicitly disclose unencrypted HTTP queries; built-in Mimir/feedback/download
URLs remain HTTPS and Apple still uses URLSession, without a new TLS backend.
This transport allowance must be explained in future store-review notes.

Validation: all 80 offline unit/widget tests pass, including cancellation,
archive reopening, masked-key regression, URL validation and response failures;
Flutter analysis is clean. Live default-endpoint curl, macOS integration smoke
and iOS 27 simulator integration smoke all pass with a fixed public query,
without credentials. Explicit live test:
`flutter test integration_test/search_provider_test.dart -d macos` (or simulator
ID). Apple plist validation passes. OKF validation passes with zero errors and
15 pre-existing unresolved-link warnings. Use `uv run --no-project --with pyyaml
python scripts/validate_okf.py wiki` on this host; system Python lacks PyYAML.
Android/Linux/Windows runtime qualification has not been performed for this
change. No release published.

## Page reading and clickable URLs — 2026-12-11

The open chat revealed that search snippets could not answer a question about a
provided Norwegian summit URL. Added `read_url(url)` alongside `web_search` in
the GGUF-rendered tool schema and generalized the strict tool-call dispatcher.
The initial online search/provider gate was superseded later on 2026-12-11:
**Allow web page reading** is now an independent, persisted, default-off switch
under Settings → Online. It needs no search key. Disabled tools are omitted from
the model schema and rejected at dispatch; disabling reading cancels requests.
Search and page reading retain the shared two-request-per-answer limit.
Controller cancellation covers both operations. The page request goes directly
to the destination without Mimir/Jina credentials. HTML/plain text extraction
uses `html`; `punycoder` canonicalizes international host names. Responses have a
1 MiB cap, extracted text a 10,000-character cap, and three validated redirects
maximum (no HTTPS downgrade). Scripts/images/subresources are not loaded.
Model context labels the tool and escapes chat-template delimiters as before.
The status distinguishes page reading from search.

Supersedes copy-only links: markdown link dialogs now offer **Open in browser**
for HTTP(S) destinations, while non-web schemes remain copy-only. User text stays
literal with clickable HTTP(S) URLs. No URLs open just from rendering a message.
Page reading is not a browser: PDF, authenticated and JavaScript-only content
remain unsupported. Dependencies added: html and punycoder (pure Dart).

Validation: all 85 app unit/widget tests and Flutter analysis pass. Tests cover
Unicode host conversion, text extraction, redirect/size/type limits, permission
checks, literal clickable URLs, and read_url model-loop/transcript identity.
Live macOS and iOS 27 simulator tests fetched the exact supplied summit page
and verified participant text including “Schneider”; SearXNG smoke also still
passes on both. Rebuilt/reopened the normal macOS debug app on the existing
conversation. Page-fetch plumbing is verified; model choice to call a tool and
answer accuracy are not guaranteed. No release or commit made.


### Independent toggle and actual model test — 2026-12-11

All 86 unit/widget tests pass and Flutter analysis is clean, including default-off,
independent tool advertisement and saved/restored page permission. The rebuilt
macOS debug app was exercised through its UI with DFM-Mimir-v1.5 Q4_K_M,
Metal, MixedLM and an 8192-token context. Enabled the page-reading toggle and
asked the supplied summit URL for its confirmed SDU participants.

The persisted transcript proves two `read_url` calls to that exact URL and real
page text returned (10,000 characters, `truncated: true`). Both correct names,
Gianluca Barmina and Peter Schneider-Kamp, were present in the tool results.
However, the model answered “Giancarlo Barmina” and omitted Peter and the requested
citation. **Retrieval passed; model answer accuracy failed this live test.** Do
not describe page access as guaranteeing correct extraction or a complete page.
The local evidence is `outputs/page-reading-2026-12-11/live-macos-transcript.json`
(public test prompt/page only; ignored output, not bundled). No release made.


## Release 0.1.6 preparation — 2026-12-11

Supersedes the original Mimir-provider default: SearXNG is now selected for new
settings and archives without an explicit provider. Saved `mimir`/`searxng` choices
are preserved. Search and page reading both remain independently off by default.
User authorized a new GitHub and Apple store release; version 0.1.6/build 15 is
being prepared with unchanged v1.5 Q4_K_M weights. Page reading stays model-driven;
the user intends to train tool use, not add automatic URL retrieval. Privacy text
now covers direct SearXNG and website requests and the default HTTP transport.
Publication and Apple submission are not yet verified.


### 0.1.6 packaging progress

87 Flutter tests and analysis pass. Signed iOS and macOS 0.1.6 (15) archives
passed the OS-TLS, model, entitlement, symbol and credential-marker audits.
iOS upload succeeded; macOS upload and desktop packages remain in progress.
Privacy page deployment succeeded. Windows CI needed `unzip` installed before
flutter-action (runner no longer supplied it). Android Vulkan compilation required
linking ggml-vulkan to the SPIRV-Headers CMake interface target in the app runtime,
because its headers no longer share the Vulkan SDK include root. No hardware
qualification follows from compilation. Full OKF validation after pulling main
found an existing oversized request-shared-eval-scheduler concept; unrelated to
the app changes. App Store Connect is signed out, so review submission is pending.

### 2026-12-12 — 0.1.6 distribution

Supersedes the packaging and sign-in status above. [GitHub release](https://github.com/schneiderkamplab/HRM-Text/releases/tag/dfm-mimir-v0.1.6)
published with four packages and four verified SHA-256 sidecars. CI run
48801463312 produced the Linux and Windows CPU bundles. All manifest hashes
matched. Windows reported a dirty checkout during packaging. Normalize CRLF
in Windows checksum files before checking with macOS shasum.

SDU iOS and macOS 0.1.5 are Ready for Distribution after manual release of
Mac build 14. Both 0.1.6 builds (15) uploaded and show Ready to Submit in
TestFlight following OS-only encryption answers. Creating either store version
requires the SDU Account Holder to accept the updated Apple Developer Program
License Agreement. No 0.1.6 App Review submission yet. Apple also displayed
mainland China security assessment and AIGC filing notices for January 31, 2027.

### 2026-12-14 — Apple review submissions

Supersedes the December 12 agreement blocker. SDU submitted DFM Mimir
0.1.6 build 15 for [iOS](https://appstoreconnect.apple.com/apps/6818524811/distribution/reviewsubmissions/details/c2f2a706-5008-4697-9e9d-1c7d7143eeb9)
and [macOS](https://appstoreconnect.apple.com/apps/6818524811/distribution/reviewsubmissions/details/6a1225af-79b2-4652-aba1-824d89f9b0f4).
Both showed Waiting for Review with automatic release after approval.
