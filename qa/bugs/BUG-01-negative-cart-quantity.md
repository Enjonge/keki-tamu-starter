# BUG-01: Negative and Zero Quantities Allowed in Shopping Cart

- **Title:** `POST /cart/add` and `POST /cart/update` accept zero and negative quantities, producing negative cart totals
- **Severity:** Critical — A user bypassing the browser's HTML `min="1"` attribute can manipulate the cart total to `KES 0` or a negative amount, creating direct financial/inventory risk.
- **Priority:** P1 (High / Immediate) — High severity and high business impact; input validation on the server must be fixed before accepting live customer orders.
- **Environment:**
  - App version: `keki-tamu` `v1.0` (`app/src/keki_tamu/app.py`, lines 66–80)
  - Runtime: Docker (`keki-tamu-app-1`, Python / FastAPI) behind `nginx:1.27-alpine` on Ubuntu Linux
- **Steps to reproduce:**
  1. Start a fresh HTTP session with cookies enabled (`curl -c cookies.txt -b cookies.txt`).
  2. Send a POST request with a negative quantity directly to `/cart/add`:
     ```bash
     curl -i -s -L -c /tmp/keki_bug1.txt -b /tmp/keki_bug1.txt -X POST http://localhost/cart/add -d "cake_id=1&quantity=-2"
     ```
  3. Inspect the rendered cart HTML on `GET /cart`.
- **Expected:** Server validates `quantity >= 1` (and `<= 10`), rejects `quantity <= 0` with `HTTP 422 Unprocessable Entity`, and never allows negative line items.
- **Actual:** Server returns `HTTP 303` -> `HTTP 200 OK` on `/cart`, stores `quantity = -2` in the session cart, and displays a negative line subtotal (`-KES 5,600`).
- **Evidence:**
  - Code location (`app/src/keki_tamu/app.py`):
    ```python
    @app.post("/cart/add")
    def add_to_cart(request: Request, cake_id: int = Form(), quantity: int = Form(1)):
        cart = get_cart(request)
        cart[str(cake_id)] = cart.get(str(cake_id), 0) + quantity
    ```
  - Test execution (`TC-04`): `POST /cart/add` with `cake_id=1&quantity=-2` returned `HTTP 200` on `/cart` with negative line calculation (`-KES 5,600`).
