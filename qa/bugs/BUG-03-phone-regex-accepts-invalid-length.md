# BUG-03: Safaricom Phone Validation Accepts Incomplete or Overly Long Numbers

- **Title:** `mpesa.is_valid_phone()` uses `^(07|01|2547|2541)\d+` without length bounds, accepting invalid phone numbers like `071`
- **Severity:** Medium — Orders can be placed with unreachable phone numbers (e.g., 3 digits or 25 digits), preventing Mama Keki from contacting the customer for delivery.
- **Priority:** P2 (Normal) — Most real customers enter standard 10-digit (`07...`) or 12-digit (`2547...`) numbers naturally, so this can be scheduled in the next routine fix release.
- **Environment:**
  - App version: `keki-tamu` `v1.0` (`app/src/keki_tamu/mpesa.py`, lines 9–17)
  - Runtime: Docker (`keki-tamu-app-1`) behind `nginx:1.27-alpine`
- **Steps to reproduce:**
  1. Add a cake to the cart (`POST /cart/add` with `cake_id=1&quantity=1`).
  2. Submit checkout with a 3-digit phone number (`phone=071`):
     ```bash
     curl -i -s -c /tmp/keki_bug3.txt -b /tmp/keki_bug3.txt -X POST http://localhost/cart/add -d "cake_id=1&quantity=1" > /dev/null
     curl -i -s -c /tmp/keki_bug3.txt -b /tmp/keki_bug3.txt -X POST http://localhost/checkout -d "customer_name=Test&phone=071&delivery_date=2026-12-20"
     ```
- **Expected:** Server rejects `071` with `HTTP 422` because valid Kenyan mobile numbers require exact length (`07XXXXXXXX` / `01XXXXXXXX` = 10 digits, or `2547XXXXXXXX` / `2541XXXXXXXX` = 12 digits).
- **Actual:** Server accepts `071` and responds with `HTTP 303 See Other` redirecting to `/orders/<reference>/pay`.
- **Evidence:**
  - Code location (`app/src/keki_tamu/mpesa.py`):
    ```python
    PHONE_PATTERN = re.compile(r"^(07|01|2547|2541)\d+")
    ```
    Using `\d+` matches 1 or more trailing digits with no upper or lower bound (`\d{8}$`).
