# Demo runbook

How to run the ARIAL demo, reset it between runs, and recover when something goes wrong. The full
demo script arrives with F1 to F4 and follows `docs/spec-inputs/04-poc-scope-and-demo-data.md`
section 8.

## The day before

- [ ] Laptop on power, Docker Desktop installed and set to start at login.
- [ ] Docker Desktop has at least 4 GB of memory (Settings → Resources).
- [ ] Pull the latest code: `git pull`.
- [ ] Run `make demo` once on the network you will present from. The first run downloads images;
      after that the demo starts in about 20 seconds without needing the internet.
- [ ] Open <http://localhost:8080> and check: four components **Up**, "As of 15 Dec 2026", five
      users.
- [ ] Open <http://localhost:8025> and check the mail catcher loads.
- [ ] Turn off notifications and close unrelated browser tabs.

## Thirty minutes before

1. Open Docker Desktop and wait until it says it is running.
2. In Terminal, from the `arial-poc` folder, run `make reset`. This wipes everything from rehearsal
   and starts clean.
3. Open the web app and the mail catcher in two browser tabs.
4. Leave both tabs open. Do not run `make reset` again during the demo.

## During the demo

The demo uses recorded model outputs (`ARIAL_LLM_MODE=recorded`), so it gives the same answers every
time and does not need the internet or model credentials.

## Between runs

`make reset` returns everything to the starting state, including the intake queue and the mail
catcher.

## When something goes wrong

| Symptom | What to do |
|---|---|
| `make demo` says Docker is not running | Open Docker Desktop, wait until it says it is running, run `make demo` again. |
| A page shows a component as **Down** | Wait 10 seconds; the page re-checks by itself. If it stays down, run `make demo` again. |
| "port is already allocated" | Another program uses port 8080, 8000, 8025, 1025 or 55432. Quit it, or copy `.env.example` to `.env`, change the port, and run `make demo`. |
| `make demo` fails during start-up | It prints the service log. Run `make reset`. If that fails too, restart Docker Desktop and run `make reset` again. |
| The web app is blank | Hard-refresh the browser (Cmd+Shift+R). |
| Figures look wrong | Check the as-of date in the header says 15 Dec 2026. If not, check `ARIAL_AS_OF_DATE` in `.env`, then run `make demo`. |
| A model call fails (live mode only) | Set `ARIAL_LLM_MODE=recorded` in `.env` and run `make demo`. Recorded mode needs no model. |
| Everything is stuck | Quit Docker Desktop, open it again, run `make reset`. This takes under a minute once images are cached. |

## Windows laptops

Run every command in an Ubuntu (WSL2) terminal, not PowerShell. Clone the repository inside the
Linux file system (for example `~/arial-poc`), not under `/mnt/c`, or start-up is slow. Docker
Desktop must use the WSL 2 engine with integration turned on for your Ubuntu distribution
(Settings → Resources → WSL integration). Open the addresses in your normal Windows browser.

## Stopping

`make stop` stops the containers and keeps the data. `make demo` starts them again.
