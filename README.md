# Investments-Portfolio-Tracker
An app that will allow user to track their portfolios investments, buy and sell assets, and look up performance metrics. 

# How to runthe API" 
1. Get a free API key from the Alpha Vantage website.
2. Open your .env file and add your key, like it shows in .env.example: ALPHA_VANTAGE_API_KEY=your_key_here. Never commit this file, it is already in .gitignore.
3. Make sure MySQL is running.
4. With your virtual environment active, run on mac python3 -m portfolio_tracker.api and on windows python -m portfolio_tracker.api.
5. The server starts on http://127.0.0.1:5000. Leave that terminal open while you use the API, and send your requests from Postman or curl. To stop it, press Control C.

# How to set up  and run the app?
 **Database set up**
To install MySQL run this command in tour terminal to install and start MySQL `brew install mysql`
`brew services start mysql`.
**Clone the repo and set up you local environment like this**
  1. You need to clone the repo from github to your local machine use this command in your vs code terminal `git clone https://github.com/AshlyCaicedoC/Investments-Portfolio-Tracker.git`. 
  2.  Change the working directory to the Investments-Portfolio-Tracker folder, use this command `cd Investments-Portfolio-Tracker`
  3. Create a virtual environment, use this command for mac `python3 -m venv .venv` and windows `python -m venv .venv`
  4. Activate the virtual environment `ource .venv/bin/activate`
  5. Run this command `pip install -r requirements.txt` this is to guarantee your environment is all set up with the dependencies need to run the up smoothly in your local machine. 
  6. Finally, after you have set this environment run  `python -m portfolio_tracker.main` for windows and for macs run `python3 -m portfolio_tracker.main`.

# Package layout 
1. **Models**
- asset.py: Represents an investment asset, storing its ticker and issuer/name.
- portfolio.py: Represents an investment portfolio, storing its name and description. Its positions and realized gains are calculated from its transactions.
- position.py: Represents an asset holding within a portfolio, storing its ticker, quantity, and average cost.
- transaction.py: Represents a buy or sell transaction, recording the portfolio, asset, transaction side, quantity, price, and date/time.
- cash_account.py: Represents the user's shared cash account and maintains its balance.
2. **Services**
- asset_service.py: Manages asset creation, duplicate prevention, and asset lookup.
- portfolio_service.py: Manages portfolio creation, selection, lookup, deletion, and portfolio summaries.
- price_service.py: Manages manually entered current prices for registered assets.
- cash_service.py: Manages cash deposits and provides access to the shared cash balance.
- transaction_service.py: Manages buying and selling assets, updating positions, cash balances, and realized gains/losses.
3. **Errors**
- base_error.py: Defines the base exception inherited by all custom application errors.
- asset_errors.py: Defines errors related to asset operations.
- portfolio_errors.py: Defines errors related to portfolio operations.
- transaction_errors.py: Defines errors related to buying and selling transactions.
- cash_errors.py: Defines errors related to cash deposits and balance operations.
4. **Application**
- cli.py: Handles user interaction, collects input, displays information, and calls the appropriate services.
- main.py: Configures application logging and starts the application.
- init.py: Marks directories as Python packages so their modules can be imported
5. **API (the web service)**
- __init__.py: Has create_app, the app factory, which builds the Flask app, registers the blueprints and the error handlers.
- __main__.py: Starts the API server with debug off. If the database can't be reached, it says so and closes.
- routes/: One blueprint per business area (account, assets, portfolios, transactions). A route only reads the request, calls the services, and turns the result into JSON.
- schemas.py: The pydantic models that check every request body before it reaches the services.
- error_handlers.py: Turns every error into a JSON answer with the right status code, in one place.
- responses.py: Helpers that turn the services' results into JSON, with money as text.
6. **Storage**
- asset_storage.py, portfolio_storage.py, transaction_storage.py, cash_storage.py: The only modules that talk to the database. They save and return data, and the services decide what is an error.
7. **Market data**
- alpha_vantage.py: The one door to Alpha Vantage. It sends the price request with a timeout, and turns every way it can fail into a PriceUnavailableError. It never logs the API key.


# How to run the tests

From the project folder, with the virtual environment active, write on mac `python3 -m pytest -v` and on windows `python -m pytest -v`. The `-v` (verbose) option lists every test by name with PASSED or FAILED next to it, instead of just a dot per test. The tests use their own in-memory database, so MySQL doesn't need to be running, you don't need an API key, and the tests never call Alpha Vantage.

# How did Test work 

The empty_db fixture in conftest.py is a fixture that allows us to create an empty database for the tests to run on. conftest.py is a module that pytest always opens before the tests start. With this module and the fixtures in it, we guarantee that the tests never touch the database of the actual application, and we avoid tests having external dependencies.

One important fixture is monkeypatch, because this one in specific is what allows us to point to the in-memory database that is used to run the tests instead of the MySQL database(the real one).

Shared setup lives in fixtures. funded_portfolio and set_prices are fixtures that the tests for every service use. All the fixtures that are shared between the tests of each service are stored in conftest.py, so they can be used across all test functions.

A bug I introduced on purpose: while testing the `price_service` module, I changed the constraint on the price from `price < 0` to `price < -1000`. The test `test_negative_price_is_refused` failed, and the report said `FAILED tests/test_price_service.py::test_negative_price_is_refused - Failed: DID NOT RAISE InvalidPriceError`. This happened because the price constraint was altered, and it let negative prices be passed to the app. 

# Decisions


1. **Are fractional shares allowed?**
   Yes, this app is meant for both beginners and experienced investors, so fractional shares are allowed. Quantities and prices are stored as `Decimal` to avoid rounding errors in money calculations.

2. **Is `aapl` the same asset as `AAPL`?**
   Yes, the app converts every ticker to uppercase when it is added and when it is looked up, so `aapl` and `AAPL` all refer to the same asset. This keeps the data consistent and prevents duplicates. Portfolio names work the same way: they are matched without regard to upper or lowercase.

3. **Do fully sold positions still appear in the portfolio view?**
   No, once a position is fully sold, it is removed from the portfolio to avoid confusing the user. Its history is not lost: the buy and sell transactions still appear in View Transactions, and the gain or loss from the sale is kept in the portfolio's realized gain/loss.

4. **How does the portfolio view handle an asset with no current price set?**
   Since prices are now fetched from Alpha vantage, it will not crash. The position is still listed with its ticker, quantity and average cost, but Current Price, Market Value and Unrealized Gain/Loss show "null" in the API, and "N/A" in the cli. Because the app cannot value that asset, it is left out of the Total Market Value and Total Unrealized Gain/Loss. Once the price is available again the assets is counted again. 

5. **Which errors does the user see, and which are only written to the log?**
   - **Shown to the user:** errors caused by user actions, such as an unknown ticker or portfolio, a duplicate asset or portfolio, no portfolio selected, an invalid quantity or price, not enough cash, selling more shares than owned, or deleting a portfolio that still has positions. All of these inherit from `PortfolioTrackerError`; the CLI shows them in red and the app keeps running. Input that is not a valid number shows a yellow message and asks again.

   - **Written to the log:** mainly bugs. `main.py` writes the full technical details to `portfolio_tracker.log`, and the user only sees a short message saying the app has to close. The log also records when the app starts and stops and every price update.

6. **Are current prices stored in the database, or kept in memory and re-entered each run?**
Current prices are not stored in the database. They are fetched from Alpha Vantage each time they're needed, so they're always up to date, and there's no stored price that could get old. The price paid for each trade is stored in the transactions table, so cost basis and realized gain/loss are calculated from there. Market value and unrealized gain/loss use the current price.

7. **How many decimal places do you store for cash, share quantities, and prices, and what does that mean for rounding? For example, what happens to the cash balance when someone buys 3 shares at $33.3333?**
For cash 2 decimal places, for share quantities 4, and for prices 4. Cash has 2 because money is paid in cents, and quantities and prices have 4 so fractional shares and small prices can be saved exactly. All the calculations are done with `Decimal`, so there are no rounding errors while the app is calculating.

The exact cost of the trade is used, with no rounding to the nearest cent. For example, if a user has $10,000.00 and buys 3 shares at $33.3333, the trade costs $99.9999, so the cash would be $9,900.0001. Because the database only keeps 2 decimals for cash, it saves the balance as $9,900.00. The transaction still saves the exact quantity and price. 

8. **Which of your business rules does the database itself enforce, in addition to the checks in your Python code, and why those?**
Quantities have to be greater than 0, the price per share cannot be negative, and the balance cannot be negative. The database checks act like the last line of defense, so when wrong data enters the system it can be stopped, and this prevents the system from breaking.

9. Assets use issuer instead of name, so they don't get mixed up with portfolio names.
10. When the app can't get a price, it answers with a 503, because it's not the client's fault.
11. The summary still comes back when a price is missing, and lists which tickers it left out.
12. Delete sends back a message with a 200, so the user knows the portfolio was deleted.

# API endpoints

All amounts, quantities and prices travel as text in JSON (for example `"250.00"`), never as JSON numbers.

| Feature | Method | URL | Accepts (body) | Returns on success | Refusals |
|---|---|---|---|---|---|
| See cash balance | GET | `/account` | nothing | `200` `{"balance": "10000.00"}` | none |
| Deposit funds | POST | `/account/deposits` | `{"amount": "250.00"}` | `201` `{"amount": "250.00", "balance": "10250.00"}` | 400, 422 |
| Add an asset | POST | `/assets` | `{"ticker": "AAPL", "issuer": "Apple Inc."}` | `201` `{"ticker": "AAPL", "issuer": "Apple Inc."}` | 400, 409 |
| List assets | GET | `/assets` | nothing | `200` `{"assets": [{"ticker": "AAPL", "issuer": "Apple Inc."}]}` | none |
| Create a portfolio | POST | `/portfolios` | `{"name": "Growth", "description": "Tech stocks"}` | `201` `{"name": "Growth", "description": "Tech stocks"}` | 400, 409 |
| List portfolios | GET | `/portfolios` | nothing | `200` `{"portfolios": [{"name": "Growth", "description": "Tech stocks"}]}` | none |
| Delete a portfolio | DELETE | `/portfolios/<name>` | nothing | `200` `{"message": "Portfolio deleted"}` | 404, 422 |
| View a portfolio's summary | GET | `/portfolios/<name>/summary` | nothing | `200` summary (see below) | 404 |
| Buy | POST | `/portfolios/<name>/buys` | `{"ticker": "AAPL", "quantity": "10"}` | `201` trade (see below) | 400, 404, 422, 503 |
| Sell | POST | `/portfolios/<name>/sells` | `{"ticker": "AAPL", "quantity": "4"}` | `201` trade plus `realized_gain` (see below) | 400, 404, 422, 503 |

Any endpoint can also answer `500` if something unexpected breaks on our side.

## Summary response

```json
{
  "name": "Growth",
  "description": "Tech stocks",
  "positions": [
    {
      "ticker": "AAPL",
      "quantity": "10.0000",
      "average_cost": "100.0000",
      "current_price": "130.0000",
      "market_value": "1300.0000",
      "unrealized_gain": "300.0000"
    },
    {
      "ticker": "MSFT",
      "quantity": "5.0000",
      "average_cost": "200.0000",
      "current_price": null,
      "market_value": null,
      "unrealized_gain": null
    }
  ],
  "total_market_value": "1300.0000",
  "total_unrealized_gain": "300.0000",
  "realized_gain": "0",
  "unpriced_tickers": ["MSFT"]
}
```

If the app cannot get a price for an asset, the position is still shown, but its current price, market value and unrealized gain come back as null. Because the app cannot value that asset, it is left out of the totals, and its ticker shows up in unpriced tickers, so the user knows what is missing.

## Buy and sell responses

```json
{
  "portfolio": "Growth",
  "ticker": "AAPL",
  "side": "buy",
  "quantity": "10.0000",
  "price": "150.0000",
  "total": "1500.00000000",
  "balance": "8500.00"
}
```

A sell returns the same fields as a buy, but the side says sell, and it also shows the realized gain or loss from that sale.

## Error responses

Every refusal comes back in the same shape, with an error message and a details list. This way the client can read every error with the same piece of code.

```json
{"error": "You do not have enough cash to complete this purchase.", "details": []}
```

`details` lists every problem by field when the body is invalid, for example:

```json
{"error": "The request body is not valid.", "details": [{"field": "amount", "problem": "Field required"}]}
```

## Status codes

| Code | Meaning |
|---|---|
| 200 | the request worked|
| 201 | It worked, and something new was created |
| 400 | the body was wrong, like a missing field or a number that isn't text|
| 404 | The portfolio, ticker  or URL doesn't exist|
| 405 | The URL exists, but not with that method |
| 409 | It already exists: a duplicate ticker or portfolio name |
| 422 | The request is valid, but it breaks a business rule (amount not above zero, not enough cash, not enough shares, portfolio still holds shares) |
| 500 | Something unexpected broke on our side (details go to the log) |
| 503 | No market price could be fetched from Alpha Vantage, which isn't the client's fault |
