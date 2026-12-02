# Prometheux for Claude

Prometheux is a knowledge graph and reasoning platform. This plugin connects
Claude to your Prometheux workspace and teaches it how to work there: connect
data sources, design an ontology, write concepts in Vadalog, SQL, Python or
Cypher, run them, and present the results in apps.

## What's inside

- **The Prometheux MCP server** (`https://api.prometheux.ai/px-remote-mcp-server/mcp`),
  the same remote server as the Prometheux connector. It gives Claude the tools
  to list, create, validate and run concepts, manage data sources, schemas,
  apps, schedules, sharing and context notes.
- **25 skills**: the playbooks Prometheux's own assistant follows, such as
  `author-concept`, `generate-vadalog`, `bind-data-sources`, `build-app`,
  `answer-data-questions`, `graph-analytics` and `manage-compute`. Claude loads
  one when a task calls for it.

## Requirements

- A Prometheux account. Sign up at https://www.prometheux.ai.
- A Prometheux API key (Settings → API keys in the Prometheux app).

## Setup

1. Install the plugin.
2. The first time Claude uses a Prometheux tool, a browser window opens the
   Prometheux sign-in page. Enter your username, organization and API key.
3. Ask Claude something like:
   - "List my Prometheux ontologies."
   - "Create a concept that flags customers with more than three late payments, then run it."
   - "Build an app that shows the top suppliers by risk score."

Full guide: https://docs.prometheux.ai/integrations/mcp/claude

## Data handling

- The plugin itself runs no code on your machine. Its skills are text
  instructions for Claude.
- Tool calls go to the Prometheux MCP server over HTTPS, which forwards them to
  your Prometheux workspace (`api.prometheux.ai`). Claude sends the tool
  arguments it chooses (for example concept code, ontology ids, questions about
  your data) and receives the results.
- Prometheux stores what your agent creates or saves (concepts, results,
  notes, apps) in your workspace until you delete it.
- Sign-in uses OAuth. Your API key is entered on the Prometheux sign-in page,
  never in Claude, and is sealed in an encrypted token that the server does not
  store.
- Tools that create, change or delete data in your workspace are marked as such,
  so Claude asks before running them.
- Privacy policy: https://www.prometheux.ai/privacy-policy.html

## Support

business@prometheux.co.uk · https://docs.prometheux.ai
