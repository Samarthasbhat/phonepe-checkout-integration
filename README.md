# PhonePe Checkout Integration (learning project)

A small Python project to learn how a merchant backend integrates with
**PhonePe Payment Gateway – Standard Checkout**: authorisation, payment
creation, webhooks, status checks and refunds.

> **Status: work in progress.** This is a personal learning project, not
> production code and not affiliated with PhonePe. See
> [Current status](#current-status) for exactly what works today.

## Important: real sandbox vs. mock

- `app/` is the merchant-side integration code (FastAPI + `requests`).
- `mock_phonepe/` is a **SIMULATION** of PhonePe's API that I wrote from the
  public docs so I can develop and test locally. It is **not** PhonePe, and its
  behaviour is simplified. Where it makes an assumption, it is flagged in the
  code.
- The code switches between the two using environment variables only. By
  default it talks to the local mock.
- **Tested against the real PhonePe sandbox: not yet.**
  <!-- Update this line only after you have actually run against the sandbox. -->

## Current status

- [x] FastAPI app with `/health`
- [x] Settings loaded from environment variables (`app/config.py`)
- [x] Authorisation token client with in-memory caching and refresh before
      expiry (`app/phonepe_client.py`)
- [x] Mock server: token endpoint (form-encoded, as in PhonePe's docs) and a
      create-payment endpoint
- [x] Create payment from the client and an order route (tested against the mock)
- [ ] Order state handling (pending / success / failed) and amount validation
- [ ] Webhook receiver
- [ ] Order status check as a fallback
- [ ] Refund and refund status
- [ ] Automated tests
- [ ] Run against the real PhonePe sandbox

## Project structure

```
app/
  main.py             FastAPI app
  config.py           loads settings from .env
  phonepe_client.py   PhonePe API wrapper (token caching so far)
mock_phonepe/
  server.py           simulated PhonePe API (NOT the real thing)
.env.example          environment variable template
requirements.txt
```

## Setup

Requires Python 3.13 (3.15 may lack prebuilt packages for some dependencies).

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Run

Start the mock server (terminal 1):

```bash
python -m uvicorn mock_phonepe.server:app --port 9000
```

Start the app (terminal 2):

```bash
python -m uvicorn app.main:app --reload
```

Check it: <http://127.0.0.1:8000/health> should return `{"status":"healthy"}`.

Check the token client against the mock:

```bash
python -c "from app.phonepe_client import PhonePeClient; print(PhonePeClient().get_token())"
```

## Using the real sandbox

Copy `.env.example` to `.env` and fill in the Client ID, Client Secret and
client version from the PhonePe Business Dashboard (Test Mode on, Developer
Settings). Never commit `.env`. Leave the variables unset to use the mock.

## Design notes

- **Token caching:** the token is reused until shortly before it expires,
  instead of calling the auth endpoint for every payment.
- **Form encoding:** PhonePe's token endpoint expects
  `application/x-www-form-urlencoded`, not JSON.
- **Amounts are in paise** (10000 = ₹100).
- **Secrets** are read from the environment and are never logged.

Planned (not built yet): treat the webhook as a trigger and confirm with the
order status API; make webhook handling idempotent; compare the received amount
with the stored order amount.

## References

- PhonePe developer docs: <https://developer.phonepe.com>
