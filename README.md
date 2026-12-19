# Employee IT Help Desk

A Python capstone that uses Groq and LangGraph to route employee requests to a knowledge base, ticket lookup, or ticket creation. The project uses three sample articles, a seeded VPN ticket (#123), and a local SQLite ticket store.

## Run on Windows

Open PowerShell in the project folder. Use Python 3.11 or later. The Streamlit version was developed on Python 3.13.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe helpdesk.py --demo --trace
```

The offline demo runs a scripted conversation through the same LangGraph workflow and tools. On a new demo database the printer request creates ticket #124. On later runs the demo reuses the saved ticket. To demonstrate a fresh creation again, choose a new filename with `--db`.

For live chat, create a key in the [Groq console](https://console.groq.com/keys). Set the key in local Streamlit Secrets as shown below. The CLI also accepts `GROQ_API_KEY` from the environment. The default model is `openai/gpt-oss-20b` and can be changed with `GROQ_MODEL`. The model must support [Groq local tool calling](https://console.groq.com/docs/tool-use/local-tool-calling).

```powershell
.\.venv\Scripts\python.exe helpdesk.py --trace
```

Type `/exit` to quit. Use `confirm` or `cancel` when a draft is pending. On macOS or Linux, use `python3 -m venv .venv` and replace `.\.venv\Scripts\python.exe` with `./.venv/bin/python` in the commands above.

## Run the Streamlit app locally

Install the dependencies above. Add your Groq key to the local file `.streamlit/secrets.toml`, which is excluded by `.gitignore`. Leave the submission's `.env` template blank.

```toml
GROQ_API_KEY = "your_actual_key"
GROQ_MODEL = "openai/gpt-oss-20b"
```

```powershell
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py
```

Use the sidebar to show the workflow trace. The browser chat follows the same LangGraph routes as the CLI. A ticket draft displays **Confirm ticket** and **Cancel draft** buttons. Each browser session gets its own conversation and temporary SQLite store, seeded with fictional ticket #123. Reloading into a new session or restarting the app resets the web demo data.

**Streamlit live verification.** Knowledge search returned KB-101, lookup found ticket #123 Open, and the Confirm ticket button saved ticket #124 after showing a preview. A follow-up lookup found #124 Open. A separate browser session started with only its own seeded ticket #123.

## Deploy privately on Streamlit Community Cloud

1. Create a **private** GitHub repository. Upload `streamlit_app.py`, `helpdesk.py`, `requirements.txt`, `.gitignore`, and `README.md` at its root. Include `demo/` if you want the README's PowerPoint link to work in GitHub. The local secrets file stays on your computer.
2. Sign in on [Streamlit Community Cloud](https://share.streamlit.io/) and connect GitHub. Grant access to this private repository.
3. Choose **Create app**, select the private repository and branch, and enter `streamlit_app.py` as the main file. In **Advanced settings**, select Python 3.13 and enter the same two TOML settings shown above in **Secrets**. Enter the real key directly in the Secrets field.
4. Deploy, then open **App settings** and verify the app is **Private**. Use **Share** to grant access to your evaluator, if needed. Try the three live prompts in the deck's speaker notes to verify the hosted instance.

[Community Cloud deployment](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) · [Managing secrets](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management) · [Sharing a private app](https://docs.streamlit.io/deploy/streamlit-community-cloud/share-your-app)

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

