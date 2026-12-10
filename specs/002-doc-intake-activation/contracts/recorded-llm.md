# Contract: recorded agent outputs

The `LLM` port has two adapters, `RecordedLLM` (default; demo and every test) and `GeminiLLM`
(`ARIAL_LLM_MODE=live`). Both return the same validated objects.

## Calls

| Agent | Prompt version | Input | Output |
|---|---|---|---|
| AG-01 Classifier | `ag01-classify-v1` | One PDF (bytes) | `Classification {doc_type, confidence, rationale}` |
| AG-02 Extractor | `ag02-extract-v1` | One PDF and its type's field list (02 section 10.2) | `Extraction {fields: [{key, label, type, value, confidence, page, source_text}]}` |

## Lookup in recorded mode

1. At start-up, for every recording `seed/llm-recordings/<key>/<DOC_TYPE>.json`, hash the committed
   file `seed/pdf/<key>/<file.filename>` with SHA-256 and index (`prompt_version`, sha256) →
   recording section (`ag01_classification` or `ag02_extraction`).
2. A call hashes the input PDF and looks up (prompt version, hash).
3. Found: return the recorded section, validated against the output schema. The audit event records
   `model_id = "recorded"`, `model_version = "recorded"` (the recordings carry no model metadata),
   the prompt version, and the recording path.
4. Not found: raise `NoRecording`; the document is marked `FAILED` with "No recorded output for this
   file in recorded mode".
5. A prompt version bump makes every lookup miss until new recordings are added, by design.

The recorded `file.sha256` and `file.bytes` values describe the files the recordings were first
made from and are not used for lookup (F0 regenerated the PDFs; text is identical).

## Live mode

`GeminiLLM` sends the PDF inline with the versioned prompt and the output schema, temperature 0.
Schema-invalid output is retried once; a second failure marks the document `FAILED` with the
validation error. The audit event records the model ID from `ARIAL_MODEL` and the model version
the API reports in its response (Constitution IV).
