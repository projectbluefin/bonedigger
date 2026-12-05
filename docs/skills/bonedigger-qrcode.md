---
name: bonedigger-qrcode
description: Use when designing or reviewing proposed terminal QR links for the ujust report flow.
---

# bonedigger — QR links (proposal)

**Not implemented in the Report a Problem client.** This guide specifies an
optional phone handoff, not a shipped reporting feature. Bonedigger owns this
contract; implementation belongs in `projectbluefin/bluefin-report`, not the
`60-report.just` wrapper in `projectbluefin/common` that launches it.

## When to Use

- Designing terminal QR output for opening a report on another device.
- Reviewing URL payload privacy, rendering fallbacks, or scan verification.

## When NOT to Use

- Describing current QR support or adding a required upload step.
- Moving diagnostics into QR payloads or duplicating image-routing logic.

## Core Process

1. **Use the actual reporting hooks.** In `projectbluefin/bluefin-report`,
   `publish.Route(imageID)` resolves the default repository from the
   `systemd-report` snapshot's `IMAGE_ID`, and the **Compose** page lets the
   user pick another target from `publish.Repos`. Opening **Review** collects
   any opted-in diagnostics (`extras.Collect`), scrubs the snapshot and
   diagnostics locally through `privacy.Build`, and shows the editable **Issue
   Text**, **Attachment**, and **Removed** tabs before requiring explicit
   public-issue consent (and public-gist consent whenever **Attach System
   Report** is on). `publish.Submit` (and `publish.Resume` for interrupted
   drafts) uses `gh` to create the issue (or post a **Confirm Existing Issue**
   or **Update Your Issue** comment). When **Attach System Report** is on
   (`Draft.Attachment != nil`), it posts the scrubbed JSON report
   (`systemd-report.json`, or `systemd-report-<reportID>.json` for Confirm and
   Update) as a public gist and links it from an issue comment. `publish.Result`
   returns `{IssueURL, GistURL}` (`GistURL` is empty when no report is
   attached), and the **Done** page shows `IssueURL` with **Open Issue** and
   **Copy Link** actions.
2. **Proposed pre-submission handoff:** after **Review** prepares the payload
   and before publication consent, optionally show
   `https://github.com/<repo>/issues/new` using the draft's selected
   `Draft.Repo` (defaulting to `publish.Route(imageID)` or the user's choice
   from `publish.Repos`). Feature requests use `projectbluefin/common`. For
   drafts reopened or resumed from **Drafts**, use the persisted `Draft.Repo`
   in `state.json`, not a newly inferred machine route. This opens a separate
   manual form: it does not transfer or submit the local draft. Explain this to
   avoid duplicate reports. Do not seed query parameters with report bodies or
   diagnostic data. There is no existing issue-URL override knob.
3. **Proposed post-publication handoff:** after successful `publish.Submit` or
   `publish.Resume`, `Result.IssueURL` is the primary report handoff. Show a
   gist QR only when **Attach System Report** was enabled and `publish`
   returned a non-empty `Result.GistURL` (persisted as `Saved.GistURL` in
   `state.json`). When **Attach System Report** is off
   (`Draft.Attachment == nil`), no gist is created and no gist QR is shown.
4. **Encode only the intended URL**, never logs, identifiers, tokens, report
   content, or personal query parameters. A URL can still disclose its destination
   and public report identifier; URL-only is not a promise of anonymity. QR output
   must not bypass **Review**, authentication, or publication consent.
5. **Render as an optional enhancement.** For terminal output paths (such as a
   CLI flag), a proposed `print_qrcode <url>` helper can use
   `qrencode -t ANSIUTF8 -m 4 -o - "$url"`. Upstream supports `ANSIUTF8`,
   `-m` for margins, and `-o -` for stdout. `-s` specifies dots/pixels; do not
   assume it scales terminal UTF-8 output. In the GTK4/Libadwaita app UI, an
   equivalent optional QR graphic can sit alongside the plain URL without
   adding a mandatory external dependency. Verify readability and scans with
   the actual renderer. Always show a labeled plain URL for accessibility,
   unsupported terminals, and users without a camera. If `qrencode` or the QR
   renderer is absent or fails, keep the plain URL and continue reporting; no
   mandatory generator or new reporting dependency is required.
6. **Require round-trip proof before shipping.** Decode the rendered symbol and
   compare the decoded bytes with the exact input URL. Use an image representation
   of the same symbol and an optional decoder such as `zbarimg`; ANSI terminal
   escape text is not an image that can simply be piped into an image decoder.
   Also scan the actual rendered output on a phone.

### Existing versus proposed dependencies and knobs

The current client (`projectbluefin/bluefin-report`) is a GTK4/Libadwaita Go
app launched through `60-report.just` and `bluefin-report-wrapper`; it collects
a `systemd-report` snapshot, runs **Review** and consent in-app, uses `gh` for
authentication and publication, and already offers **Copy Link** on the
**Done** page. Routing comes from `publish.Route(imageID)` and the Compose
**Project** selector (`publish.Repos`), persisted as `Draft.Repo`, not a URL
override environment variable. `qrencode` (for terminal output) and a
verification decoder (`zbarimg`) are **proposed optional** tools, not verified
image-installed dependencies. This proposal requires no new environment
variable or upload mechanism.

## Common Rationalizations

- “Every report has a gist.” A public gist is created only when **Attach System
  Report** is enabled; reports submitted with it off have no gist.
- “A QR is consent to publish.” It is navigation, not consent.
- “The encoder succeeded, so the QR works.” Exact decoding and an actual scan
  are required.

## Red Flags

- QR payloads containing report text, credentials, or identifying query values.
- A pre-submission form portrayed as the directly created report.
- Missing plain URLs, mandatory QR tools, or a gist QR when no gist exists.

## Verification

For a future implementation, exercise reports with **Attach System Report**
both on and off, `NewIssue` / `Confirm` / `Update` modes, reopened unfinished
drafts and resumed reviewed drafts, declined consent, gist/issue failures,
missing QR renderer, and both GUI and non-terminal/CLI output. Confirm only
real successful URLs are offered, reporting continues without QR tools, and
both exact decoding and phone scans succeed. These are acceptance requirements,
not evidence of shipped QR support.

## Sources

- [Report a Problem client](https://github.com/projectbluefin/bluefin-report): the executable app; `internal/publish` (`publish.go`, `github.go`) handles routing, drafts, issues, and gists, `internal/privacy` scrubs the payload, and `internal/ui` drives Compose, Review, Done, and Drafts.
- [`60-report.just` wrapper](https://github.com/projectbluefin/common/blob/main/system_files/bluefin/usr/share/ublue-os/just/60-report.just).
- [Official qrencode CLI source/help](https://github.com/fukuchi/libqrencode/blob/master/qrenc.c): `ANSIUTF8`, margin, size, and stdout options. Context7 library `/websites/fukuchi_works_qrencode` had no matching CLI documentation; upstream source is the fallback authority.
