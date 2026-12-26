# Progress

## FR02: Log in and log out

Done. The portfolio list is still a placeholder page.

- [x] `user_service.py`: `login()` finds the user and checks the password
- [x] `main.py`: `login()` handles the submitted form and saves the user in the session
- [x] `main.py`: `portfolios()` redirects visitors to the login page
- [x] `main.py`: `logout()` clears the session
- [x] `templates/base.html`: show different links to visitors and logged-in users
- [x] `main.py` and the forms: CSRF protection
- [x] `tests/test_login.py`: a real test for each acceptance criterion
