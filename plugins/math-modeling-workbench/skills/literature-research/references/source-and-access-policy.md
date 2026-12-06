# Source and access policy

## Retrieval routes

1. Prefer official datasets, publisher pages, DOI records, Crossref, OpenAlex, Semantic Scholar, DOAJ, arXiv, PubMed, IEEE Xplore, ACM Digital Library, Web of Science, Scopus, CNKI, Zenodo, government portals, standards databases, and institutional repositories as applicable to the discipline and lawful access available.
2. Use Google Scholar primarily to discover titles, citations, versions, and related work. Record the exact query and access outcome even when Scholar presents a CAPTCHA or blocks automation. Follow DOI, publisher, author, repository, or lawful open-access links for verification and retrieval.
3. Treat blogs, aggregators, AI summaries, and secondary tutorials as discovery aids unless the claim itself concerns that source.

## Access classes

- `open`: Publicly accessible without authentication. Codex may retrieve and save it when the site's terms and license permit.
- `institutional`: Available through the user's legitimate school subscription. The user signs in directly in the selected browser; Codex resumes only after the session is authenticated.
- `restricted`: Requires a special application, individual approval, purchase, invitation, or access outside the user's current entitlement. Record the gap and ask the user to obtain the material separately.

## Credential safety

- Never ask the user to paste a password, one-time code, cookie, session token, recovery code, or private key into chat.
- Never write credentials to `AGENTS.md`, `.codex/config.toml`, `.env`, source code, scripts, logs, or the source registry.
- Prefer the built-in browser for ordinary public research. Use the user's existing signed-in Chrome profile only when institutional access or a site incompatibility requires it and the user has approved the switch. This project does not use Edge.
- The built-in browser has a separate profile. If used, pause and let the user type credentials directly into the page or secure sign-in UI.
- If access requires campus VPN or a library proxy, ask the user to connect it themselves before retrying.

## Evidence quality

- Record DOI or another stable identifier whenever available.
- Verify bibliographic metadata against an authoritative source.
- Record access date, access class, local path, relevance, verification state, and the claim or model component supported.
- Keep rejected sources in the registry with a short reason so searches are not repeated.
- Do not use a source as decisive evidence when only the title or search-result snippet was inspected.
- Do not count multiple mirrors, preprint/publisher copies, or papers that repeat the same dataset as independent corroboration.
- A literature stage is not complete until exact/near-exact, mechanism/experiment, method/algorithm, parameter/data/standard, and validation/failure needs are covered or explicitly logged as unresolved/not applicable, with saturation evidence and modeling impact.

## Retrieval limits

Do not automate high-volume scraping, evade bot detection, rotate identities, solve or bypass CAPTCHAs, circumvent paywalls, or download beyond the user's lawful entitlement. When a site blocks automation, use an open index or repository, or ask the user to download the document manually.
