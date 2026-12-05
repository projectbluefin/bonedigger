---
name: bonedigger-screenshots
description: Use when designing or reviewing proposed screenshot capture, local OCR, or screenshot privacy rules for ujust report.
---

# bonedigger — screenshot analysis (proposal)

**Not implemented in the Report a Problem client.** This optional enhancement
would extract useful text from screenshots or phone photos of a display. Bonedigger
owns the privacy contract; executable capture/OCR belongs in
`projectbluefin/bluefin-report`. The `60-report.just` wrapper in
`projectbluefin/common` only launches that app; do not put analysis there or edit
downstream template copies.

## When to Use

- Designing local screenshot/OCR input for a bug report.
- Reviewing consent, asynchronous portal capture, cleanup, and draft ordering.
- Handling phone photos when login screens, TTYs, crashes, or display faults
  prevent normal capture.

## When NOT to Use

- Claiming screenshot capture is currently available.
- Building a remote image-analysis service or uploading raw images.
- Requiring screenshots or a gist to submit an otherwise valid report.

## Core Process

1. **Obtain explicit, reversible consent first.** Disclose local analysis, the
   extracted text to be included, and that no image will be uploaded. Require an
   explicit in-app confirmation action (not a pre-checked toggle or implicit
   portal trigger) before capture, reading a supplied image, or analysis.
   Decline or withdrawal skips only this enhancement. Portal permission is not a
   substitute for report consent. There is no current remembered-consent system.
2. **Acquire an image locally.** Prefer the desktop Screenshot portal; optionally
   offer a native file chooser (such as `GtkFileDialog`) for a user-supplied
   image. Missing portal/backend, dismissed dialogs, or capture errors skip
   capture silently and leave normal reporting available. Never mutate or delete
   the user's original input file.
3. **Classify conservatively, if optional local tools exist.** Candidate labels
   are `clean-screenshot`, `photo-of-screen`, `unusable`, and `unknown`.
   Pillow/numpy sharpness, aspect/edge-angle, and phone-overlay heuristics are
   best-effort only: calibrate thresholds against real images before trusting
   them; full perspective estimation is outside this proposal. Missing tools
   mean `unknown`, with disclosure. Warn on phone photos and offer re-capture.
   For `unusable`, offer re-capture; if declined or still unusable, discard this
   step's intermediates and text and continue the report, never abort it.
4. **Extract text locally with optional `tesseract`.** If unavailable or failing,
   explain that OCR was skipped and continue without screenshot context. Do not
   substitute a Flatpak app, generic app finder, or network OCR service. Pass OCR
   text through `internal/privacy` redaction (`privacy.Build`, for example as an
   opt-in extra scrubbed with the same redactor) before adding a "Screenshot
   context" section to the Review issue text (`issueMarkdown`). Current
   redaction strips known local identities (hostname, machine ID, boot ID,
   username) and patterns for MAC/IPv4/IPv6 addresses, email addresses, and home
   paths (`/home/<user>` → `~`), listing counts on the **Removed** tab; it does
   not reliably remove secrets, personal names, window titles, filenames, or
   arbitrary chat/terminal contents. Scrubbing is not a completeness guarantee.
5. **Keep classification advisory.** Optional `error-dialog`, `blank-screen`,
   `visual-glitch`, `color-issue`, or `unknown` labels must be marked heuristic,
   low-confidence where appropriate, and never diagnostic or a replacement for
   the user's description. Do not infer blank screens or tearing conclusively
   from poor photos or absent OCR text.
6. **Finish before Review and publication.** In `bluefin-report`, opening
   **Review** runs `privacy.Build` and displays the editable **Issue Text**,
   **Attachment**, and **Removed** tabs, then requires explicit public-issue
   consent (and public-gist consent whenever **Attach System Report** is on)
   before enabling **Publish**; editing the issue text clears consent
   automatically. Put capture, classification, OCR, scrubbing, and image cleanup
   before **Review**. If OCR text is added or changed after entering **Review**,
   rebuild **Review** and reset consent before submission. Keep extracted OCR
   text editable in **Issue Text** so the user can correct or remove sensitive
   lines before submission. Only scrubbed, reviewed text may persist, never
   pixels.
7. **Use the actual submission path.** `publish.Route(imageID)` resolves the
   default repository (overrideable from `publish.Repos` in **Compose**) and
   stores it as `Draft.Repo` in `state.json`. `publish.Submit` creates the
   public issue directly through `gh` (or posts a **Confirm Existing Issue** or
   **Update Your Issue** comment). When **Attach System Report** is on, it
   uploads the scrubbed JSON report (`systemd-report.json`, or
   `systemd-report-<reportID>.json` for Confirm and Update) as a public gist
   linked from an issue comment; it never uploads images. With **Attach System
   Report** off, no gist is created—a gist is optional, not required to submit a
   report. Reopening an `Unfinished` draft restores **Compose** and still
   requires **Review** and consent; `publish.Resume` retries a reviewed draft
   byte-for-byte against its SHA-256 `Digest` (refusing drafts altered on disk).
   Neither path may reacquire an image or presume fresh consent; any new
   acquisition needs a new explicit consent prompt and a fresh **Review**.

### Asynchronous portal requirements

`org.freedesktop.portal.Screenshot.Screenshot(parent_window, options)` returns a
Request object path, **not an image**. The URI arrives in
`org.freedesktop.portal.Request::Response` on that request.

- Prefer a single D-Bus connection (in `bluefin-report`, GLib/Gio `GDBus` or a
  Go D-Bus client; or an optional single-connection helper). Subscribe before
  calling; use a unique, unguessable `handle_token` and `interactive=true` (a
  customization hint, not a consent guarantee). The predictable request path
  uses that connection's unique bus name. Verify the returned handle and adjust
  the subscription if it differs.
- A separate `gdbus monitor` / `gdbus call` pair cannot predict the caller's bus
  name from the monitor connection. If using that approach, listen before the
  call, buffer Response signals, then match the returned request path exactly;
  never accept an unrelated request or busy-poll a guessed image pathname.
- Use a bounded wait (60 seconds is a proposed default) and explicit cancel/abort
  handling. Response `0` means success; `1` is cancellation; `2` is another
  termination/error. Non-success skips the screenshot step silently. On timeout
  or abort, call `Request.Close` where possible, stop listeners, and clean up;
  `Close` emits no Response, so do not wait for one afterwards.
- Validate success results and resolve the returned URI as a local file using
  proper URI decoding, not simple `file://` string stripping. Copy portal output
  into private scratch, then delete the portal-produced image immediately.
  A backend that cannot satisfy image cleanup must not enable this enhancement.

### Privacy and cleanup requirements

**No raw image upload anywhere:** no gist, issue attachment, external analysis,
telemetry, or retained draft pixels. OCR, geometry checks, and classification
remain local. Optional dependencies must never make reporting fail.

The current client preserves drafts under
`${XDG_STATE_HOME:-$HOME/.local/state}/bluefin-report/drafts/<reportID>/state.json`
(mode `0700`/`0600`) for reopening unfinished reports or resuming interrupted
submissions (stripped to ID and URLs once `Published`; unfinished drafts are
never saved under `--dry-run`), and keeps raw snapshots in memory only. It has
no existing image-handling or image-cleanup mechanism and does not upload
screenshots. Never store images in the drafts state directory, `state.json`, or
exported JSON reports.

Create a private (`0700`) scratch directory under `$XDG_RUNTIME_DIR` for copied
inputs and every crop/downscale/OCR image intermediate. If safe runtime scratch
is unavailable, skip the enhancement, not the report. Delete all owned image
intermediates **before the step returns on every path**: success, declined or
withdrawn consent, unusable-skip, acquisition/OCR failure, timeout, and abort.
Use scoped cleanup plus cancel/interrupt handling; do not defer cleanup until
process exit. Delete portal-produced output immediately after copying. Cleanup
must stop/cancel asynchronous work so a late result cannot recreate an orphan
image. Do not promise synchronous cleanup after an uncatchable kill or power
loss; runtime scratch limits persistence but does not replace return-path cleanup.
Withdrawal must remove this step's OCR additions as well as owned images; only
scrubbed text the user still consents to include may remain in a resumable draft.

### Existing versus proposed knobs and dependencies

Current client flags and environment settings are `--dry-run`,
`--print-summary`, `--version`, `XDG_STATE_HOME` (drafts and `window.json`),
`LANGUAGE` (locale), and `BLUEFIN_REPORT_FIXTURE_ROOT` (deterministic fixture
probing under `--dry-run` only). `Draft.Repo` is routing state, not a consent
setting. There is no existing screenshot knob or screenshot upload support.

The proposed **new** `BONEDIGGER_SCREENSHOT` accepts `ask` (default) or `never`;
unrecognized values mean `ask`. There is deliberately no automatic "yes" or
remembered consent: environment settings can be applied without user awareness.

`bluefin-report` already links GTK4/GLib/Gio, so portal capture can run in-app
over D-Bus without Python; optional local quality heuristics (such as
`python3-pillow`/`python3-numpy` or equivalent local image analysis) and
`tesseract` for OCR would be new optional tools. The current Report a Problem
client uses none of these and does not capture, analyze, or upload screenshots.
Missing capture support permits a consented file-chooser path; missing
heuristics yields `unknown`; missing OCR omits extracted context. No new
template field is required by this proposal; any future canonical field must be
optional and text-only, with no raw-image invitation or required gist.

## Common Rationalizations

- “The portal dialog or environment variable already gave consent.” Neither
  replaces explicit disclosure and consent for this analysis/submission.
- “The scrubber catches everything.” Arbitrary OCR text needs human review.
- “The draft is temporary.” Unfinished and interrupted drafts intentionally
  survive in `$XDG_STATE_HOME/bluefin-report/drafts/` for reopening or resume.
- “Cleanup at process exit is enough.” Images must be gone before each return.

## Red Flags

- Pixels in a saved draft, exported JSON report, gist, issue attachment, or
  network request.
- OCR appended after **Review** without rebuilding **Review** and resetting
  publication consent.
- Raw URI stripping, accepting unrelated Response signals, unbounded waits,
  guessed output polling, or missing abort/late-result cleanup.
- Auto-consent, deleting the user's source image, or treating missing tools as a
  fatal report error.

## Verification

For a future implementation, exercise successful portal capture and supplied
photos; cancellation, timeout, abort and late Response; missing dependencies;
unusable images with declined/failed re-capture; OCR errors; consent withdrawal;
and both reopened `Unfinished` drafts and resumed reviewed drafts. Inspect
runtime scratch, portal output, saved drafts under
`$XDG_STATE_HOME/bluefin-report/drafts/`, exported JSON files, and public
submission payloads (issue/comment text and public gist when **Attach System
Report** is on). Prove no owned images survive any return, no raw image leaves
the machine, and only scrubbed text reviewed before consent reaches the
published issue or comment. Exercise **Review** (including editing text to
confirm consent resets), `publish.Resume` digest verification, and normal
reporting with no screenshot and **Attach System Report** both on and off
(including `--dry-run`). These are acceptance requirements, not evidence of
shipped screenshot support.

## Sources

- [Report a Problem client](https://github.com/projectbluefin/bluefin-report): the executable app; `internal/snapshot` runs `systemd-report`, `internal/privacy` scrubs the payload, `internal/publish` creates issues and gists, and `internal/ui` drives Compose, Review, Done, and Drafts.
- [`60-report.just` wrapper](https://github.com/projectbluefin/common/blob/main/system_files/bluefin/usr/share/ublue-os/just/60-report.just).
- [Official Screenshot API](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.Screenshot.html): handle, options, URI result.
- [Official Request API](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.Request.html): path convention, Response codes, Close semantics. Context7 `/flatpak/xdg-desktop-portal` confirmed the subscribe-before-call pattern via [requests.rst](https://github.com/flatpak/xdg-desktop-portal/blob/main/doc/requests.rst); official API pages supplied the Screenshot-specific details.
