# Example website: 12306 railway travel

A railway ticketing app: search trains, manage travelers, book journeys, pay for tickets. This is a compact summary of an ARC-Bench style requirements spec. It is here so we can see what competition specs look like. Do not tune the agent to it.

> The source paste was cut off at 50,000 characters, partway through **REQ-3.1.2**. Everything after that (the rest of train search, booking, passengers, orders, payment) is missing.

## Global rules

- **Clock:** Asia/Shanghai. Client, server and evaluator all start at `2026-07-21T00:00:00+08:00` and advance together in real time.
- **Accessibility contract** (repeated in many requirements):
  - Actions are `button`s, navigation targets are `link`s.
  - Choice controls are `combobox`, `radio` or `checkbox`, as declared.
  - Selected tabs expose a selected state.
  - Form fields have associated labels and keep the placeholders from the spec.
  - Lists show only current results.
- **Train numbers** in results must be separately identifiable visible text. Filters and sorting change only the current search view, not the stored services.
- **Test isolation:** every scenario sets up its own preconditions through the UI. Tests never depend on earlier tests.
- **Initial seed:** only verified accounts and historical completed orders. Duplicate accounts, extra passengers and current orders are created through the UI inside each scenario.
- **Seeded account holder:** shows up automatically as a frequent passenger that cannot be deleted (nationality China, ID type Foreign passport).

## Seeded accounts

| Username | Email | Mobile | Passport/ID | Password |
|---|---|---|---|---|
| registered_user | registered_user@example.com | 13800000010 | P20260010 | Password123! |
| reset_user | reset_user@example.com | | P20260011 | Password123! |
| reset_mismatch_user | reset_mismatch_user@example.com | | P20260012 | Password123! |

Travel guide seed: `{"quick_questions": ["How to book tickets online?"]}`

Stations: Shanghai, Beijing, Yancheng, Lhasa, plus Shanghai Hongqiao and Beijing South.

## Reference images

`IMG-HOMEPAGE`, `IMG-REGISTER`, `IMG-LOGIN`, `IMG-FORGOT-PASSWORD`, `IMG-RULE` (terms), `IMG-POLICY` (privacy), `IMG-LOCATION-SELECTOR-LIST`, `IMG-LOCATION-SELECTOR-FORM`, `IMG-DATE-SELECTOR`. Assets: `assets/logo.png`, `assets/banner1.jpg` to `banner3.jpg`.

## Requirements

### REQ-1 Public entry

**1.1 Homepage**
- Header: 12306 logo on the left. Links on the right: `Login`, `Register`, `My 12306`.
- Navigation links: `Home`, `Booking`, `Travel guide`.
- Region `Home banners`: starts on Banner 1. The `Next banner` button goes to Banner 2, then Banner 3. The images carry those names.
- Region `Ticket search`: textboxes `From` and `To` (with their placeholders), `Date`, and an enabled `Search` button.
- Region `Quick Guide`: links "How to book tickets online?" and "More".

### REQ-2 Account access

**2.1 Registration** (opened from the header `Register` link)
- Fields:
  - `Nationality` combobox, default "Please select" (scenarios pick "China")
  - Textboxes `Name`, `Passport number`, `Username`, `Email address`
  - Dates `Passport expiration date`, `Date of birth`
  - Radio group `Gender` (Male / Female)
  - `Password`, `Confirm Password`
  - Checkbox "I have read and agree to abide by Terms of Service and Privacy Policy of 12306.cn."
  - `Register` button
- Success: the account is saved, "Registration successful." is shown, and the new credentials can log in after a reload.
- Errors (the form stays, no account is created):

| Condition | Message |
|---|---|
| Any required field empty (an empty Confirm Password counts) | Please fill in all required fields. |
| Passport already used | Passport number already exists. |
| Username already used | Username already exists. |
| Password ≠ Confirm Password | Passwords do not match. |
| Bad email format | Invalid email address format. |
| Agreement not checked | Please agree to the Terms of Service and Privacy Policy. |

- The duplicate scenarios first register the original account through the UI (passport P20260002, username `username_taken`), then try again with the same value.

**2.2 Login** (opened from the header `Login` link)
- Fields: textbox with placeholder "Email/Username/Mobile number", password field with placeholder "Password", `LOGIN` button.
- Any of username, email or mobile works.
- Success: a status message containing "Login successful". The session survives a reload. The `Sign Out` link appears.
- Errors:

| Condition | Message |
|---|---|
| Account or password empty (either one alone is enough) | Please enter your username/email/phone number and password. |
| Account does not exist | User not found. |
| Wrong password | Incorrect password. |

- The link "No account yet? Register now." opens the registration page. Opening it does not create an account.
- Visiting the login page does not log anyone in.

**2.3 Sign out**
- After login, `Sign Out` replaces `Register` in the header.
- Clicking it clears the stored session and shows "Logout successful.".
- `Login` and `Register` come back and stay after a reload.

**2.4 Password recovery** (`Forgot password?` link on the login page, two steps)
1. Fill `Email:` and `ID number:`, then click `submit`.
   - Either field empty: "Please enter your email and ID number."
   - Email and ID belong to different accounts: "Email address and ID number do not match."
   - In both cases `New password:` stays hidden.
2. Fill `New password:` and `Confirm new password:`, then click the same `submit` button.
   - Values match: the new password is saved and a success message is shown.
   - Values differ: "Passwords do not match." The old password still works.

**2.5 Agreements**
- The registration page has exactly one `Terms of Service` link and exactly one `Privacy Policy` link.
- Each opens a page with a matching heading.
- Opening them does not submit the registration form.

### REQ-3 Train search (partial, the paste ends here)

**3.1 Locations and date**
- The homepage has exactly one `From` textbox, one `To` textbox, one `Date` input and one enabled `Search` button.
- Station search in `From`/`To`:
  - Typing pinyin or Chinese (`shang`, `上海`) shows a list headed "Top destinations" with exactly one button, `Shanghai (上海)`. Picking it fills "Shanghai".
  - Focusing the field opens tabs `Popular`, `ABCDE`, `FGHIJ`, `KLMNO`, `PQRST`, `UVWXYZ`. The `ABCDE` tab contains exactly one button, `Beijing (北京)`. Picking it fills "Beijing".
- Date picker:
  - Each button is named with its full `YYYY-MM-DD` date.
  - Valid range is 2026-07-21 to 2026-08-04, both ends included.
  - Submitting 2026-07-20 shows "Please choose a departure date from 2026-07-21 through 2026-08-04."
  - The date check runs before the empty-location checks.

## What this spec tells us about the format

- **Role-annotated names** like `"Login"(role=link)` map directly to Playwright `getByRole`. The agent has to keep exact names, roles and placeholders.
- **Heavy repetition.** Each FOLDER requirement's "shared source contract" is copied into every child ATOMIC requirement. A large share of the input tokens is duplicate text, so removing duplicates before prompting is an obvious cost lever.
- **Exact error strings, punctuation included** ("Passwords do not match."). Tests match them literally.
- **Seed prerequisites come as inline JSON** inside each scenario's "Given". The agent must collect them into one seed set and turn them into database rows.
- **Clock-dependent rules** (date ranges tied to a fixed start time). The generated app needs to respect the injected start time and timezone.
