# Inventory & Billing Manager

A local stock ledger with transactional sales and clear, printable receipts.

[![Tests](https://github.com/Uday-deshmukh1/inventory-billing-manager/actions/workflows/tests.yml/badge.svg)](https://github.com/Uday-deshmukh1/inventory-billing-manager/actions/workflows/tests.yml)

**Free locally · No API keys · No subscription · No login · Python standard library**

## Preview

![Application screenshot using example data](docs/screenshot.png)

## The problem

Recording sales separately from stock can lead to overselling and inconsistent totals. This project puts stock deduction and receipt creation in one transaction, so both succeed or neither does.

This is a focused portfolio mini project built around that practical problem. It does not claim production adoption or customer results.

## Features

- Add products with unique SKU, stock and INR price.
- Restock products and identify low stock.
- Record single-product sales with immutable price snapshots.
- Reject overselling and deduplicate retried requests.
- Export sales JSON and print receipts.

## Quick start

Install Python 3.11 or newer. No pip install, npm install, environment file or account is required.

```bash
git clone https://github.com/Uday-deshmukh1/inventory-billing-manager.git
cd inventory-billing-manager
python app.py
```

Open **http://127.0.0.1:8000**. On Windows, use `py` instead of `python` if needed; macOS/Linux may use `python3`. Stop with **Ctrl+C**.

To run several projects at once, choose different ports:

```bash
python app.py --port 8003
```

After installing Python and downloading the repository, the app works without an internet connection. All interface assets are local.

## Two-minute walkthrough

Add a notebook at INR 19.95 with 10 units. Sell 3 units: stock becomes 7 and total is INR 59.85. Try selling 8 more; the sale must fail without changing stock.

## Tech stack

| Layer        | Technology                    | Reason                                         |
| ------------ | ----------------------------- | ---------------------------------------------- |
| Interface    | HTML, CSS, vanilla JavaScript | Responsive interface without a build step      |
| Local server | Python http.server            | Lightweight loopback-only demo                 |
| Storage      | SQLite via sqlite3            | Durable storage without a separate service     |
| Testing      | Python unittest               | No additional test dependency                  |
| Automation   | GitHub Actions                | Windows/Linux and Python 3.11/3.13 test matrix |

## Architecture and decisions

The browser loads files from `static/`. `app.py` serves an allowlist of assets and a JSON API. `project.py` contains domain rules and database schema. `validation.py` provides input checks. SQL values are parameterized and writes run inside a transaction.

The local server checks Host and Origin headers and requires a per-process token for mutations. This supports a personal local workflow; the Python development server is not intended for public hosting.

The UI reloads authoritative state after each successful operation. Invalid input produces a visible error instead of silently changing stored data.

## Folder structure

```text
app.py                 Local HTTP server and transaction boundary
project.py             Domain operations and schema
validation.py          Input validation helpers
static/
  index.html           Page and forms
  style.css            Responsive and print styles
  app.js               Browser interactions
tests/
  test_app.py          Domain and HTTP regression tests
.github/workflows/
  tests.yml            Automated cross-platform checks
.gitignore             Excludes databases and caches
README.md
```

The data/ directory is created on first run and excluded from Git.

## Tests

```bash
python -m unittest discover -s tests -v
```

Tests cover the core domain workflow, invalid inputs, HTTP loading, foreign origins, missing write tokens and malformed JSON. Each test uses temporary storage and leaves personal application data untouched. Tests reduce regressions; they do not establish that every possible bug is absent.

## Data and backup

Records live in data/app.sqlite3. Stop the server before copying this file to a safe backup location. Restore by stopping the server and replacing that file with a backup. Keep personal databases out of GitHub. Use python app.py --data "path/to/app.sqlite3" to choose another database.

## Interview discussion points

Transactions, conditional updates, idempotency, exact money arithmetic and immutable snapshots.

Demonstrate the main workflow, show one failure case, walk through a test, and explain the tradeoffs. Read and understand the implementation before presenting it as part of your portfolio.

## Scope and limitations

Educational ledger, not tax-compliant accounting software. One product per receipt, INR only, no tax, refunds or payment processing. Products can be restocked but not edited or deleted.

This is a personal, local application. It has no cloud synchronization, accounts, telemetry or paid integrations.

## Troubleshooting

- Port occupied: use `--port 8010` and open the printed address.
- Forbidden response: use the exact `http://127.0.0.1:PORT` address.
- Save asks you to refresh: the server restarted; reload to get the new token.
- Storage unavailable: check disk space and write access to the data folder.
- Python missing: install Python 3.11+ and restart your terminal.

## Review exercise

Create a sample product, record its opening stock and issue an invoice. Compare stock before and after the sale and try a quantity exceeding availability. Explain how a transaction keeps stock and invoice records consistent.

## Possible next steps

Extend this project only after understanding the core workflow. Useful next steps include editing workflows, import/restore features and additional browser regression coverage. Public multi-user hosting would require a different server, authentication, authorization and deployment design.
