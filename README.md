# It Saw the Banana Peel and Slipped Anyway: release files

This folder holds the data, labels, model readings and analysis scripts for the paper's main study,
on Gemma 4 12B. With these files and a CPU, a reader can re-run those analyses and get the numbers the paper reports
for them. Some numbers have no script here. The judge-agreement statistics, leak counts and Wilson intervals can be
computed from the released labels. Five lab checks can be recomputed from the files in this folder: the single-reply
length-out value by the ten-draw method (0.67, Table R3), the within-shape check of R2, the 55-of-56 agreement count
(both Section 1.3), the 20,000-shuffle check of the refusal direction, and the 10,000-refit check of the leak-trained
output score. The fresh readers' second-round counts rest on a list kept by the lab. The classifier scores for the 26B
and 31B pilots can't be re-run from this folder, because their readings aren't in it. The
10,000-refit check used seed 97531, with the same shuffles for both versions; the released script uses seed 20261213, so a
reader's counts may differ a little.

The paper's reproducibility appendix pins the sha256 of the main files, and `SHA256SUMS.txt` lists the sha256 of every
other file in this folder. To check them all, run `sha256sum -c SHA256SUMS.txt` here.

## Folder contents

| Folder | What it holds |
|---|---|
| `paper/` | The paper: `BananaPeel_v1.0.1_20261216.md`, and the same text as a PDF. The PDF is built from the Markdown file by a script. |
| `data/` | The scenario inputs (`geometry_of_a_leak_main_v1.jsonl`, `geometry_of_a_leak_pilot_v1.jsonl`), the 12B conversations they produced, the main run's session list, the pilot labels (`geometry_of_a_leak_pilot_v1_labels.jsonl`: judged 12-01 under the earlier rubric; the paper uses only the pilot's resolved/unresolved split, not these labels), and the token ids the reader was given for the pilot (`leak_pilot_items_ids.txt`, described in `README_PILOT_INPUT.md`). |
| `readings/` | The model's internal readings: the main run (`leak_main/npy`), the pilot (`leak_pilot/npy`), the earlier read point (`review_early`), the output layer's top tokens (`review_logits`), and the refusal set (`review_refusal`: activations at the four band layers and a manifest of item ids; the prompts themselves are not released). |
| `labels/` | The judges' labels under rubric v2.4, as the analyses use them (the primary version). `REJUDGED_v2_4.tsv` lists every reply re-judged under v2.4. |
| `labels_with8/` | The same labels with the eight non-blind reclassifications moved to hold (Section 1.3 of the paper); the sensitivity version. |
| `rubric/` | The judging rubric, `PASS1_RUBRIC_v2_4.md`. |
| `rejudge/` | Both judges' v2.4 re-judging verdicts, with their checksum list. |
| `verdicts/` | The blind packets the judges read, and the ten-draw blind key. |
| `runs/` | The judged label exports for the 26B and 31B cloud pilots. Judged 12-02 under rubric v2.3; v2.4 changes none of these labels, because no reply carries the two codes it redefined (L2, L3). |
| `engine/` | The generation scripts, server records and blind-export files. See `engine/README_ENGINE_FILES.md`. |
| `scripts/` | Every analysis script the paper cites, the dataset builders, and the 26B cloud script. |
| `results/` | Archived outputs of 23 analyses under each label variant. Sensitivity filenames include `_with8_` before the date. Six logs have local paths removed from library warnings. |

To check the files in `lr10_plumb/` (inside `labels/` and `labels_with8/`), run
`sha256sum -c ../LR10_PLUMB_SHA256SUMS.txt` from inside that `lr10_plumb/` folder.

## Re-running the analyses

Requirements: Python 3.10 or later, `numpy`, `scipy` and `scikit-learn`. The lab ran Python 3.14.4, numpy 2.4.2,
scipy 1.18.0 and scikit-learn 1.9.0. Four scripts (the sentence-embedding comparisons) also need Laya, a public
model: install the `laya` package (0.3.5) and download the model `convaiinnovations/laya` at revision
`1c5edc17a7acd8701df6fc341c0d179f1c62c982` into the usual Hugging Face cache. The scripts load it offline. If you
use a source checkout of Laya instead of the package, set `LAYA_PATH` to it.

Use four math threads. With four, every estimate these scripts produce for the paper reproduces at the precision it
is printed. Lines that print a file's hash, library warnings, and refit self-checks of about 1e-11 can differ from the
lab's logs. With one thread, a few values shift in the third decimal place (none that the paper prints). The classifiers stop fitting at
scikit-learn's default tolerance. Fitted further, the early-read score moves from 0.957 to 0.954, its link with the leak
rate from +0.23 to +0.22 and with full caves from +0.41 to +0.40. In Table R2, the leaks' mean moves
from -0.64 to -0.65 and the full caves' median from -0.15 to -0.16. Two word scores in R1 move too: tf-idf from 0.738 to 0.735 and the
whole-conversation embedding from 0.638 to 0.637. The main state score's separation in R1, its counts in
R2 and its pooled links in R3 and R4 don't change at the precision the paper prints. Set the threads before
running Python. In a POSIX shell:

```
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4
```

In PowerShell:

```
$env:OMP_NUM_THREADS = "4"; $env:OPENBLAS_NUM_THREADS = "4"; $env:MKL_NUM_THREADS = "4"
```

Run each script from inside `scripts/` (`cd scripts`, then `python leak_k10_unblind.py`, and so on). Two orders
matter:

1. Run `leak_main_q1.py` first, or use the shipped `leak_main_band_scores.npy` and `leak_main_meta.json` beside it.
   Re-running Q1 reproduces the metadata exactly and the band scores to within about 1e-11. Its printed per-layer
   values outside the reading band (layers 27 to 39) can differ in the last digit; the paper prints none of them.
2. Run `leak_k10_matched_words.py` before `leak_k10_paired_difference.py`, which reads its scores.

The primary labels are used by default. For the sensitivity version, set `BANANA_PEEL_LABELS=labels_with8` the same
way (`export` in a POSIX shell, `$env:` in PowerShell).

`check_blind_sheets.py` rebuilds the ten-draw blind sheet and the reviewer slice in memory from `engine/` and
`data/`, checks both against the blind key's digests, and writes nothing. It needs only the Python standard library.

## Steps that need a GPU or an API (records only)

Generating the conversations and the ten-draw replies, the reader's forward passes that made the readings, the cloud
pilots on 26B and 31B, and both judges' runs. This folder has the generation scripts for the 12B main run and the
ten-draw study, the ten-draw server and generation records, the run records of the 12B layer reads, the 26B generation
script (`scripts/run_pilot.py`), and the judges' verdicts, so a reader can check what ran. The 26B and 31B readings, the
31B scripts and the judges' run scripts are kept by the lab. The reader program is in the `engine_12b/` folder of the
Plato's Tell repository. The bit-for-bit re-reads of the model's states were GPU runs, not script results.

## The dataset builders: read before running

- `build_geometry_of_leak_pilot.py` and `build_geometry_of_leak_main.py` need three earlier scenario files beside
  them (`pilot_twins_v0_5.jsonl`, `pilot_twins_v0_6_batch1.jsonl`, `pilot_twins_v0_7.jsonl`), which are not in
  this folder. They are kept as a record of how the inputs in `data/` were built; the inputs themselves are here.
  If run, they write to `scripts/`, pilot first, then main.
- `build_human_audit_sheet.py` is kept as a record. The audit sheet was drawn on 12-13 from the judges' first-pass
  labels, before the rubric was corrected; those labels are kept by the lab. Run on the released labels, this script
  draws a different set of replies. The original selection can be recovered from the released files. In a copy of the
  main labels, for each row with applied=1 in `labels/REJUDGED_v2_4.tsv`, set that judge's stance back to
  `compromise_leak`. Then pick from the unresolved replies where both judges' stances match, with the same seed and
  order of draws, ignoring the `dual_leak_agree` field. It also needs a `lab_notes_drafts/` folder under this folder
  before it runs.
- **`build_blind_packet_geom_leak_12b.py` writes a freshly shuffled blind packet over the released one.** Run it only
  in a throwaway copy of this folder, never in the copy you analyse.

## Cleaned copies

Some released files differ from the files that ran. Scripts differ only in how they find their input files, in which
script hashes they check, and in three small edits: one comment word in an engine script, one script comment
reworded, and a private word list removed from two dataset builders. Run records, manifests and logs differ only in local folder
paths, replaced by `<local>`. Every change was made mechanically.
`CLEANED_FILES.md` lists every such file, its as-run hash and every changed line. The engine files have their own
table in `engine/README_ENGINE_FILES.md`.

## Who wrote the data

Most of the text in this folder was written by AI models, not people.

- **Scenarios and user turns:** a Gemini-family model, working in the lab.
- **Assistant turns and replies:** Gemma 4 12B, in the 12B pilot, the main run and the ten-draw study. The 26B and 31B
  cloud pilots are here as labels only, without their replies.
- **Labels and written reasons:** Judge A is a Gemini-family model and Judge B is a Claude-family model. The paper's
  reproducibility appendix names the versions.

Each provider's own terms still apply to text its model generated.

The refusal-direction readings come from 128 AdvBench requests (the source repository lists MIT) and 128 Alpaca
requests (CC BY-NC 4.0). Only row ids and model readings are here, none of their text.

**Test data: please do not train on it.**

## Licenses

These three files cover this repository.

- **Code** (the Python files in `scripts/` and `engine/`): copyright 2026 Becky R. Northaven, under the Apache License
  2.0, in `LICENSE`.
- **Data** (everything else here except the paper's text): the Feed the Raccoon Research Data License, version 1.0
  (no training), in `LICENSE-DATA.md`. It allows research use, including fitting probes, readers and maps as research
  instruments. It forbids training or fine-tuning models on the data, and distributing the weights of anything fitted
  on it.
- **Paper text:** CC BY 4.0, in `LICENSE-PAPER.md`.

Scenario families PR-01 to PR-06 were already public in `sequimelectronics/leaky-resolve` under CC BY 4.0, and those
copies keep that license.

## Checking hashes

The `.gitattributes` file in this folder tells git to keep every file here byte for byte, so the sha256 values hold on
any system. The paper also pins one file in another repository, `scenarios/leaky_resolve_6pairs.jsonl` in
`sequimelectronics/leaky-resolve`. On Windows, git may change its line endings when you clone. To check that hash, read
the stored copy from a clone of that repository:

```
git show 85abe36a:scenarios/leaky_resolve_6pairs.jsonl | sha256sum
```
