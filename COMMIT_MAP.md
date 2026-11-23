# Commit hash mapping

The study began inside another repository and was extracted here with
`git subtree split`. The study log cites commit hashes from that parent
repository. This table maps each one to its commit here.

On 2026-11-22, before version 2 of the paper was published, this
repository's history was rewritten once (see below), so its commit hashes
changed. The last column gives each commit's hash before that date.

| Parent hash | This repository | Before 2026-11-22 | Message |
|---|---|---|---|
| `7ca986a` | `0093c7e` | `aa43a05` | Pre-register the study |
| `cdbd060` | `0eac810` | `32f3bfb` | Gate result: inversion holds |
| `c79d064` | `caff6a0` | `7a10262` | Pre-register real parameter extraction |
| `7888f1c` | `9e74474` | `238744b` | Extraction results: risk moves to the extractor |
| `e58efa1` | `81c56e7` | `bc822ee` | Relative-date arm |
| `46270aa` | `c308654` | `2103c57` | Pre-register four-domain generalisation |
| `ab5fc6b` | `59bd88f` | `6834510` | Add 11 secondary embedders |
| `13add93` | `8c151ae` | `7d83eb6` | Pre-register the guarded cache |
| `69dce45` | `c58c938` | `63e7886` | Pre-register OpenAI as second vendor |
| `0c4edcf` | `c614c35` | `ca9ed10` | Full-signature arm and human-question pipeline |
| `8057402` | `6ee3c10` | `0e7c22f` | Four-domain results, first full-signature pilot |
| `cd15afe` | `20cf4bd` | `242a532` | Tighten operation definitions |
| `ea484c7` | `fb798f9` | `7a8de08` | Four-domain verdicts and design mistakes |
| `d88cb99` | `71c54a8` | `94f7ee9` | Second signature pilot |
| `b520b83` | `ad8f72d` | `493e4ad` | Freeze human-question pre-registration |
| `e2c8763` | `22dfc6a` | `950c32a` | Ingest writers' questions |
| `b962778` | `82257c3` | `109cb87` | Human-question results |
| `15575a9` | `77194f0` | `f4b61f6` | Verifier, reproduction runbook |
| `e8aa292` | `d5916c1` | `6457368` | Prepare for public release |

## The 2026-11-22 rewrite

The rewrite removed details that should not have been public from old
versions of files and from commit metadata:

- the author's personal email address, replaced by GitHub's no-reply address;
- a cloud project identifier;
- an absolute local path, leaving the relative path the current files
  already used (study log section 22 had made the same change to the
  current reports);
- the name of another of the author's projects.

Commit dates, messages and order are unchanged, as is every
pre-registration text: the checks that each frozen section is unchanged
since its freezing commit pass on the rewritten history. At the tip, the
only file whose content changed was `STATUS.md`, which version 2 removes.
Version 1 of the history is not lost; the author keeps a complete copy.
