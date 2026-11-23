# Dataset card: human-written analytics questions

480 analytics questions written by three people, with the specification each
was written from, a meaning check, and the cached questions they are tested
against. Used for every human-question result in the paper and in study log
sections 18–21.

## Contents

| File | What it holds |
|---|---|
| `<domain>/questions.jsonl` | Per domain (finance, retail, healthcare, IT support): the cached synthetic questions from `data_md`, followed by the 120 human-written questions, each with its writer (A, B or C), intent, values, normalised parameters and the cached question it should match. |
| `<domain>/manifest.json` | Reference date, counts and the SHA-256 of `questions.jsonl`. |
| `meaning_check.csv` | Each question beside its goal, details and period, with the meaning-check label (Y/N) and a note on borderline rows. |
| `MEANING_CHECK.md` | The rules used for the meaning check, and its result. |
| `screen.json` | SHA-256 and size of each writer's returned sheet, and the ingestion screen. |

The specification sheet the writers answered is `data_md/human_spec_sheet.csv`
(160 rows); its answer key is `data_md/human_spec_key.jsonl`, and the
instructions they received are `data_md/human_writer_instructions.md`.

## How it was collected

- **Writers.** Three volunteers who are not the author: an analytics
  director, a software engineer and an architect. They are identified only as
  A, B and C.
- **Task.** Each writer answered the same 160-row sheet, 40 rows per domain.
  Each row gave a goal, its values and a period with its exact dates, against
  a stated date of Tuesday, October 27, 2026. Writers were asked to use their
  own words, to keep the meaning exact, to work alone and not to use an AI
  assistant to write or reword the questions.
- **Design.** Half of each domain's rows ask the same thing as a cached
  question; half ask it over a neighbouring period.
- **Timing.** The sheets came back on 2026-10-29 and were hashed before they
  were opened (below). The analysis was pre-registered in study log section
  18 before the questions were read.

### Hashes of the returned sheets

The original sheets are kept outside the repository. Their hashes were
recorded before the analysis pre-registration (study log section 18 refers to
this record):

| Writer | Saved (2026-10-29) | Bytes | SHA-256 |
|---|---|---:|---|
| A | 14:56 | 38,204 | `2a6af411070beb86e358ad710de24401f1daaa1219ac5a9153338fbeb1b531ba` |
| B | 19:40 | 37,646 | `b4b93b68637c5cbce57854afd662b9cbcb94d54b1ea608be90396da54f3b80ac` |
| C | 19:59 | 36,192 | `2c7dbdfc2e1bfc5d6f7917488f062940a66cb0184cdf9f0e3183ce9aa0846087` |

## Meaning check

Before any extraction was run, each question was checked against its
specification: 468 keep its meaning and 12 do not (writer A 9, writer B 0,
writer C 3). The labels were produced with an AI assistant and reviewed by
the author (study log section 23 corrects section 21, which said the author
labelled them alone). The check was not blind and was lenient on "the past
year" (see the paper's limitations). Hypotheses are decided on all 480
questions; the registered sensitivity analysis drops the 12.

## Consent

The writers' instructions said: "Your questions may be published, without
your name, in an open research dataset; please tell the person who sent you
this sheet if you do not agree." Questions are published as written,
including spelling mistakes.

## Limitations

- Three writers, all working professionals, answering a sheet that showed
  exact dates: some copied the dates into their questions. People asking
  freely would phrase periods differently.
- Every question has a correct cached match by design; real traffic also
  has questions with none.
- English only; one reference date; single-intent analytical questions.

## Licence

[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Please cite the
study ([CITATION.cff](../CITATION.cff)).
