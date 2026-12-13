# OpenPoke 🌴

> The **take-home fork** limits the interaction-agent prompt to eight helpers, shows who owns matching reminders, and lets the stored roster grow as new helpers are added ([submission](SUBMISSION.md), [frozen search decision](evals/results/reformulation-decision-ccd1b8e.md) and [final regression screen](evals/results/stage2-fix-ccd1b8e.md)). Walkthrough: [video](https://youtu.be/BPWabC7cXiU) · [slides](https://hubeiqiao.com/general-magic/openpoke) · [transcript](WALKTHROUGH.md).

OpenPoke is a simplified, open-source take on [Interaction Company’s](https://interaction.co/about) [Poke](https://poke.com/) assistant—built to show how a multi-agent orchestration stack can feel genuinely useful. It keeps the handful of things Poke is great at (email triage, reminders, and persistent agents) while staying easy to spin up locally.

- Multi-agent FastAPI backend that mirrors Poke's interaction/execution split, powered by [OpenRouter](https://openrouter.ai/).
- Gmail tooling via [Composio](https://composio.dev/) for drafting/replying/forwarding without leaving chat.
- Trigger scheduler and background watchers for reminders and "important email" alerts.
- Next.js web UI that proxies everything through the shared `.env`, so plugging in API keys is the only setup.

## Requirements
- Python 3.11+ (the evals use `asyncio.TaskGroup` and `typing.NotRequired`; verified on Python 3.12)
- Node.js 18+
- npm 9+

## Quickstart
1. **Clone and enter the repo.** The default branch already includes the fix.
   ```bash
   git clone https://github.com/hubeiqiao/openpoke.git
   cd openpoke
   ```
2. **Create a shared env file.** Copy the template and open it in your editor:
   ```bash
   cp .env.example .env
   ```
3. **Get your API keys and add them to `.env`:**
   
   **OpenRouter (Required)**
   - Create an account at [openrouter.ai](https://openrouter.ai/)
   - Generate an API key
   - Replace `your_openrouter_api_key_here` with your actual key in `.env`
   
   **Composio (Required for Gmail)**
   - Sign in at [composio.dev](https://composio.dev/)
   - Create an API key
   - Set up Gmail integration and get your auth config ID
   - Replace `your_composio_api_key_here` and `your_gmail_auth_config_id_here` in `.env`
4. **(Required) Create and activate a Python 3.11+ virtualenv:**
   ```bash
   # Ensure you're using Python 3.11+
   python3.11 -m venv .venv
   source .venv/bin/activate
   
   # Verify Python version (should show 3.11+)
   python --version
   ```
   On Windows (PowerShell):
   ```powershell
   # Use Python 3.11+ (adjust path as needed)
   python3.11 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   
   # Verify Python version
   python --version
   ```

5. **Install backend dependencies:**
   ```bash
   pip install -r server/requirements.txt
   ```
6. **Install frontend dependencies:**
   ```bash
   npm install --prefix web
   ```
7. **Start the FastAPI server:**
   ```bash
   python -m server.server --reload
   ```
8. **Start the Next.js app (new terminal):**
   ```bash
   npm run dev --prefix web
   ```
9. **Connect Gmail for email workflows.** With both services running, open [http://localhost:3000](http://localhost:3000), head to *Settings → Gmail*, and complete the Composio OAuth flow. This step is required for email drafting, replies, and the important-email monitor.

The web app proxies API calls to the Python server using the values in `.env`, so keeping both processes running is required for end-to-end flows.

## Project Layout
- `server/` – FastAPI application and agents
- `web/` – Next.js app
- `server/data/` – runtime data (ignored by git)

## License
MIT — see [LICENSE](LICENSE).
