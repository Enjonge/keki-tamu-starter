# BUG-02: Order Confirmation Page Displays `KES 0` and Empty Items After Payment

- **Title:** `GET /orders/{reference}` reads from the cleared session cart instead of `order_items`, showing `KES 0` after successful M-Pesa payment
- **Severity:** Medium — The order and payment ARE properly saved in PostgreSQL and visible to Mama Keki in `/admin/orders`, so no order data or payment is lost.
- **Priority:** P1 (High) — **Severity and Priority differ here:** although backend data integrity is intact (Medium severity), customers immediately see `KES 0` and no items right after paying, causing panic and urgent support calls (P1 priority).
- **Environment:**
  - App version: `keki-tamu` `v1.0` (`app/src/keki_tamu/app.py`, lines 160–170)
  - Runtime: Docker (`keki-tamu-app-1`, FastAPI + PostgreSQL 16) behind `nginx:1.27-alpine`
- **Steps to reproduce:**
  1. Add any cake to the cart (`POST /cart/add` with `cake_id=1&quantity=1`).
  2. Complete checkout (`POST /checkout` with valid name, phone `0712345678`, and tomorrow's date) to get an order reference (e.g., `KT-XXXXXX`).
  3. Pay using a valid 4-digit M-Pesa PIN (`POST /orders/KT-XXXXXX/pay` with `pin=1234`) and follow the `303` redirect to `GET /orders/KT-XXXXXX`.
- **Expected:** The confirmation page queries `order_items` for that `order_id` and displays the purchased cake(s), quantities, and paid total (`KES 2,800`).
- **Actual:** `pay()` clears `request.session["cart"] = {}` before redirecting, and `confirmation()` calls `cart_lines(request)` on that empty session cart—rendering an empty item list and `Total: KES 0` on the confirmation receipt.
- **Evidence:**
  - Code inspection (`app/src/keki_tamu/app.py`):
    ```python
    # In pay():
    request.session["cart"] = {}
    return RedirectResponse(f"/orders/{reference}", status_code=303)

    # In confirmation():
    @app.get("/orders/{reference}")
    def confirmation(request: Request, reference: str):
        order = load_order(reference)
        lines, total = cart_lines(request)  # <-- Always empty after pay()!
        return render(request, "order.html", order=order, lines=lines, total=total)
    ```
