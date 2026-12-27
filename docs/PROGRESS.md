# Progress

## FR07: Real stock prices

Done. This finishes the price scaffold from FR06.

- [x] `price_provider.py`: `FinnhubProvider`, then `YahooProvider`, with no default price
- [x] `price_provider.py`: remember prices for 60 seconds, and skip a source that is down for 30 seconds
- [x] `price_provider.py`: separate errors for a stock that does not exist, a stock that is not from the US, and a price that is unavailable
- [x] `portfolio_service.py`: no trade without a price, and one spelling for share classes such as BRK.B
- [x] `portfolio_detail.html`: show a dash and a notice when a price is missing
- [x] `tests/test_price_provider.py` and `tests/test_trade.py`: a real test for each acceptance criterion, without using the network

## FR06: Buy and sell stocks

Done. Real prices moved to FR07.

- [x] `transaction.py`: the `transactions` table. Holdings are calculated from it, so they have no table of their own
- [x] `portfolio.py`: deleting a portfolio also deletes its transactions
- [x] `portfolio_service.py`: `buy_stock()` and `sell_stock()`, with the forms in `buy.html` and `sell.html`
- [x] `portfolio_service.py`: `get_holdings()` and `get_summary()` calculate the amounts on the detail page
- [x] `main.py`: `current_price()`, with `price_field.html` and `static/price.js`, for the Get Current Price button
- [x] `portfolio_detail.html`: list the holdings and transactions
- [x] `tests/test_trade.py`: a real test for each implemented acceptance criterion

## FR05: View a portfolio's details

Done. Buying, selling, and the calculations moved to FR06.

- [x] `main.py`: `portfolio_detail()` and the three areas in `portfolio_detail.html`
- [x] `main.py`: `buy()` and `sell()` check the owner and open their pages
- [x] `tests/test_portfolio.py`: a real test for each implemented acceptance criterion

## FR04: Rename and delete my portfolios

Done.

- [x] `portfolio_service.py`: `get_portfolio()` checks the owner, and the detail, edit, and delete pages use it
- [x] `portfolio_service.py`: `check_name()` holds the name rules shared by adding and renaming
- [x] `main.py`: `edit_portfolio()` and `portfolio_edit.html`, with `update_portfolio()`
- [x] `main.py`: `delete_portfolio()`, with the service method and the button in `portfolios.html`
- [x] `tests/test_portfolio.py`: a real test for each acceptance criterion, including the 404 for another user

## FR03: Manage my portfolios

Done. The detail page moved to FR05.

- [x] `portfolio.py`: the `portfolios` table, where each row belongs to one user
- [x] `portfolio_service.py`: `list_portfolios()` and `create_portfolio()`
- [x] `main.py`: `portfolios()` and `create_portfolio()`
- [x] `tests/test_portfolio.py`: a real test for each implemented acceptance criterion

## FR02: Log in and log out

Done.

- [x] `user_service.py`: `login()` finds the user and checks the password
- [x] `main.py`: `login()` handles the submitted form and saves the user in the session
- [x] `main.py`: `portfolios()` redirects visitors to the login page
- [x] `main.py`: `logout()` clears the session
- [x] `templates/base.html`: show different links to visitors and logged-in users
- [x] `main.py` and the forms: CSRF protection
- [x] `tests/test_login.py`: a real test for each acceptance criterion
