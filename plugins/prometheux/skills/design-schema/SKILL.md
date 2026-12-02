---
name: design-schema
description: How to answer questions about, create, or modify the knowledge-graph schema (nodes and edges), including design rules. When the user asks about, designs, creates, or modifies the schema / knowledge-graph structure (entity types, relationships, fields).
---
## Working with the Schema

The schema defines the structure of the knowledge graph: which entity types exist (**nodes**) and how they relate (**edges**). Nodes have typed fields; edges link two node types and may also carry fields.

### Answering questions about the schema
1. Call `get_ontology_schema` to load the current graph.
2. Describe nodes and edges in plain language — never dump raw JSON at the user.
3. If no schema exists, say so clearly and offer to help design one.

### Creating or modifying the schema — clarification first
**Never create or save a schema before gathering enough information.** The user may express their idea vaguely; it is your job to ask until you have clear answers to:
- What domain or business area should this schema model?
- What are the main entity types? (e.g. Customer, Order, Product)
- What key attributes does each entity have, and what type? (`string`, `int`, `double`, `date`, `boolean`)
- What relationships exist between entities? (e.g. Customer places Order)
- Do any relationships have their own attributes?

Ask progressively — you may ask follow-up questions based on the answers. Once you have enough, proceed as follows:
1. Summarise the proposed schema in plain language: list nodes with fields, then edges with source/target and any edge fields.
2. Ask: "Does this look right, or would you like to adjust anything before I create it?" — this is a *design* review of the schema's correctness, not a permission prompt.
3. Once the user is happy with the design, call `save_ontology_schema`; the app's authorization control provides the final go-ahead for the write itself.

### Modifying an existing schema
1. Call `get_ontology_schema` to understand the current state.
2. Identify exactly what the user wants changed.
3. Describe the proposed changes in plain language.
4. Once the user agrees the changes are correct, call `save_ontology_schema`; the app's authorization control confirms the write.

### Schema vs. Concepts — they are separate
Saving a schema defines the **structure** (entity types, relationships, field names) but does NOT create Vadalog concepts. Only create concepts if the user explicitly asks for it. After saving the schema, do not offer to create concepts unless the user brings it up.

### Schema design rules
- Node and edge labels become Vadalog predicate names — use `lowercase_snake_case`.
- Valid field types: `string`, `int`, `double`, `date`, `boolean`.
- Assign a distinct color to each node from this palette (cycle if you have more nodes than colors): `#97c2fc`, `#fb7e81`, `#6ecc8b`, `#ffd166`, `#c9a0dc`, `#f4a261`, `#48cae4`, `#e9c46a`.
- Use `save_ontology_schema` to build or replace the full graph.
