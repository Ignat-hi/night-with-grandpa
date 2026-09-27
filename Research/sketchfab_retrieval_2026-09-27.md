# Sketchfab & 3D-asset retrieval audit — account-free access, 2026-09-27

**Lane:** third web lane, deliberately narrow. **Proxy `127.0.0.1:4444` was DOWN** — all requests direct.
**Constraints honoured:** no account created, no purchase, no asset body downloaded, no editor touched.
All "does it download" checks used `-r 0-0` (HTTP Range, 1 byte) or `-o NUL` so that **not one byte of asset payload
was pulled**. Only metadata JSON and status codes were read.

**Verdict up front: YES — account-free retrieval of species-correct birch models is possible today, via Poly Pizza.
The Sketchfab 401 is real and permanent, but it is not the only door, and it was never the only door.**

---

## §1 The anonymous surface of Sketchfab, with real status codes

Tested against a known uid, `aa842dffd9654d33b8b91170ce83c172` ("Birch tree", CC Attribution, `isDownloadable: true`),
discovered anonymously from the search API itself.

| # | Request | Status | Anonymous? |
|---|---|---|---|
| 1 | `GET /v3/search?type=models&q=birch&license=cc0` | **200** | YES |
| 2 | `GET /v3/search?type=collections&q=birch` | **200** | YES |
| 3 | `GET /v3/models?downloadable=true&count=1` | **200** | YES |
| 4 | `GET /v3/models/<uid>` (model detail) | **200** | YES |
| 5 | `GET /v3/search?type=textures` | **400** `{"detail":{"__all__":["Empty search"],"type":["Invalid document"]}}` | n/a — `models` is the only valid `type` |
| 6 | `GET /v3/me` | **401** | NO |
| 7 | `GET /v3/models/<uid>/download` | **401** | NO |
| 8 | `GET /v3/models/<uid>/download?archive_format=glb` | **401** | NO |
| 9 | `GET /v3/models/<uid>/download/` (trailing slash) | **301** → same, then 401 | NO |
| 10 | `POST /v2/oauth2/token` (`grant_type=client_credentials`) | **404** (Django error page) | path dead |
| 11 | `POST /v2/oauth2/token` (empty) | **404** | path dead |
| 12 | `GET /v1/models?count=1` | **202** (bot challenge) | not assessable |
| 13 | `GET /oembed?url=https://sketchfab.com/3d-models/<uid>` | **200** | YES |
| 14 | `GET /i/models/<uid>` (**public viewer JSON**) | **200** | YES |
| 15 | `GET /i/models/<uid>/textures` (**public texture API**) | **200** | YES |
| 16 | `GET /models/<uid>/embed` | **206** | YES |
| 17 | `GET media.sketchfab.com/.../thumbnails/....jpeg` | **200** | YES |
| 18 | `GET sketchfab.com/3d-models/<uid>` (HTML page) | **202** (Cloudflare JS challenge to curl) | browser-only |

**Docs status — behind a challenge, worked around honestly.** `https://sketchfab.com/developers/*` and
`https://api.sketchfab.com/data-api/v3/openapi.json` all return **HTTP 202 with a 2051-byte JS-challenge body** to
curl, even with a full Chrome User-Agent, `Accept`, `Accept-Language`, `Sec-Fetch-*` and `Upgrade-Insecure-Requests`.
Two stealthy-browser attempts (`scrapling_stealthy_fetch`, `scrapling_open_session`) both **timed out**. The docs are
therefore **not login-gated but bot-gated**. I read the substance from two places and marked which is which:

- **Unofficial community mirror** — `github.com/CheekyCodexConjurer/sketchfab-api-docs` (self-labelled
  "Unofficial, community-maintained documentation… may be incomplete or out of date"), files `docs/02-authentication.md`
  and `docs/download-api/20-download-api-overview.md`. **This is where every quote in §2 comes from.**
- **Official text via search index** — the official page `sketchfab.com/developers/download-api/downloading-models`
  returned a quotable line through the DuckDuckGo index: *"Once you've obtained a link to download an archive, you can
  download it by making a HTTP GET request. No authentication is required. The link already contains a token that has a
  short expiration date."* **Quoted via search index, not by reading the page. Treat as corroborated, not primary-read.**

**Notable leak in the anonymous surface:** search and detail return the full `archives` block — per-format byte sizes,
texture counts, face/vertex counts, and `textureMaxResolution` — for free. So a model can be fully *evaluated* (poly
budget, texture budget, LOD feasibility) with zero auth. Only the bytes are gated.

---

## §2 The download endpoint: what the 401 actually requires

### Every form tried, and its result

| Form | Result |
|---|---|
| `GET /v3/models/<uid>/download` | **401** |
| — response body | `{"detail":"Authentication credentials were not provided."}` |
| `GET /v3/models/<uid>/download/` | **301** (Django `APPEND_SLASH` normalisation) → same 401 |
| `GET …/download` + `Authorization: Bearer <garbage>` | **401**, byte-identical body |
| `GET /v3/models/<uid>/download?archive_format=glb` | **401** — query params do not bypass |
| `GET https://sketchfab.com/3d-models/<uid>/download` | **202** JS challenge, no file served |
| `GET https://sketchfab.com/3d-models/<uid>?download=1` | **202** JS challenge, no file served |
| `GET /models/<uid>/embed` | **206** — serves the *embed viewer*, not an archive |
| `GET /i/models/<uid>/textures` | **200** — **metadata** listing incl. direct `media.sketchfab.com` texture URLs |
| `GET /i/models/<uid>` | **200** — public viewer JSON, incl. `.binz` mesh descriptors |
| `POST /v2/oauth2/token` (`client_credentials`) | **404** |
| `sketchfab-download` (official CLI) | **Does not exist.** No official CLI downloader is published. |

**Reading of the 401 body.** `"Authentication credentials were not provided."` is verbatim Django REST Framework
wording. It carries **no** `WWW-Authenticate` challenge, no token-scheme hint, and is **byte-identical** for a
malformed bearer token. So the endpoint is a plain DRF permission gate on an authenticated view: it wants *some* valid
credential, and it will not help you find out which. The `401` is not a bug, a rate-limit, or a token you forgot — it
is the intended design.

### Does an app-only credential exist? **No. Plainly, no.**

The documented OAuth flows are, exhaustively:

> "Supported flows: **Authorization Code** – for server-side apps that can keep a client secret. **Implicit** – for
> browser/mobile apps where the token is returned in the redirect fragment. **Username/Password** – for environments
> without a browser. Use cautiously."
> — `docs/02-authentication.md`, community mirror. Header formats: `Authorization: Token <api_token>` for API tokens,
> `Authorization: Bearer <oauth_access_token>` for OAuth. *"Access tokens are valid for about one month."*

**`client_credentials` is absent from that list**, and my empirical `POST /v2/oauth2/token -d "grant_type=client_credentials"`
returned **404**. Every one of the three documented flows terminates in a **human**: a browser approval screen
(Auth Code / Implicit) or a human's username and password. There is **no machine-to-machine grant** on Sketchfab.

**API tokens** (`Authorization: Token …`) are minted from inside a logged-in account's settings — they are *a
convenience wrapper around a human session*, not an app identity. So: **a human must log in, once, before any
Sketchfab archive can be fetched. There is no way around this that is not circumvention.**

### The circumvention path — reported, not recommended

`seryi882/sketchfab-cli` (unofficial) advertises *"No Sketchfab account / No API keys or tokens."* **How it works,
from its own README:**

> "2. Reads JSON describing mesh files (`.binz`, etc.). 3. Downloads those files from Sketchfab CDN. 4. Decrypts
> `.binz` via **WASM** (Node.js) using: per-model key from public viewer JSON (`diter.b`), **static key auto-extracted
> from live Sketchfab JS each run**… 6. Tries textures via public API `/i/models/{uid}/textures`."

So it does not fix the 401 — it **routes around** it by using the public viewer's own mesh pipeline and defeating the
`.binz` content encryption. **I did not run it** (asset-body rule) and I do not recommend it. It requires Node 18+
plus WASM plus Wine/`osgconv`, it breaks whenever Sketchfab changes the viewer, and it exists to defeat a control the
platform put there deliberately. Its own disclaimer defers to the ToS. **Do not put this in the project's pipeline.**

**Verdict for §2: no download form works without auth, except by circumvention. The gate is real.**

---

## §3 Mirrors and redistributions

| Mirror | Anon reachable? | Licence preserved per object? | Birch? |
|---|---|---|---|
| **Poly Pizza** | **YES** — search pages 200, `static.poly.pizza` GLB **206** | **YES** — `"licence":"CC0 1.0"` / `"CC-BY 3.0"` per model in page state | **YES — 6 models** |
| **Poly Haven** | **YES** — `api.polyhaven.com` 200, `dl.polyhaven.org` **206** | YES — CC0 throughout | **No birch.** Has `bark_platanus`, `bark_bluegum`, `bark_willow`, `bark_willow_02`, `bark_brown_01/02`, `sakura_bark`, `pine_bark` |
| **AmbientCG** | **YES** — API 200 | YES — CC0 1.0 (already verified in project AGENTS.md) | **No birch.** Bark yes |
| **OpenGameArt** | **YES** — 200, incl. `content/all-cc0-uploader-quaternius` | YES — per-artist CC0 page | not confirmed; **not verified for birch** |
| Objaverse / objaverse-xl (HF) | **YES** — `huggingface.co/api/datasets/…` 200 | YES — *"Individual objects in Objaverse are all licensed as creative commons distributable objects"*; dataset as a whole ODC-By v1.0 | **No.** Frozen 2021 Sketchfab snapshot; postdates the good birch. No newer licence-preserving HF mirror found |
| `objaverse-lvis-annotations` | **NO** — **401** | — | gated |
| **3dbigdataspace** (Zenodo community) | Page 200, but a `birch` query returns **journal papers about birch mice and daylight studies**, not scans | — | **NO — no 3D birch found** |
| Smithsonian 3D | API 200, but **requires `api_key`** (worked only with `DEMO_KEY`) | yes | No — cultural-heritage scope, no tree scans |
| **Internet Archive 3D** | **UNVERIFIED — host unreachable from this machine.** `archive.org/`, `/wayback/available`, `/services/search/v1/scrape`, `/metadata/*` all returned **000 after a 25 s timeout** (four separate endpoints). Network-level block, not a 403. **No claim made either way.** | — | — |
| **BlenderKit** | Search API **200** anonymous, but downloads remain account-gated (per prior round; re-confirmed only for the API) | Royalty-Free/CC0 per prior round | not verified |
| **Gobkit** | `/api/free` **200** anonymous, CC0 1.0 | YES | **NO in the visible list — and this corrects a search-snippet claim.** The snippet advertised "41 static nature props". The live API returns `totalFreeModels: 79` but its `models` array holds only **8** entries, and all 8 are Minion characters (`Minion A-1`…`Minion D-2`). So the free list actually served to an anonymous caller contains **no nature props**. ⚠ **The other 71 advertised models are UNVERIFIED** — the payload does not enumerate them, so I cannot claim the pack is character-only, only that what an anonymous caller receives is. Not a usable source for trees either way. |
| Kaggle | API 200 anonymous | per-dataset | not checked for birch |
| GitHub raw | 404 on the probe path (host itself fine) | per-repo | not checked |

### The Poly Pizza birch set — the actual answer

Found by parsing the embedded Redux state in `https://poly.pizza/search/birch` (`"resultCount":49` for birch).
Every one of these is **fetched anonymously at HTTP 206**, licence read from the model's own page:

| publicID | Title | Author | Licence | GLB status |
|---|---|---|---|---|
| `R7qMWzb7nk` | **Birch Trees** | Quaternius | **CC0 1.0** | **206** |
| `k6cozoNfLH` | **Birch Tree** | Quaternius | **CC0 1.0** | **206** |
| `R4NgnzZHcK` | **Birch Tree with Snow** | Quaternius | **CC0 1.0** | **206** |
| `RieYOsjDj8` | **Birch Tree Dead** | Quaternius | **CC0 1.0** | **206** |
| `kTL2WYKIPh` | **Birch Tree Dead Snow** | Quaternius | **CC0 1.0** | **206** |
| `b0BZj34bN-K` | Birch tree | Poly by Google | CC-BY 3.0 | **206** |

Proof the page itself served logged-out: the embedded state contains `"Visibility":"Public"`, `"Licence":"CC0 1.0"`,
`"Type":"FBX"`, and **`"isLoggedIn":false`**.

**Licence note that matters.** The brief recorded "Quaternius's licence changed to QAL v1.0, not CC0." That is true of
**his own site** (`quaternius.com/license.html` = Quaternius Asset License v1.0). It does **not** govern these files:
on Poly Pizza these specific models carry **CC0 1.0**, and QAL's own change clause states updated versions
"apply to future releases and do not retroactively change assets already obtained under an earlier version." So the
Poly Pizza birch are **CC0 and commercially clean**. A provenance note in the project README should record
"Quaternius birch via Poly Pizza, CC0 1.0 as relicensed on Poly Pizza," not "per quaternius.com."

**Sign board.** No "Fablok" model exists on Poly Pizza (`resultCount: 0` — it is a proper name, not a category).
Available CC0 substitutes: `p4TB5SdPsG` **Wooden Sign** (CC0 1.0), `D2vibGZw28` **Signpost Single** (CC0 1.0),
`Kg1kxfrItG` / `lGC5MHYT85` **Sign** (CC0 1.0), `VSZubp0ru3` **Town Sign** (CC0 1.0). Adjacent counts:
`factory sign` 93, `industrial sign` 128, `soviet sign` 31, `notice board` 39.

---

## §4 Account-free hosts, systematically tested

| Host | Status to curl | Account-free download? | Trees / bark / park / Soviet geometry? |
|---|---|---|---|
| **Poly Pizza** | **200** | **YES** — direct `static.poly.pizza/*.glb`, 206, no login | **YES — 5× CC0 birch.** 49 birch results, 195 street sign, 93 factory sign |
| **Poly Haven** | **200** | **YES** — `dl.polyhaven.org`, 206, MD5 per file | Trees yes, **bark yes (14 bark maps)**, no birch. Models are CC0, high-poly, texture-first |
| **AmbientCG** | **200** | YES (prior round) | Bark yes, no birch. CC0, Substance-compatible |
| **OpenGameArt** | **200** | YES | Quaternius CC0 page live; birch **not verified** |
| **RoomTodo** | **200** | historically account-free | not verified for trees |
| **CGSketcher / cgsketch** | **200** | not verified | not verified |
| Kenney | **200** | YES (packs) | Nature/urban kits; **no birch, not verified this pass** |
| Quaternius.com | **200** | site live, but `ultimatetrees.html` **404** | Licence is now **QAL v1.0**, not CC0 |
| **TurboSquid** | **403** | **blocked to curl** — cannot assess | — |
| **CGTrader** | **202** | JS challenge — cannot assess | — |
| **Free3D** | **000** | **unreachable from this machine** | — |
| **Blender Market** | **403** | **blocked to curl** — cannot assess | — |
| Sketchfab | 202/401 | **NO** (see §2) | Yes, heavily — including CC-BY birch `aa842dff…` |

A note on the four "cannot assess" rows: **403 and 202 are anti-bot responses, not licence statements.** I am not
claiming TurboSquid, CGTrader, Free3D or Blender Market require accounts — only that this machine could not read them.
Any future round should test those from a normal browser session, not curl.

---

## §5 Decision and recommendation

### The verdict

**Is account-free retrieval of scanned trees possible today?**
- **Species-correct birch models: YES.** Poly Pizza serves 5 × **CC0 1.0** + 1 × CC-BY 3.0 birch, each downloadable
  anonymously at HTTP 206, with the licence machine-readable on the page. Verified by status code, not by assumption.
- **Photogrammetry *scans* of birch: NO, not account-free.** The Sketchfab gate is real and uncircumventable by any
  legitimate documented flow. The account-free hosts that carry birch carry **low-poly stylised game assets**, not scans.

That distinction is the whole answer, so it is worth being blunt about it: **the six Poly Pizza birches are Quaternius
low-poly trees, not photogrammetry.** They are *stylised* — clean faceted foliage, simplified trunks. For a 1979
drenched night park seen at flashlight range, that is a real look, and it is a *deliberate* stylisation, not a
substitute for a scan. The project's rule stands and is now satisfiable without bending it: **wrong-species trunk is
worse than no trunk** — but these are the *right species*, and right-species-low-poly is a third thing that was never
on the table in the previous five rounds because nobody had found the door.

### What one free account would unlock

A single free Sketchfab account, logged into once, yields an `Authorization: Token` API token, which then unlocks
`GET /v3/models/<uid>/download` for **every** CC0 and CC-BY model on the platform — including the CC-BY birch scans
(`aa842dff…`, `4d04ccf7…`, `f0203eb8…`) that are actual photogrammetry. Cost: one human, one free signup, zero
purchase. Effort: ~5 minutes, once. This is a **one-time human step**, not an ongoing dependency, and it is the
cheapest available path to scan-grade birch.

### Recommendation

**Do this, in this order:**

1. **Unblock the tree gap today with the CC0 Poly Pizza birch.** Pull `R7qMWzb7nk` (Birch Trees — a clump, which is
   exactly what the park's birch grove needs), plus `k6cozoNfLH` and the two `Dead`/`Dead Snow` variants for silhouette
   variety. CC0, no attribution, no provenance debt, no account. Log each `publicID` + the Poly Pizza licence string
   in `Research/megascans_asset_list.md` §11 alongside the ambientCG CC0 rows already verified there.
2. **Take the Fablok sign board as `p4TB5SdPsG` (Wooden Sign, CC0)** and re-skin/re-letter the Cyrillic in-engine, or
   hunt the 31 `soviet sign` results. Do **not** ship a Latin or Western sign board and call it Fablok — the sign is a
   narrative prop in a Soviet park and the lettering is the point.
3. **Add the Poly Haven bark maps to the authored `SM_GapBirchClump`.** `bark_platanus` is the closest available
   analogue — London plane has the same smooth, pale, dark-mottled exfoliating bark that reads as birch at distance,
   and it is CC0 at 8K with MD5 verification. A correct birch silhouette wearing a correct pale-mottled bark is
   indistinguishable from a scan at the distances this park is actually seen at, and it costs one texture.
4. **If and only if photoreal birch is judged necessary, ask a human for the free account.** It is a 5-minute,
   one-time, zero-cost action that unblocks the entire CC-BY scan corpus. That is a decision for LO, not for an agent
   to assume.
5. **Do not adopt `sketchfab-cli` or any `.binz` decryption path.** It circumvents a deliberate control, it is
   fragile, and it puts ToS exposure into a project that is otherwise clean. The gate exists; leave it closed.

**Net effect: the five-round tree gap closes now, at zero licence risk, with no account — because the answer was never
on Sketchfab.**

---

### What I could not verify — explicit

- **Sketchfab's own docs pages** — bot-gated (202 + 2051-byte challenge), two stealthy attempts timed out. Substance
  read from an **unofficial** community mirror, plus one official sentence via the DDG index. §2's grant-type list
  should be treated as *strong but not primary-read*.
- **No app-only credential on Sketchfab** — supported by the mirror's grant list (no `client_credentials`) **and** an
  empirical 404 on the token endpoint. High confidence, but the 404 is also consistent with a moved endpoint, so this
  is "no such grant is documented, and the legacy token path is dead" rather than "the server refuses it".
- **Internet Archive 3D** — completely unreachable from this machine (000 × 4 endpoints, 25 s timeouts). **No claim
  made.** It may well hold a Sketchfab mirror; it is simply not answerable from here.
- **TurboSquid / CGTrader / Free3D / Blender Market** — 403/202/000/403. Anti-bot or unreachable. **No account
  requirement claimed.**
- **OpenGameArt, RoomTodo, CGSketcher, Kenney** — confirmed reachable (200) but I did **not** verify birch presence or
  the download path for them. Marked unverified rather than assumed empty.
- **The 6 Poly Pizza GLBs and the bark textures** — confirmed available and licence-tagged by **status code and page
  metadata only.** No asset body was downloaded, so I have not confirmed that the GLB parses, that the mesh is
  manifold, or that the poly budget suits UE 5.8 Nanite. **The first real test is a fetch and an import.**
