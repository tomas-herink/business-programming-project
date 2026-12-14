# Test cases

Automated results below are from `python -m unittest discover -s tests -v`. Manual browser acceptance checks are listed separately.

| Test Case ID | Test Description | Expected Result | Actual Result | Pass/Fail |
|---|---|---|---|---|
| TC-01 | Create a customer account and log in | Account is stored with a hashed password and customer role | Account registration and password hash verified | Pass |
| TC-02 | Submit a valid customer support request | Ticket is stored with an ID, Open status, owner, and timestamps | Ticket created and shown in the customer's history | Pass |
| TC-03 | Submit a request with invalid required fields, email, or numeric name | Form reports validation errors and does not create an invalid ticket | Invalid input rejected; valid accented/punctuated name accepted | Pass |
| TC-04 | Try to view another customer's ticket | Customer cannot view or edit another account's ticket | Other customer's detail and edit routes returned 404 | Pass |
| TC-05 | Customer edits a ticket and submits a changed status | Ticket details update but status remains unchanged | Details saved; customer-supplied status was ignored | Pass |
| TC-06 | Administrator opens dashboard and changes ticket status | Admin can see all tickets and update valid statuses | Admin dashboard showed all tickets and status edit persisted | Pass |
| TC-07 | Customer tries to open admin dashboard | Access is denied | Request returned 403 | Pass |
| TC-08 | Access a customer-only route without logging in | User is redirected to login | Request redirected to login | Pass |
| TC-09 | Submit a POST request without a CSRF token | Request is rejected | Request returned 400 | Pass |
| TC-10 | Run private `create-admin` CLI command | New account receives the admin role | Admin account created by CLI and role verified | Pass |
| TC-11 | Try to access an admin-creation URL on the website | No public or admin web route can create administrator accounts | Admin-creation route returns 404; account creation remains CLI-only | Pass |
| TC-12 | Search/filter tickets in the admin dashboard | Matching ticket/status is returned | Search and status filters returned expected results | Pass |
| TC-13 | Change a ticket from Open to In Progress to Resolved | Each actual transition is recorded with its actor and appears on that ticket's detail page | Initial Open and both admin transitions appeared in order; repeating Resolved added no duplicate | Pass |
| TC-14 | View status history as customer and admin | Admin sees actor names; customer sees timestamps but no actor names | Admin name present for admin; customer timeline shows timestamps without actor labels | Pass |
| TC-15 | Migrate an existing Ticket-only database | Existing tickets remain unassigned; historical events are not invented | Legacy ticket retained unassigned; timeline starts recording on future updates | Pass |
| TC-16 | Inspect application database tables | `Account`, `Ticket`, and `TicketStatusHistory` tables exist | SQLite contained the three expected tables | Pass |
| UAT-01 | Register, create two tickets, and view ticket history | Customer sees their own requests and statuses | Manual browser check not run | Not Run |
| UAT-02 | Sign in as admin, search a request, and change its status | Admin dashboard updates status; customer account can see the new status | Manual browser check not run | Not Run |
| UAT-03 | Sign in as another customer and try the first customer's ticket URL | Other customer's ticket remains inaccessible | Manual browser check not run | Not Run |
| UAT-04 | Open a ticket after several admin status changes | Only that ticket's status timeline shows its changes, actors, and times | Manual browser check not run | Not Run |
