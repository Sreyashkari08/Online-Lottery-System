# Online Lottery System (OLS)

A beginner-friendly web application where users can browse lottery draws, pick numbers (or use random
Quick Pick), buy tickets, view their ticket history and verify tickets against published results.
Administrators create draws, publish winning numbers and review tickets and users.

**Stack:** HTML5, CSS3, JavaScript, Bootstrap 5 | Python + Flask | MySQL 8.0 + PyMySQL.
*This is a demonstration project. No real money or payment is involved.*

## Project structure
```
ols/
  app.py            Flask routes and application logic
  config.py         Configuration (reads OLS_* environment variables)
  db.py             PyMySQL connection helpers
  utils.py          Validation, random numbers, ticket checking
  init_db.py        Creates ols_db, tables and sample data
  schema.sql        Table definitions   |  sample_data.sql  Demo data
  requirements.txt  README.md  TESTING.md
  templates/        HTML pages (Jinja2)  |  static/  css, js, images
  tests/            Automated tests (pytest)
```

## Setup on Windows (PowerShell, Visual Studio Code)

**Prerequisites:** Python 3.10+ (tick "Add Python to PATH" when installing) and MySQL Server 8.0
(MySQL Installer for Windows). Remember the `root` password you choose during the MySQL installation.

1. **Open the project folder** in VS Code (`File > Open Folder > ols`), then open the terminal (`Ctrl + ``).
   ```powershell
   cd C:\path\to\ols
   ```
2. **Create and activate a virtual environment**
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```
   If PowerShell blocks the script, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` and retry.
3. **Install the dependencies**
   ```powershell
   pip install -r requirements.txt
   ```
4. **Start MySQL** (PowerShell as Administrator; the service is usually named `MySQL80`)
   ```powershell
   Get-Service *mysql*
   net start MySQL80
   ```
5. **Configure the credentials** (environment variables for the current terminal only)
   ```powershell
   $env:OLS_DB_HOST = "localhost"
   $env:OLS_DB_PORT = "3306"
   $env:OLS_DB_USER = "root"
   $env:OLS_DB_PASSWORD = "your-mysql-password"
   $env:OLS_DB_NAME = "ols_db"
   $env:OLS_SECRET_KEY = "type-any-long-random-text-here"
   ```
   These must be set again whenever you open a new terminal. Credentials are never stored in the code.
6. **Create and initialise the database** (creates `ols_db`, all tables and demo data)
   ```powershell
   python init_db.py
   ```
   Use `python init_db.py --reset` to wipe and rebuild `ols_db` from scratch.
7. **Run the application**
   ```powershell
   python app.py
   ```
8. **Open the website:** <http://127.0.0.1:5000>

## Demo accounts
| Role | Email | Password |
|---|---|---|
| Administrator | admin@ols.local | Admin@123 |
| User | alice@example.com | User@1234 |
| User | bob@example.com | User@1234 |

Draw 4 ("Last Week Special") is already completed so you can see winner verification immediately.

## Features
Registration and login (hashed passwords, sessions, CSRF protection) | User dashboard | Draw listing |
Ticket booking with number grid | Quick Pick random numbers | Ticket history | Result publication |
Automatic winner verification (Jackpot = all numbers match, Second Prize = all but one, Third Prize = all but two) |
Admin dashboard (create / open / close / delete draws, publish results, view all tickets and users).

## Database
`users` -> `tickets` -> `ticket_numbers`; `lottery_draws` -> `tickets`; `lottery_draws` -> `lottery_results` (one result per draw, enforced by a UNIQUE key).
All relationships use foreign keys; passwords are stored only as PBKDF2 hashes.

## Troubleshooting
* `Can't connect to MySQL server` - MySQL is not running or the `OLS_DB_*` variables are wrong (step 4/5).
* `Access denied for user` - wrong `OLS_DB_PASSWORD`.
* `ModuleNotFoundError` - the virtual environment is not active or step 3 was skipped.
* Pages look unstyled - Bootstrap loads from a CDN, so an internet connection is needed.

See `TESTING.md` for the test plan.


Live Demo Link: https://online-lottery-system-2.onrender.com
