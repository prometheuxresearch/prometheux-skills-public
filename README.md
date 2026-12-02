# Prometheux skills for AI agents

[Prometheux](https://www.prometheux.ai) is a knowledge graph and reasoning
platform: connect your data, model it as an ontology, and derive new facts with
explainable rules written in Vadalog, SQL, Python or Cypher.

This repository gives AI agents what they need to work in Prometheux for you:

- **Skills**: step-by-step playbooks in the open
  [Agent Skills](https://agentskills.io) format, the same ones Prometheux's own
  assistant follows.
- **The Prometheux MCP server**: a remote
  [Model Context Protocol](https://modelcontextprotocol.io) server that gives the
  agent the tools to act in your workspace.

The skills teach the agent *how* to do the work; the MCP server lets it *do* it.
Use them together.

## Requirements

- A Prometheux account. Sign up at [prometheux.ai](https://www.prometheux.ai).
- A Prometheux API key, from **Settings → API keys** in the Prometheux app. You
  enter it once, on the Prometheux sign-in page that opens when your agent first
  connects.

## Install

### Claude Code

```
/plugin marketplace add prometheuxresearch/prometheux-skills-public
/plugin install prometheux@prometheux-skills
```

This installs the skills and connects the MCP server. The first time Claude uses
a Prometheux tool, a browser window opens the Prometheux sign-in page.

### Claude (web and desktop)

Add Prometheux as a connector with the server URL
`https://api.prometheux.ai/px-remote-mcp-server`. Step-by-step guide:
[docs.prometheux.ai/integrations/mcp/claude](https://docs.prometheux.ai/integrations/mcp/claude).

### Other agents

Any agent that supports Agent Skills and remote MCP servers can use these:

1. Copy the folders in [`plugins/prometheux/skills/`](plugins/prometheux/skills)
   into your agent's skills directory (see your agent's documentation for where
   that is).
2. Add the MCP server as a remote (streamable HTTP) server with OAuth:
   `https://api.prometheux.ai/px-remote-mcp-server/mcp`

## Try it

Once connected, ask your agent things like:

- "List my Prometheux ontologies."
- "Connect my Postgres database and show me what tables it has."
- "Create a concept that flags customers with more than three late payments, then run it."
- "Which suppliers are indirectly controlled by the same parent company?"
- "Build an app that shows the top suppliers by risk score."

## Skills

| Area | Skills |
|---|---|
| Plan and model | `build-solution`, `design-schema`, `document-to-kg` |
| Write concepts | `author-concept`, `generate-vadalog`, `author-sql-concept`, `author-python-concept`, `author-cypher-concept`, `author-llm-concept`, `author-context-concept` |
| Vadalog reference | `vadalog-syntax`, `graph-analytics`, `vadalog-performance` |
| Data | `manage-data-sources`, `bind-data-sources`, `csv-mock-data`, `answer-data-questions` |
| Present results | `build-app` |
| Operate | `manage-compute`, `manage-databricks-compute`, `manage-schedules`, `manage-ontology-versions`, `move-ontologies` |
| Collaborate and remember | `manage-sharing-and-teams`, `manage-context-notes` |

Each skill's `SKILL.md` says what it covers and when the agent should use it.

## Data and privacy

- The skills are plain text instructions. Nothing in this repository runs code
  on your machine.
- Tool calls go over HTTPS to the Prometheux MCP server, which acts in your
  Prometheux workspace with your permissions. The agent sends the arguments it
  chooses (for example concept code or a question about your data) and receives
  the results.
- Prometheux stores what your agent creates or saves (concepts, results,
  notes, apps) in your workspace until you delete it.
- Sign-in uses OAuth. Your API key is entered on the Prometheux sign-in page,
  never in the chat.
- Tools that create, change or delete data are marked as such, so your agent
  can ask before running them.

Privacy policy: [prometheux.ai/privacy-policy.html](https://www.prometheux.ai/privacy-policy.html)

## Support

- Documentation: [docs.prometheux.ai](https://docs.prometheux.ai)
- Questions and bug reports: open an issue in this repository, or email
  business@prometheux.co.uk

## License

Proprietary. You may install and use these skills to work with Prometheux;
see [LICENSE](LICENSE) for the terms.
