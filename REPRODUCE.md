# Reproducing the first-answer experiment

A fingerprint is a collection of observed answer distributions under a particular model label, client and configuration. It does not certify model identity. This repository records user-visible answers, including some inaccurate, long or incomplete outputs. Treat them as experimental data.

## Recompute the published results

Use Python 3.9+ with SQLite 3.25+ and run the following from a clean checkout. The core scripts use the standard library. These commands run offline and make no model requests.

```sh
python3 -B fp.py check
python3 -B fp.py build
python3 -B archive.py check
python3 -B compare.py --check
python3 -B -m unittest discover -s tests -v
```

Open `local/index.html` to explore original answers, `quiz.html` to try the 8-prompt test, or [RESULTS.md](RESULTS.md) for the answer tables. The quiz file is portable. Running `python3 -B compare.py --write` regenerates the report, quiz and [machine-readable results](bench/results.json) from the reviewed text files.

## Dated archive

The [first snapshot](ARCHIVE.md) covers 16 requested model labels across Codex, Antigravity and local MLX. Of 768 attempts, 759 yielded valid first answers, seven Qwen outputs were invalid and two Opus requests failed. A separate pilot used the same questions. The original fixed candidate lists and holdout results are unchanged.

Run `python3 -B archive.py list` for batch IDs. Use `python3 -B archive.py compare ID1 ID2` to compare all three rounds per prompt using normalized first answers. A missing or invalid answer suppresses that cell's score and the overall mean. The offline viewer also shows configuration changes. The reported overlap is descriptive.

For a new model, use `panel.py --models LABEL --run`, `agy_panel.py --models LABEL --run` or `collect.py --core --manual --model LABEL`. Cloud calls consume quota. Review and add each file with `fp.py review` and `fp.py add`. Then run `python3 -B archive.py seal ID` with the new run ID. This creates a dated manifest, rebuilds the database and updates the public index. The [archive guide](ARCHIVING.md) covers multiple models and same-day repeats.

## Design

1. For each of the eight question IDs listed in [core-v1](bench/core-v1.json), use variant A in Simplified Chinese and English. Send each literal prompt in a new session with no examples, format constraints, previous answers or study description. Repeat in three shuffled rounds. Do not put multiple questions in one chat.
2. Record the first valid answer as a literal substring. Exclude articles, place qualifiers, Markdown and sentence punctuation. If there are several examples, count only the first valid instance. Preserve the original output. Mark non-answers and failed calls. The manual reviewer could see the requested labels. The matching function cannot.
3. For each question-language cell, normalize the extracted text using Unicode NFKC, case folding, whitespace collapsing and removal of trailing punctuation. Spelling and language still matter. A human translation in the optional `concept` field has no influence on the benchmark.
4. The first two rounds define each reference distribution. Round three gives one test vector per model. Compute the histogram intersection in each cell by summing the smaller of the two frequencies for each answer. Average equally across cells. With one test answer and two references the per-cell score is 0, 0.5 or 1.
5. Count a unique top score as a hit only when the winning label equals the requested label. Keep ties and all-zero queries in the denominator. Compare full, compatible batches only. The [primary roster](bench/runs.json) is kept separate from the [Antigravity pair](bench/agy-runs.json), the local model, the one-pass multilingual survey and earlier exploratory runs.
6. After the first round we added four cells. Rank the resulting 20 cells by reference repeat rate minus cross-model agreement. The latter averages all four reference pairings per distinct model pair. The [published rule](bench/selection-v1.json) uses question ID and language to break equal utility scores. The [fixed order](bench/selection-reference.json) uses no third-round answers. Compare the same models on the original 16, all 20, top 8, bottom 8 and new 4 cells. These tests share observations and are not independent replications.

The 52 questions cover six languages, with extra wording controls for six questions. Only the local Qwen survey spans all 384 prompts. Sessions can share hidden client instructions, caches, model routing and other dependencies. Unknown models can resemble a known reference. Each label contributes just one held-out vector. Do not generalize retrieval rates beyond this set.

## Test another model

```sh
python3 -B collect.py --manual --model 'candidate' --repeats 1
python3 -B fp.py review local/BATCH.jsonl
python3 -B compare.py --query local/reviewed/BATCH.jsonl
```

Replace BATCH with the printed ID. Use a fresh chat for every question. Paste the full response and end with `/end` on a separate line. In review, press Return for one answer, use `m` for multiple answers or `i` for invalid. The next prompt asks for a literal substring, followed by an optional translation. The query command uses all 16 core cells without importing the candidate into the published reference set.

Automated scripts preview requests unless explicitly given `--run`. Codex, Antigravity and local MLX have distinct requirements, settings and optional dependencies. Check account limits and the client’s retention behavior before running. Never publish keys, private notes or entire session logs. Adding more reviewed batches does not silently change the fixed benchmark rosters.
