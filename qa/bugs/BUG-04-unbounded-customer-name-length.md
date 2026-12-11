# BUG-04: No Maximum Length Validation on `customer_name` at Checkout

- **Title:** `POST /checkout` accepts arbitrarily long `customer_name` strings (500+ characters) without validation
- **Severity:** Low — Does not block checkout or corrupt financial calculations, though excessively long names stretch table columns in Mama Keki's `/admin/orders` view.
- **Priority:** P3 (Low) — Only occurs when a user intentionally submits abnormally long strings; low urgency compared to cart math and confirmation receipt bugs.
- **Environment:**
  - App version: `keki-tamu` `v1.0` (`app/src/keki_tamu/app.py`, lines 103–110)
  - Runtime: Docker (`keki-tamu-app-1`, FastAPI + PostgreSQL 16)
- **Steps to reproduce:**
  1. Add a cake to the cart (`POST /cart/add` with `cake_id=1&quantity=1`).
  2. Submit `POST /checkout` with a 500-character `customer_name` (`"A" * 500`), `phone=0712345678`, and tomorrow's date.
- **Expected:** Server enforces a sensible maximum length (e.g., `len(customer_name.strip()) <= 100`) and returns `HTTP 422` with a clear validation message if exceeded.
- **Actual:** Server accepts the 500-character string (`HTTP 303` -> `HTTP 200 OK` on `/orders/KT-D349AD/pay`) and stores the entire 500-character string in `orders.customer_name`.
- **Evidence:**
  - Test execution (`TC-07`): `POST /checkout` with `"A" * 500` succeeded (`status=200`, `final_url=http://localhost/orders/KT-D349AD/pay`) with zero length check in `place_order()`.
