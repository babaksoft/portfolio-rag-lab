# Portfolio corpus and evaluation cases

## Source eligibility

Use portfolio material that is approved for publication, relevant to the
project, and reviewable at an immutable revision. Check facts against that
revision and exclude secrets, private material, and personal data unrelated to
the portfolio. The seed contains two verbatim ADRs from the MIT-licensed GenAI
Template donor. Each manifest entry links to the exact Git commit and source
path. The repository license records the shared copyright and license terms.

## Corpus format

Each corpus lives in a flat directory with `manifest.json` and one UTF-8
Markdown file per source. The manifest has `schema_version: 1` and an ordered
`sources` array. Each source records a unique `source_id`, its public HTTPS
`origin_url` at an immutable revision, and the lowercase SHA-256
`content_sha256` of the exact Markdown bytes. Use lower kebab case for IDs.
Store each source as `<source_id>.md` and preserve its ID across revisions of
the same logical source.

The corpus version is the SHA-256 of the validated manifest serialized as
UTF-8 JSON with sorted keys, compact separators, and no terminal newline.
Source order, provenance, and file hashes all contribute to the version.
Publish changed evidence as a new corpus version and review its cases again.

## Evaluation format

`evaluation.json` has `schema_version: 1`, the exact `corpus_version`, and a
`cases` array. Each case gives a unique lower-kebab-case `case_id`, a
`question`, and an `expected_outcome` of `answer` or `abstain`. Answerable
cases require `required_facts` and `expected_evidence`. Abstention cases leave
both arrays empty or omit them.

Each evidence reference contains `source_id`, `start_line`, and `end_line`.
The endpoints are inclusive and numbered from one using LF line breaks in the
artifact Markdown. Because the seed files are verbatim, those ranges also
identify lines in the linked donor files. The retention question is an
abstention case because the seed ADRs explain snapshots and corpus layout but
give no retention period.

Validate the seed locally:

```bash
uv run python scripts/validate_corpus.py data/portfolio/seed-v1/corpus data/portfolio/seed-v1/evaluation.json
```

The command checks artifact integrity and that every expected citation resolves
in the pinned corpus. Review source eligibility and factual support separately.

## Expanded showcase release

The [expanded corpus](releases/b970c4c8252e76d8df74770bac93b52c379a2f46b7a2bbf6b30673f53bb93cda/corpus/manifest.json)
covers 21 summary units across five projects. Its [evaluation dataset](releases/b970c4c8252e76d8df74770bac93b52c379a2f46b7a2bbf6b30673f53bb93cda/evaluation.json)
contains 23 answerable cases and four abstention cases.

Use the [v2 source selection](showcase-sources-v2.json) with `--selection`
when preparing a refresh. The [run record](releases/b970c4c8252e76d8df74770bac93b52c379a2f46b7a2bbf6b30673f53bb93cda/run.json)
records the inputs to the original generation run. The published Markdown
includes reviewed edits and carries forward both previously approved Chat
Buddy documents byte for byte.

## Generate and review the showcase corpus

[The initial source selection](showcase-sources.json) lists four summary units
with full commit IDs, public origins, and exact input paths. Keep the three
repositories as sibling checkouts or pass `--repositories` with their common
parent. The command reads committed files from the pinned Git trees. Review
those files for publication eligibility before sending them to OpenAI.

```bash
uv run --group corpus python scripts/generate_corpus.py inspect
```

Set `OPENAI_API_KEY` in the checkout's `.env` file using an editor. Git ignores
the file, so keep its access limited to your local account. The `generate`
command loads the key at runtime. A key already supplied by the process
environment takes precedence. Compare the two models using the same Characters
selection. Each run writes a separate candidate and reports its path and corpus
version.

```bash
uv run --group corpus python scripts/generate_corpus.py generate \
  --unit chat-buddy-characters --pilot --confirm-source-review
uv run --group corpus python scripts/generate_corpus.py generate \
  --unit chat-buddy-characters --pilot --model gpt-6.2-sol --confirm-source-review
```

Check both results against the pinned implementation. Trace the evolution
strategy proposal after a completed, selected turn, deterministic application
validation, and how accepted events support replay. Verify the cited file paths
and the distinction between implemented behavior and plans. To experiment with
a different explicit file list or focus, pass `--selection` with a copy of the
selection JSON. Keep the source selection the same for a model comparison.

After the pilot, generate all four units with the final model.

```bash
uv run --group corpus python scripts/generate_corpus.py generate \
  --model gpt-6.2-sol --confirm-source-review
```

`inspect` reports bytes locally. Generation uses the Responses API to count
every selected prompt before sending any inference request. Count failures
identify the affected unit and include the available provider diagnostics.
Each request is capped at 272,000 input and 8,000 billed output tokens.
Narrow overly large selections around the relevant subsystems.
The local `.corpus-work/budget.sqlite` ledger shares a USD 10 limit across runs
from this checkout, with USD 2 available to the pilot within that limit. Keep
the ledger throughout Slice 2. The command reserves the estimated maximum at
Standard uncached rates before sending inference and reconciles reported usage
afterward. An attempt without reported usage keeps its reservation.

Review every generated unit against its pinned inputs. Then author
`evaluation.json` for the exact candidate and verify answerable cases for the
Lab, Support Desk, and both Chat Buddy areas, plus an abstention case. For
example, verify that the case about rolling summaries and user-managed memory
in Chat cites the Chat unit, and that a case about replayable persona evolution
cites Characters. Citation ranges belong to the candidate Markdown. The pinned
Git URL identifies the upstream source tree for review.

```bash
uv run python scripts/validate_corpus.py "$candidate/corpus" "$evaluation"
uv run --group corpus python scripts/generate_corpus.py promote \
  "$candidate" "$evaluation" --version "$approved_version"
```

Use the command's reported candidate directory and the reviewed version and
evaluation path for these values. Promotion validates the corpus, run record,
and evaluation again, then publishes `data/portfolio/releases/<version>/`.
The `corpus/` subdirectory is the input to ingestion. `run.json` beside it
records the source selections, prompt revision, requested and returned model
IDs, reasoning settings, token usage, and corpus version. Keep the approved
bytes for reproduction because `gpt-6.2-sol` is an alias.

## Build, verify, and activate a retrieval index

Start local PostgreSQL with `docker compose up -d --wait db` and apply the Alembic
migrations with `uv run alembic upgrade head`. The index command uses the same
database settings as Alembic. Build and query use `OPENAI_API_KEY` from the
process environment or the checkout's ignored `.env`. Use an approved corpus
because the command sends the prepared Markdown and query to OpenAI.

```bash
uv run --group retrieval python scripts/retrieval_index.py build \
  data/portfolio/releases/ec7474a512014c17d3e5a56b67573e64ba048e1788d2720169f0383313c0db8d/corpus
```

Copy the returned index ID and verify a candidate against the reviewed
`evaluation.json` beside its corpus directory.

```bash
candidate_index_id=PASTE_INDEX_ID_HERE
uv run --group retrieval python scripts/retrieval_index.py query \
  "How does an accepted relationship change in Characters become durable?" \
  --index-id "$candidate_index_id"
uv run --group retrieval python scripts/retrieval_index.py activate "$candidate_index_id"
```

Omit `--index-id` to query the active index. The query returns its index ID,
corpus version, and ranked evidence with cosine distances. It also logs
retrieval duration and outcome. To roll back, activate the previous index ID.
Activation requires database access only and prints its timestamp.

The build ID hashes the corpus version, chunking revision, embedding model,
and dimensions. The build skips embedding when that ID already exists. A new
build publishes its metadata and chunks in one PostgreSQL transaction.
The active pointer switches only when an operator runs `activate`, so a failed
build leaves the active index available. Completed builds remain available by ID.

The baseline uses LlamaIndex Markdown heading sections with parent heading
context for embedding. Standalone headings without body text are skipped.
Evidence retains the exact Markdown excerpt and its one-based inclusive line
range, together with the manifest's public origin URL. Resolve the range in
`<source_id>.md` in the returned corpus version. The origin URL identifies
the underlying source revision. It can point to a different file or tree.

PostgreSQL stores one row per complete build in `retrieval_indexes` and one
row per embedded excerpt in `evidence_chunks`, keyed by build, source ID,
and starting line. `active_retrieval_index` holds the selected build and
activation time. The baseline uses `text-embedding-3-small` with 1,536
dimensions for both documents and queries. Exact pgvector cosine ranking
returns five results by default, breaking equal distances by source ID and
starting line.

## Run the evaluation benchmark

Use a migrated local database, an OpenAI key configured as for the index
command, and the complete index ID returned by `retrieval_index.py build`.
The index can be a candidate. Each case queries the supplied build ID.

The API, benchmark, and `retrieval_index.py query` read
`PORTFOLIO_RAG_API_RETRIEVAL_STRATEGY` from the process environment or local
`.env` at startup. Set it to `vector` to select
the default exact cosine ranking with five results and ties by source ID and
starting line. Set it to `hybrid` to combine vector and PostgreSQL lexical
rankings on the selected build. Both modes use the existing LlamaIndex
Markdown chunks and OpenAI embedding model. Hybrid works with existing
builds and produces the same kind of citable excerpts.

| Hybrid setting | Default | Effect |
| --- | ---: | --- |
| `PORTFOLIO_RAG_API_RETRIEVAL_LEXICAL_WEIGHT` | `0.5` | Share of weighted reciprocal rank fusion assigned to the lexical branch, strictly between 0 and 1. |
| `PORTFOLIO_RAG_API_RETRIEVAL_CANDIDATE_DEPTH` | `10` | Maximum candidates from each branch before fusion, from 5 to 100. The fused list still has at most five excerpts. |

If a question depends on a name or identifier, compare the ranked and sent
excerpts across `vector` and `hybrid` on the same build. Increasing the lexical
weight gives lexical ranks more influence. Increasing candidate depth lets
each branch contribute chunks from further down its list. Change one setting
at a time on development cases. To reproduce a run, use its revision,
retrieval settings, index ID, dataset, and pricing. To exercise it in the API,
activate the recorded build and restart the API with the same settings.

```bash
PORTFOLIO_RAG_API_RETRIEVAL_STRATEGY=hybrid \
PORTFOLIO_RAG_API_RETRIEVAL_LEXICAL_WEIGHT=0.65 \
uv run --locked --group retrieval python scripts/retrieval_index.py query \
  "Which data do Diabetes Prediction and Celebrity Faces version with DVC?" \
  --index-id "$candidate_index_id"
```

```bash
release=data/portfolio/releases/ec7474a512014c17d3e5a56b67573e64ba048e1788d2720169f0383313c0db8d
uv run --group serving python scripts/run_evaluation.py \
  --corpus "$release/corpus" --dataset "$release/evaluation.json" \
  --index-id "$candidate_index_id" --pricing /tmp/benchmark-pricing.json \
  --output /tmp/portfolio-baseline-01
```

Supply the applicable dated rates in USD per million tokens. Replace the
synthetic rates and source below with the rates and source for your run.

```json
{
  "as_of": "2026-12-09",
  "source": "Synthetic example. Replace with the applicable rate source.",
  "embedding_model": "openai/text-embedding-3-small",
  "generation_model": "gpt-5.4-mini-2026-03-17",
  "embedding_input": "1.00",
  "generation_input": "2.00",
  "generation_output": "3.00"
}
```

The runner creates a new output directory after verifying the index matches
the corpus and the pricing matches the configured models. It writes three files.

| File | Contents |
| --- | --- |
| `manifest.json` | Schema version, run timestamps and status, Git revision and dirty flag, dataset digest, index and retrieval settings, model IDs, pricing, and case counts. |
| `evaluation.json` | Exact validated dataset bytes, including expected outcomes, evidence ranges, and required facts. |
| `cases.jsonl` | One JSON record per case in dataset order. Includes ranked hits, the excerpts sent to generation, the returned answer and citations or a safe error code, timings in milliseconds, provider-reported usage, and estimated costs. |

Version 2 manifests record the strategy and effective cutoff in `retrieval`.
Hybrid runs also record the lexical ranker version, candidate depth, weight,
and fusion constant. Hybrid case records include the fusion score. Cosine
distance is null for chunks that only appeared in the lexical branch.
The saved-run tools also read version 1 manifests, which used vector search
with the cutoff recorded in `top_k`.

Costs are serialized as decimal strings in USD. Skipped calls cost zero.
An attempted call whose usage or rate is unavailable has a null cost.
The case total is null if either component is unknown. Estimates use the
supplied input and output rates and cover query embeddings and answer
generation. They exclude indexing, and the calculation applies the supplied
generation input rate to all input tokens.

A classified provider failure is saved and subsequent cases still run. The
command exits with status 1 if any case had an execution error. An interrupted
run keeps the records already written and its manifest remains `running`.
Use a fresh output directory for another run.

## Score a saved benchmark run

```bash
uv run python scripts/score_evaluation.py --run /tmp/portfolio-baseline-01
```

The scorer runs offline using the three saved run files. It checks the
dataset digest and verifies that the saved case IDs and order agree with the
dataset. It writes `scores.json` with the score schema version, SHA-256 digests
of all three inputs, per-case scores in dataset order, and aggregate
numerators, denominators, and means. Rescoring replaces the score file.
Complete runs with classified execution errors can be scored.

| Metric | Case rule and aggregate denominator |
| --- | --- |
| Recall@k | Count each distinct expected source range once when the union of same-source chunks among the top `k` ranked hits covers every line in that range. Average per-case fractions over cases with expected ranges and completed retrieval. An empty hit list earns zero for an evidence-bearing case. A later generation failure still contributes if retrieval completed. |
| Citation validity | A returned answer passes when it has citations, its inline IDs agree with its resolved citations, and each resolved citation matches the exact sent excerpt at that one-based ID and the pinned corpus version. The denominator is all returned answers. |
| Outcome accuracy | Compare the returned answer or abstention status with the expected status. The denominator is all returned results. |

Unscored case metrics and means with a zero denominator are stored as JSON
`null`. The artifact records execution errors and total case count alongside
the metrics. Faithfulness and required-fact coverage have their own scoring
steps.

## Judge Faithfulness on a saved run

```bash
uv run --group evaluation python scripts/score_faithfulness.py \
  --run /tmp/portfolio-baseline-01 \
  --output /tmp/portfolio-baseline-01/faithfulness-mini.json \
  --model gpt-5.4-mini-2026-03-17
```

The command reads completed run artifacts and uses `OPENAI_API_KEY` from the
environment or the checkout's `.env` file. The OpenAI judge extracts claims
and checks them against the exact generation excerpts through the Responses
API. It can run without a database, index, or running application.

The versioned JSON artifact records input digests, the judge model and Ragas
version, scores in dataset order, and the mean and count of finite scores.
Returned answers with saved context are eligible, including answers to cases
that expected an abstention. Abstentions, execution errors, missing context,
judge failures, and undefined scores have a null score and a case status.
The command saves the artifact and exits with status 1 if any judge call fails.
Use a new output path for each pass to retain prior scores.

Check low scores on answers with no factual claims when comparing averages.
During [judge calibration](../../docs/stages/03-phase-2-evaluation-foundation/IMPLEMENTATION.md#live-judge-calibration),
the judge gave “Thank you.” a zero, which counted toward the mean.

## Review required facts and generate a report

After creating `scores.json`, generate a draft report. Add `--faithfulness` if
you have a saved judge pass to include.

```bash
run=/tmp/portfolio-baseline-01
uv run python scripts/report_evaluation.py --run "$run"
```

Open `report.md` in the run directory. To contribute a human review:

1. Copy the JSON under **Required-fact review input** into `review.json`
   in the run directory. Keep the three digests from the template.
2. Pick an answered case and read its saved answer and numbered required
   facts. Mark a fact `covered` if the answer conveys it fully and correctly.
   Mark it `not_covered` if the answer omits, contradicts, or only partially
   conveys it. Paraphrases count. Leave uncertain or pending facts out to
   keep them unreviewed. Cases with no required facts or no returned answer
   have no judgments to enter.
3. Put your judgments in the `cases` object using the case ID and fact
   numbers shown in the report. For example, the `cases` value might be:

   ```json
   {
     "flat-corpus-provenance": {
       "1": "covered",
       "2": "not_covered"
     }
   }
   ```

Regenerate the report with your saved judgments. Omit the `--faithfulness`
line if a judge pass is still pending.

```bash
uv run python scripts/report_evaluation.py --run "$run" \
  --review "$run/review.json" \
  --faithfulness "$run/faithfulness-mini.json"
```

The command replaces `report.md` and runs entirely on saved artifacts.
It checks the input digests before combining artifacts and leaves score and
review files intact. The report shows evaluated fact coverage and review
progress for each answer, automated scores and failures, latency in
milliseconds, recorded token counts, and estimated answer-path cost in USD.
A dash indicates an unavailable or inapplicable value. The cost subtotal
includes only cases with known query and generation costs.
