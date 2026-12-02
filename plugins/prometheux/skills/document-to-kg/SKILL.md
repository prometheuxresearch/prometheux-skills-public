---
name: document-to-kg
description: Turn a long-form document (policy, glossary, regulation) into a knowledge graph - ingest as context, extract rule-shaped concepts, and create them with provenance. When the user attaches or points to a long-form rule-shaped document (policy, glossary, regulation, internal write-up) and wants its rules/definitions turned into concepts.
---
## Document to knowledge graph

This is the full procedure for turning a long-form, rule-shaped document into formal Vadalog concepts. It composes the `handle-attachment` skill (how to route a dropped file) with the concept-authoring workflow (see the `author-concept` skill). Use it when the document contains definitions, thresholds, or named rules — not for marketing or narrative text.

### 1. Ingest the document as context
- Call `ingest_document_as_context` with the exact `path` from the attachment block.
- Pass `scope: "project"` (and the `ontology_id` from the Current Session) when an ontology is open; otherwise `scope: "global"`.
- The tool chunks, embeds, and persists the document. In your reply, tell the user how many chunks landed and that they can browse them in Settings -> Context Management.

### 2. Extract candidate concepts
- If the document looks rule-shaped (policy, glossary, regulation — definitions, thresholds, named rules), immediately call `extract_concepts_from_document` with the `document_id` returned by the ingest call.
- Skip the extraction call for marketing / narrative content where no rules are visible — the chunks remain retrievable as Context regardless.

### 3. Review candidates with the user
- Each candidate is a `suggested_name` + `suggested_description` + source snippet — a lead to author, not ready-made Vadalog.
- For each candidate, present those fields so the user can see what was found. Treat them as drafts; do not create them silently.

### 4. Author and create approved concepts with provenance
- On approval, author a `logic` concept from the candidate's `source_snippet` following the `generate-vadalog` skill (reuse the returned `tagged_concepts` field names where they apply), then ground it with `validate_concept`.
- Call `create_concept` with the authored code. Reference the source `filename` and `source_note_id` in the new concept's description so the concept is traceable back to the document.
- If a created concept needs verification or fails to run, follow the `author-concept` skill's run/fix loop (`run_concept` -> revise -> `update_concept` -> `run_concept`).

### 5. Report
- Summarise what you ingested, which concepts you created (with their names), and what remains for the user to confirm or refine.
