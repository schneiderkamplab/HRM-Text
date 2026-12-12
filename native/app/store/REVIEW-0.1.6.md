# DFM Mimir 0.1.6 (15) review notes

This update adds optional SearXNG search and experimental URL reading. Both are off
by default. No sign-in or key is needed for offline chat or SearXNG. In Settings →
Online, enable online search and select SearXNG; the preselected endpoint is
http://130.225.164.228:8000/search/search. The URL is configurable, including HTTPS.
HTTP queries are unencrypted, as disclosed in settings and the privacy policy.
The ATS exception supports these user-configurable HTTP search/page destinations;
HTTPS uses Apple's URLSession. No bundled non-OS TLS implementation was added.

Allow web page reading is a separate default-off permission. The model can fetch
HTML/plain text directly from a supplied URL; accuracy depends on model training.
No external AI inference is used. DFM Mimir runs its bundled model locally and does
not call ChatGPT, OpenAI services or OpenAI endpoints. The optional macOS local
Chat Completions API is an on-device server for local clients. Its server entitlement
is required when enabled in Settings → Advanced; the default bind is loopback.

What's New: Optional key-free SearXNG search, configurable search provider and URL,
independently controlled web page reading, and clickable links in chat. Online
features remain off by default. Existing provider choices are preserved.

Submission state: Both builds are Ready to Submit in TestFlight. As of 12 December 2026, Apple requires the SDU Account Holder to accept the updated Apple Developer Program License Agreement before creating either App Store version.
