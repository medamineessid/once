# Privacy checklist — evidence, screenshots and demo notes

Status: current
Last verified: 2026-12-17 · `bb2f645` (`pilot/integration`) — checklist only; no bundle has been reviewed with it yet
Owner: lane C (proof and delivery)

This is a human gate, not proof that the code redacts. The recorder clears text
and keys only for events marked as password fields
(`recorder/redaction.py:10-16`); it does not scrub screenshots, logs, workflow
JSON or text pasted into a pull request. A person has to read the artefact.

## What it covers

Every artefact that leaves the machine or enters the repository:

- files under `docs/evidence/`, `docs_recovery/evidence/` and `shots/`
- run logs, workflow JSON, terminal output and database rows
- capture images, issue and pull-request text, and demo notes

If an artefact does not support a claim in the run sheet, do not commit it.

## Never commit

| Kind | Examples | Use instead |
| --- | --- | --- |
| Credentials | passwords, tokens, API keys, cookies, private keys | remove at the source; a committed key is leaked, so revoke it |
| Identity | account names, emails, real names, avatars, hostnames | `<person>`, `<user>`, `<machine>` |
| Paths | `C:\Users\<name>`, home directories, machine-specific roots | `C:\Users\<user>`, `<repo>` |
| Content | invoices, customer data, other apps' text, clipboard, messages | crop, blur or do not capture |
| Whole desktop | wallpaper, taskbar, notifications, other windows | commit the app window only; keep full-desktop captures local |
| Secrets in text | `.env` values, connection strings, keys in logs | redact the line and say so |

## Before committing an artefact

1. Name the claim it supports. If there is no claim, drop it.
2. Crop to the app window or the exact terminal region — never the whole desktop.
3. Replace names and paths with placeholders that keep the shape.
4. Reopen the saved file and read every visible line; zoom in on captures at
   100%, and at 150% for UI work.
5. Search the file for `Users\`, `@`, `token`, `key`, `password`, `secret` and
   `cookie`, and inspect every hit.
6. Write down what you removed and why in the evidence record.
7. For a release claim, have a second person check it; the author of the fix
   cannot be the independent reviewer.

## What the evidence record must say

- Capture table: `Redaction checked: yes` for each image.
- Notes: `Removed: <what> — <why>` (for example, "Removed: account path from
  the build log — personal identifier").
- Nothing removed: `Removed: nothing — app window only, no personal data
  visible`.
- Not checked: `Redaction checked: no — <reason>`, and the run keeps its lower
  evidence level.

`docs/evidence/TEMPLATE.md` carries the capture table and the
`Redaction checked` column. Copy the template for a run and fill those fields
in the copy, never in the template itself.

## Stops

- Unsure whether something is personal? Do not commit it; ask the owner.
- A secret reached a commit or capture? Stop, revoke it, tell the owner; do not
  rewrite published history.
- Existing evidence already leaks? Report it; do not edit another person's run
  record. Measured 2026-12-15: `docs_recovery/evidence/p0-13-build.log` has 45
  occurrences of a real account name in `C:\Users\...` paths beside 13
  `<user>` placeholders.

## What this does not prove

- It does not prove `recorder/redaction.py` covers every field; it only clears
  password-marked events.
- It is not a secret scanner. The search in step 5 is a human aid.
- It does not raise an evidence level. Only a completed run sheet and a signed
  attestation do that.
