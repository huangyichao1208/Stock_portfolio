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

**Status:** Implemented.

As a registered user, I can log in and log out so that only I can access my portfolios.

**Acceptance criteria**

- With a correct username and password, I am logged in and redirected to my portfolio list.
- With a wrong username or password, the same generic error is shown for both cases.
- If I am not logged in, opening a protected page redirects me to the login page.
- After logging out, protected pages are no longer accessible.

### FR03: Manage my portfolios

**Status:** Implemented. The detail page is covered by FR05.

As a logged-in user, I can add portfolios and see them in a list so that I can keep track of my investments.

**Acceptance criteria**

- The list shows the name and cash amount of each of my portfolios, and never shows another user's portfolios.
- Given a name and a cash amount, the portfolio is created and I am redirected to the list.
- The cash amount is filled in with $10,000.00. If I leave it empty, that default is used.
- If the name is empty, or I already have a portfolio with the same name (ignoring upper and lower case), an error is shown and no portfolio is created.
- If the cash amount is not a number, is negative, or is more than $1,000,000,000.00, an error is shown and no portfolio is created.
- If I am not logged in, every portfolio page redirects me to the login page.

### FR04: Rename and delete my portfolios

**Status:** Implemented.

As a logged-in user, I can rename and delete my portfolios so that my list stays up to date.

**Acceptance criteria**

- The edit form is filled in with the current name. Given a new name, the portfolio is renamed and I am redirected to the list.
- Only the name can be changed. A cash amount sent with the request is ignored.
- If the name is empty, or another of my portfolios has the same name (ignoring upper and lower case), an error is shown and nothing changes.
- Saving a portfolio with its own current name is not an error.
- Before deleting, the browser asks me to confirm. The portfolio is then deleted permanently and I am redirected to the list.
- Opening the delete URL directly does not delete anything.
- Opening, editing, or deleting a portfolio that belongs to another user returns 404, the same as one that does not exist.
- If I am not logged in, opening, editing, and deleting redirect me to the login page.

### FR05: View a portfolio's details

**Status:** In progress. The detail page works. Buy and Sell are scaffolds.

As a logged-in user, I can open one of my portfolios so that I can see its value, its holdings, and its history in one place.

**Acceptance criteria**

- The page shows the portfolio's name and three areas, from top to bottom: the amounts, the holdings, and the transaction history.
- The first area shows Stock Capital, Remaining Cash, and Profit/Loss. A portfolio with no holdings and no transactions shows its full cash amount, and $0.00 for the other two.
- The Holdings area has a Buy button and a Sell button, and each one opens its own page.
- If there are no holdings or no transactions, that area says so.
- Opening the detail, Buy, or Sell page of a portfolio that belongs to another user returns 404, the same as one that does not exist.
- If I am not logged in, all three pages redirect me to the login page.

**Not implemented yet**

- Buying and selling. For now both pages only say that they are not available yet.
- Saving and listing holdings and transactions, and calculating Stock Capital and Profit/Loss from them.

## Non-functional Requirements
### NFR01: Deploy the website

**Status:** In progress.

As a visitor, I can open the website in a browser from anywhere, without installing anything. The app runs on a DigitalOcean Debian server, where Nginx receives requests and forwards them to Gunicorn, which runs the Flask app. systemd starts the app on boot and restarts it if it crashes.