# Online Lottery System (OLS) - Testing Guide

## 1. Installation, database and start-up
Follow the steps in `README.md` (PowerShell commands):
```powershell
cd C:\path\to\ols
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
net start MySQL80                      # as Administrator
$env:OLS_DB_HOST="localhost"; $env:OLS_DB_PORT="3306"; $env:OLS_DB_USER="root"
$env:OLS_DB_PASSWORD="your-mysql-password"; $env:OLS_DB_NAME="ols_db"; $env:OLS_SECRET_KEY="any-long-text"
python init_db.py --reset              # expected: [OLS] Database 'ols_db' is ready.
python app.py                          # expected: Running on http://127.0.0.1:5000
```

## 2. Automated tests
```powershell
python -m pytest -v
```
| File | What it checks | Needs MySQL |
|---|---|---|
| `tests/test_utils.py` | validation, random numbers, prize calculation | No |
| `tests/test_access.py` | login-required, admin-only (403), CSRF rejection | No |
| `tests/test_integration.py` | registration, login, booking, history, results, admin flow | Yes |

The integration tests use a **separate database `ols_test_db`** (created and reset automatically) and are skipped
if MySQL cannot be reached. **Expected output:** `16 passed`.

## 3. Manual test cases
Start with a fresh database (`python init_db.py --reset`) and open http://127.0.0.1:5000.

| ID | Area | Steps | Expected result |
|---|---|---|---|
| T1 | Registration | Register > fill name, new email, password `Passw0rd1` (twice) > submit | Redirect to Login with green message "Registration successful!" |
| T2 | Registration (invalid) | Use password `abc`, or a different confirmation, or an invalid email | Red messages explain each problem; no account is created |
| T3 | Registration (duplicate) | Register again with an existing email (e.g. alice@example.com) | "An account with this email already exists." |
| T4 | Login | Login as alice@example.com / User@1234 | Dashboard opens; navbar shows "Hi, Alice Johnson" and Logout |
| T5 | Login (wrong) | Wrong password | "Invalid email or password." and you stay on the Login page |
| T6 | Logout | Click Logout | Home page with "You have been logged out."; /dashboard now redirects to Login |
| T7 | Dashboard | Login as alice | Counts: 3 tickets, $150.00 spent, 2 winning tickets; open draws and recent tickets listed |
| T8 | Draw listing | Open Lottery Draws | 4 cards with price, pick rule, date, status: three "Open", one "Result published" |
| T9 | Manual booking | Draws > Daily Lucky 5 > Buy Ticket > click 5 numbers > Buy Ticket | Buy button enabled only at 5 numbers; redirect to My Tickets; message "Ticket #6 purchased..."; new ticket "Awaiting result" |
| T10 | Number limit | On the booking page try to click a 6th number on Daily Lucky 5 | Nothing happens; counter stays at 5 / 5 |
| T11 | Random numbers | On the booking page click Quick Pick several times | Each click shows 5 different numbers between 1 and 36 (6 numbers between 1-49 on other draws) |
| T12 | Booking protection | Logged out, open /draws/1/book | Redirected to Login; after logging in you return to the booking page |
| T13 | Ticket history | Login as alice > My Tickets | 4+ tickets, newest first, each with draw name, numbers, price, date and result badge |
| T14 | Winner verification | Login as alice > My Tickets / Results > Last Week Special | Winning numbers 5, 12, 23, 31, 40, 44. Ticket #1 = **Jackpot** (6 matches), ticket #2 = **Second Prize** (5 matches). Matching numbers are gold |
| T15 | No prize / third prize | Login as bob > Results > Last Week Special | Ticket #3 "No prize" (3 matches); ticket #4 "Third Prize" (4 matches) |
| T16 | Results page | Open Results (no login needed) | Card for Last Week Special with winning numbers |
| T17 | Admin access | Login as admin@ols.local / Admin@123 | Redirect to Administrator Dashboard with user, draw, ticket and revenue counts |
| T18 | Admin protection | Login as alice, open /admin | "403 - You do not have permission" page |
| T19 | Create draw | Admin > Create a new draw (title, price 25, 6 numbers, 49, future date) > Create | "New lottery draw created."; draw appears in the table and on Lottery Draws |
| T20 | Create draw (invalid) | Use a date in the past or price 0 | Red error message; no draw created |
| T21 | Close / reopen | Click Close on a draw, then check Lottery Draws | Badge changes to "Closed" and booking is refused ("closed for ticket sales"); Reopen restores it |
| T22 | Publish result | Admin > Publish result on "Festival Bumper" > Generate random numbers > Publish Result | "Winning numbers published."; draw becomes "Result published"; it appears on the Results page; tickets for it are verified |
| T23 | Publish only once | Open /admin/draws/3/result again | Redirected to the result page (info message) |
| T24 | Admin views | Admin > All Tickets (filter by draw) and All Users | Tickets with player names; users with roles and ticket counts |
| T25 | Delete protection | Delete "Last Week Special" (has tickets) | "This draw already has tickets and cannot be deleted." A draw with no tickets is deleted |
| T26 | Security | Check the `users` table in MySQL: `SELECT email, password_hash FROM users;` | Hashes start with `pbkdf2:sha256:` - no plain-text passwords |
