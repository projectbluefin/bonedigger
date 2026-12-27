# bonedigger 🦴

> Shared bug-reporting specifications and privacy contracts for Project Bluefin.

## Current scope

| Responsibility | Owner |
|----------------|-------|
| Reporting specifications, privacy requirements, and proposed extensions | bonedigger — `docs/skills/` |
| Per-repository issue forms | each consuming repository — `.github/ISSUE_TEMPLATE/` |
| Executable reporting client: the Report a Problem app | [projectbluefin/bluefin-report](https://github.com/projectbluefin/bluefin-report) |
| `ujust report` recipe and image packaging | [projectbluefin/common](https://github.com/projectbluefin/common) |
| Issue triage, labels, assignments, and queue lifecycle | Hive |

Bonedigger does not ship a lifecycle workflow or composite action. QR output and
screenshot analysis are proposals, not features of the shipped reporting client.

## How it works

```text
User's machine: ujust report (recipe shipped by common)
  → open the Report a Problem app (projectbluefin/bluefin-report)
  → collect a systemd-report snapshot and any diagnostics the user switches on
  → scrub it locally and show the result for review
  → obtain submission consent
  → create the issue, or add the report to an existing one, through GitHub CLI
GitHub Issues: Hive manages triage and lifecycle
```

When **Attach System Report** is on, the full scrubbed report is posted as a
public gist linked from an issue comment; turning it off submits only the issue
text with no gist. The app does not open or prefill a GitHub issue form. GitHub
Issues is the only state backend; there is no central diagnostic server.

## Usage

### As a user

Run on an image that ships the reporting client:

```bash
ujust report             # open the Report a Problem app
ujust report --dry-run   # the full flow, but GitHub calls are only logged
```

To add your report to an issue someone else opened, use **Confirm Existing
Issue** in the app. To add a new report to an issue you opened, use **Update
Your Issue**. Unfinished reports are saved as drafts; reopen them from the
app's **Drafts** page.

## Repository structure

- `docs/skills/` — architecture, reporting specifications, and proposed extensions
- [AGENTS.md](AGENTS.md) — ownership boundaries and contribution verification

## Privacy

- System-log redaction happens locally before submission; users review the result.
- Regex scrubbing is not a guarantee that all identifying information is removed.
- Issues, and any full-report public gists linked from them, are public and created under the user's account.
- The current client, Report a Problem, removes the machine ID before review and
  does not upload screenshots. Its
  [privacy section](https://github.com/projectbluefin/bluefin-report#privacy)
  lists everything it removes and sends.

Start with the [overview](docs/skills/bonedigger-overview.md). The current client
is documented in [projectbluefin/bluefin-report](https://github.com/projectbluefin/bluefin-report).

## Part of Project Bluefin

- [projectbluefin/common](https://github.com/projectbluefin/common) — ships `ujust report` and common system files
- [projectbluefin/bluefin-report](https://github.com/projectbluefin/bluefin-report) — the Report a Problem app that `ujust report` opens
