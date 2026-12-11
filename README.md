# ARIAL

ARIAL is a proof of concept for commercial loan servicing. It reads loan origination PDFs and puts
each loan's details in one workspace: contacts, journey stage, the payment schedule, late payments,
and the reach-outs that are due. People can act from there, for example by emailing a borrower
from an alert or starting a default for approval.

> **Synthetic data only.** Every borrower, person, document, payment and figure in this repository
> is invented. Tax IDs start with `00-` and email addresses end in `.example`. Email goes only to a
> local mail catcher. Do not add real customer data.

## Status

| Feature | What it adds | State |
|---|---|---|
| F0 Repository foundation | One-command demo, health page, seed users, synthetic PDFs, CI | Done |
| F1 Intake | Pick a package from the queue, classify and extract, review, activate | Done |
| F2 Loan workspace | Portfolio, Loan 360, schedule and chart, payments, payoff, contacts, brief | Done |
| F3 Alerts and outreach | Stage timeline, alerts and work queues, fact-checked emails to the mail catcher, calls and promises | Done |
| F4 Default workflow | Initiate, approve (maker-checker), notice of default PDF, notice sent | Done |

The specifications live in [`specs/`](specs/), one folder per feature. The original inputs are in
[`docs/spec-inputs/`](docs/spec-inputs/).

## Quickstart (about 5 minutes)

You need **Docker Desktop** and **git**. Nothing else.

### Mac

1. Install Docker Desktop from <https://www.docker.com/products/docker-desktop/> and open it. Wait
   until it says Docker Desktop is running.
2. Open Terminal and run:

   ```bash
   git clone https://github.com/LucasNicastroStory/arial-poc.git
   cd arial-poc
   make demo
   ```

   macOS may ask to install the command-line developer tools the first time you run `make` or
   `git`. Click **Install**, then run the command again.

3. When it prints the addresses, open <http://localhost:8080>. It opens on the intake queue with
   six packages waiting. The **System** page should show four components as **Up**, "As of 15 Dec
   2026" and five users, and **Portfolio** should list ten loans covering every journey stage.

The first run downloads and builds images, which takes a few minutes. Later starts take about
20 seconds.

### Windows

Use WSL2. Install Docker Desktop and turn on **Use the WSL 2 based engine** in its settings. Open an
Ubuntu terminal from the Start menu, then run the same three commands as on a Mac. Open the
addresses in your normal Windows browser.

### Linux

Install Docker Engine with the Compose plugin and `make`, then run the same three commands.

## Addresses

| What | Address |
|---|---|
| Web app | <http://localhost:8080> |
| Mail catcher (every email ARIAL sends) | <http://localhost:8025> |
| API documentation | <http://localhost:8000/api/v1/docs> |

To change a port, copy `.env.example` to `.env` and edit it.

## Everyday commands

| Command | Does |
|---|---|
| `make demo` | Start everything. Safe to run again. |
| `make stop` | Stop, keeping the data. |
| `make reset` | Wipe all data and start fresh. Use this before a demo. |
| `make seed` | Reload the seed data into the running demo. |
| `make help` | List every command. |
| `make e2e` | Browser tests against the running demo (needs pnpm). |

Developer commands (`make test`, `make lint`, `make fmt`, `make generate`) need uv and pnpm. See
[CONTRIBUTING.md](CONTRIBUTING.md).

## Demo users

Demo mode has no passwords. The switcher in the header changes who you are acting as.

| Name | Role | Can |
|---|---|---|
| Marcus Oyelaran | Operations analyst | Start intakes from the queue, resolve flagged fields, activate loans |
| Dana Whitfield | Relationship manager | Edit contacts, email borrowers, log calls, handle their alerts |
| Tomas Herrera | Collections | Work delinquent loans, start a default, mark the notice sent |
| Priya Raman | Credit officer | Approve or reject a default, view the audit timeline |
| Samuel Achterberg | Auditor | View everything and export the audit timeline; change nothing |

Everyone can view the portfolio and each loan's workspace.

## The demo date

ARIAL treats **15 December 2026** as today, so the figures match the spec every time. The date
comes from `ARIAL_AS_OF_DATE` in `.env`.

## Documents

| Document | For |
|---|---|
| [docs/demo-runbook.md](docs/demo-runbook.md) | Running, resetting and recovering the demo |
| [docs/architecture.md](docs/architecture.md) | How the system is built today |
| [docs/adr/](docs/adr/) | Why key decisions were made |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Local setup, branching, pull requests |
| [CHANGELOG.md](CHANGELOG.md) | What changed in each release |
| [seed/pdf/](seed/pdf/) | The 94 synthetic loan documents |
