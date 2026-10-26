# Project Explanation

How the Python application works with Salesforce: which file, which library and which function
is responsible for each step.

## User login through Salesforce

The **httpx** library is used during login. It sends HTTP requests to Salesforce.

- File `app/auth.py`, line 6

The **login** function runs when the user clicks "Log in with Salesforce". It redirects the
browser to the Salesforce login page and adds three parameters to the address:

- **client_id** — the identifier of the application;
- **redirect_uri** — the address Salesforce returns the user to after login;
- **scope** — the list of permissions the application asks for.

- File `app/auth.py`, lines 22–38

The **callback** function:

1. Sends the one-time **code** together with the **client_secret** to Salesforce and receives the
   **access token** and the org address **instance_url**.
   - File `app/auth.py`, lines 57–70
2. Requests the user's name with the received token through **httpx.get**.
   - File `app/auth.py`, lines 72–77
3. Saves the token on the server through **token_store.save**. Only the session number is written
   to the browser cookie.
   - File `app/auth.py`, lines 79–81

## Token storage

Tokens are stored in `token_store.py`. It is a dict where the key is the session number and the
value is the access token, the org address and the expiry time (12 hours).

The **save** function creates a random session number, stores the token under it and returns the
number. This number is written to the user's cookie.

- File `app/token_store.py`, lines 15–23

The **get** function finds the token by its number. The **delete** function removes it on logout.

- File `app/token_store.py`, lines 26–34

When the server restarts, the dict is cleared, so the user has to log in again.

## Getting the token on every page

The **require_tokens** function finds the token of the user who opened the page.

- File `app/main.py`, lines 57–65

When the user opens a page, the browser sends the session number from the cookie. The
**find_tokens** function uses this number to find the token in **token_store**.

If the token is found, **require_tokens** returns it.

If there is no token, the function raises the **LoginRequired** error. The
**handle_login_required** function catches the error and redirects the user to the login page.

- File `app/main.py`, lines 34–44

## The simple-salesforce library

- File `app/salesforce.py`, line 5

The **get_client** function creates the client. `Salesforce()` creates an object of this class:

- **instance_url** — the org address where requests are sent;
- **session_id** — the access token of the specific user, received at login. Because of this,
  every request to Salesforce returns only what this user has access to.

- File `app/salesforce.py`, lines 46–47

The **get_client** function is called in three places:

- On the objects list page — file `app/main.py`, lines 81–82
- On the object records page — file `app/main.py`, line 111
- When switching record pages with the Next and Previous buttons — file `app/main.py`, line 137

## Objects list

The **list_sobjects** function gets the list of objects available to the user. It calls the
client method **describe()**, which sends the request `GET /services/data/v59.0/sobjects` and
returns all objects the user can see (the equivalent of `Schema.getGlobalDescribe()` in Apex).

- File `app/salesforce.py`, lines 63–70

## Object fields and records

The **get_records** function runs when the user opens an object. It requests the object
description with `getattr(client, sobject_name).describe()`. The request
`GET /services/data/v59.0/sobjects/Account/describe` returns the fields visible to the user (the
equivalent of `Schema.SObjectType.Account.getDescribe()` in Apex).

- File `app/salesforce.py`, lines 135–156

Records come from the Apex class **RecordViewerController**, 25 per page. The **fetch_page**
function calls this class with the client method **apexecute()**. It sends the request
`GET /services/apexrest/recordViewer/records` with the object name, fields, sort field, number of
the first record and page size.

- File `app/salesforce.py`, lines 122–132

The Apex class opens a **pagination cursor** with `Database.getPaginationCursor` in `USER_MODE`.
The **getNumRecords()** method returns the total number of records, and the **fetchPage()**
method returns the records of the requested page. The cursor allows paging through up to 100,000
records, while SOQL `OFFSET` is limited to 2,000.

- File `force-app/main/default/classes/RecordViewerController.cls`, lines 12–31

## Login link for the LWC

**recordViewer** is an LWC embedded with Lightning Out 2.0.

The **get_frontdoor_url** function sends the token to `/services/oauth2/singleaccess` through
**httpx.post** and receives a one-time login link.

- File `app/salesforce.py`, lines 166–172

## Salesforce errors

The simple-salesforce library reports errors through its exception classes:

- File `app/main.py`, lines 9–13

- **SalesforceExpiredSession** — the token has expired; the user is redirected to login.
- **SalesforceResourceNotFound** — the object was not found; a 404 error is returned.
- **SalesforceError** — any other Salesforce error; the error text is returned.

Errors are handled in functions with the `@app.exception_handler` decorator.

- File `app/main.py`, lines 47–54
