# Progress

## FR04: Rename and delete my portfolios

Done.

- [x] `portfolio_service.py`: `get_portfolio()` checks the owner, and the detail, edit, and delete pages use it
- [x] `portfolio_service.py`: `check_name()` holds the name rules shared by adding and renaming
- [x] `main.py`: `edit_portfolio()` and `portfolio_edit.html`, with `update_portfolio()`
- [x] `main.py`: `delete_portfolio()`, with the service method and the button in `portfolios.html`
- [x] `tests/test_portfolio.py`: a real test for each acceptance criterion, including the 404 for another user

## FR03: Manage my portfolios

Listing and adding are done. Detail is a scaffold: search for `TODO FR03`.

- [x] `portfolio.py`: the `portfolios` table, where each row belongs to one user
- [x] `portfolio_service.py`: `list_portfolios()` and `create_portfolio()`
- [x] `main.py`: `portfolios()` and `create_portfolio()`
- [x] `tests/test_portfolio.py`: a real test for each implemented acceptance criterion
- [ ] `main.py`: `portfolio_detail()` and `portfolio_detail.html`
- [ ] `tests/test_portfolio.py`: replace the placeholder detail test

## FR02: Log in and log out

Done.

- [x] `user_service.py`: `login()` finds the user and checks the password
- [x] `main.py`: `login()` handles the submitted form and saves the user in the session
- [x] `main.py`: `portfolios()` redirects visitors to the login page
- [x] `main.py`: `logout()` clears the session
- [x] `templates/base.html`: show different links to visitors and logged-in users
- [x] `main.py` and the forms: CSRF protection
- [x] `tests/test_login.py`: a real test for each acceptance criterion
