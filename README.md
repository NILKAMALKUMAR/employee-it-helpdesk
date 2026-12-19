# Employee IT Help Desk

A Python capstone that uses Groq and LangGraph to route employee requests to a knowledge base, ticket lookup, or ticket creation. The project uses three sample articles, a seeded VPN ticket (#123), and a local SQLite ticket store.

## Run on Windows

Open PowerShell in the project folder. Python 3.11 or later is recommended.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe helpdesk.py --demo --trace
```

The offline demo runs a scripted conversation through the same LangGraph workflow and tools. On a new demo database the printer request creates ticket #124. On later runs the demo reuses the saved ticket. To demonstrate a fresh creation again, choose a new filename with `--db`.

For live chat, create a key in the [Groq console](https://console.groq.com/keys). Open the local `.env` file and set `GROQ_API_KEY=your_actual_key`. Keep this file private. The default model is `openai/gpt-oss-20b` and can be changed with `GROQ_MODEL`. The model must support [Groq local tool calling](https://console.groq.com/docs/tool-use/local-tool-calling).

```powershell
.\.venv\Scripts\python.exe helpdesk.py --trace
```

Type `/exit` to quit. Use `confirm` or `cancel` when a draft is pending. On macOS or Linux, use `python3 -m venv .venv` and replace `.\.venv\Scripts\python.exe` with `./.venv/bin/python` in the commands above.

## Workflow

```text
START ── pending draft? ── yes ──► confirm ──► END
                 │
                 no
                 ▼
                agent ── tool call? ── yes ──► tools ──► END
                               │
                               no
                               ▼
                              END
```

- **Understand and decide.** Groq reads the conversation and chooses a bound tool or replies directly. Greetings, clarifying questions, and unsupported requests can end without a tool call.
- **Select and call.** `knowledge_search(query)` looks up sample articles, `ticket_lookup(ticket_id)` reads SQLite, and `create_ticket(title, description, location)` saves a confirmed request. The tool route renders actual tool results for the user.
- **Maintain state.** A LangGraph checkpointer stores the message history and pending draft under the session thread ID. Conversation history lasts for the CLI process. Tickets persist across launches in SQLite.
- **Validate and recover.** The app validates tool inputs, rejects unsupported tool names, and asks for confirmation before writes. Matching normalized titles and locations for the demo employee reuse an existing ticket, with a database constraint protecting repeated submissions. The app handles unknown IDs, malformed tools, SQLite errors, and model errors. Semantic paraphrases can produce different titles and are outside the database duplicate rule.

[Open the PowerPoint demo deck](demo/Employee%20IT%20Help%20Desk%20Demo.pptx).

## Live Groq test results

The CLI test ran with Groq model `openai/gpt-oss-20b` in live mode. The `--trace` output showed which tool Groq selected for each request.

| Tool | Test | Observed result |
| --- | --- | --- |
| `knowledge_search` | Ask for VPN troubleshooting. | Returned article **KB-101** with VPN troubleshooting steps. |
| `ticket_lookup` | Check seeded VPN ticket **#123**. | Found the ticket and reported its status as **Open**. |
| `create_ticket` | Report a printer paper jam at **HQ floor 2**. | Displayed the draft, waited for `confirm`, and saved ticket **#124**. A follow-up lookup and a SQLite read verified that the new ticket was **Open**. |

The live test used a temporary SQLite database with fictional data. Ticket **#124** belongs to that test database.

## Demo prompts

| Say | Expected result |
| --- | --- |
| Hello | Direct reply without a tool |
| My VPN won't connect. | Guidance from article KB-101 |
| What is the status of ticket #123? | Open |
| What is its status again? | Looks up the same ticket from conversation state |
| Open a ticket for the printer jam. | Asks for missing information |
| It is at HQ floor 2. The printer displays a paper-jam error. | Shows the ticket preview |
| confirm | Creates a ticket or returns the existing matching ticket |
| Open another ticket for that same jam. Then reply `confirm` to its preview. | Returns the existing ticket for a matching draft |
| Close my ticket. | Explains available actions |
| Check ticket #999. | Reports that the ticket was not found |

This is a single-employee capstone with fictional data. The live path sends chat messages and tool results to Groq. The scripted demo uses no API. Neither mode requires an external ticketing system.

