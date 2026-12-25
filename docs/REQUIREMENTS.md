# Requirements

## Functional Requirements

### FR01: Register an account

**Status:** Implemented. This work also includes the login scaffold for FR02.

As a visitor, I can create an account with a username and password so that I can manage my own portfolios.

**Acceptance criteria**

- Given an unused username and two matching passwords, the account is created and I am redirected to the login page.
- If the username is already taken, an error is shown and no account is created.
- If the passwords do not match, an error is shown and no account is created.
- If any field is empty, an error is shown and no account is created.
- If the password is shorter than 4 characters, an error is shown and no account is created.
- Passwords are stored only as hashes, never in plain text.

### FR02: Log in and log out

**Status:** Scaffold only. The pages, URLs, and method names exist, but the login and logout logic is not implemented yet.

As a registered user, I can log in and log out so that only I can access my portfolios.

**Acceptance criteria**

- With a correct username and password, I am logged in and redirected to my portfolio list.
- With a wrong username or password, the same generic error is shown for both cases.
- If I am not logged in, opening a protected page redirects me to the login page.
- After logging out, protected pages are no longer accessible.
