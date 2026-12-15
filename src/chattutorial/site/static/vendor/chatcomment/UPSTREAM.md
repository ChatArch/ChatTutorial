# ChatComment frontend

Fixed upstream: ChatArch/ChatComment v0.4.0, commit dbff74efdc415b8ebd2d1a1232353f12603872ca
(`src/chatcomment/static/widget.js` and `widget.css`). MIT, Copyright (c) 2026 ChatArch; see LICENSE.

Local browser-only adaptation: an ES module `mount` export, a stylesheet URL relative to the module, an en/zh UI
dictionary (`locale.js`), and a `locale` option whose `setLocale` updates the interface without re-fetching. Request
paths, payloads, credentials and the CSRF flow are those of upstream.

API: `await mount({target, api, site, page, csrfEndpoint?, locale?})` returns `{refresh, setLocale}`.
