# Progress

## FR02: Log in and log out

The pages, URLs, and method names are in place. The logic is not written yet. Suggested order:

- [ ] `user_service.py`: `login()` finds the user and checks the password
- [ ] `main.py`: `login()` handles the submitted form and saves the user in the session
- [ ] `main.py`: `portfolios()` redirects visitors to the login page
- [ ] `main.py`: `logout()` clears the session
- [ ] `templates/base.html`: show different links to visitors and logged-in users
- [ ] `main.py` and the forms: CSRF protection
- [ ] `tests/test_login.py`: replace each skipped test with a real one

Find every open item with `git grep -n --untracked "TODO FR02"`.
