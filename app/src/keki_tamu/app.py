import logging
import os
import secrets
from contextlib import asynccontextmanager
from datetime import date, timedelta
from pathlib import Path

from fastapi import Depends, FastAPI, Form, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

from . import db, mpesa
from .metrics import ORDERS, PAYMENTS, MetricsMiddleware, metrics_response

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("keki_tamu")

HERE = Path(__file__).parent


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.init_database()
    yield


app = FastAPI(title="Keki Tamu", lifespan=lifespan, docs_url=None, redoc_url=None)
app.add_middleware(MetricsMiddleware)
app.add_middleware(SessionMiddleware, secret_key=os.environ["SECRET_KEY"], same_site="lax")
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")

templates = Jinja2Templates(directory=HERE / "templates")
templates.env.filters["kes"] = lambda amount: f"KES {amount:,}"
security = HTTPBasic()


def render(request: Request, name: str, status_code: int = 200, **context):
    context["cart_count"] = sum(get_cart(request).values())
    return templates.TemplateResponse(request, name, context, status_code=status_code)


# ---------------------------------------------------------------- cart

def get_cart(request: Request) -> dict[str, int]:
    return request.session.setdefault("cart", {})


def cart_lines(request: Request) -> tuple[list[dict], int]:
    cart = get_cart(request)
    if not cart:
        return [], 0
    with db.connect() as conn:
        cakes = conn.execute("SELECT * FROM cakes WHERE id = ANY(%s)", ([int(i) for i in cart],)).fetchall()
    lines = [
        {"cake": cake, "quantity": cart[str(cake["id"])], "subtotal": cake["price_kes"] * cart[str(cake["id"])]}
        for cake in cakes
    ]
    return lines, sum(line["subtotal"] for line in lines)


@app.api_route("/", methods=["GET", "HEAD"])
def catalogue(request: Request):
    with db.connect() as conn:
        cakes = conn.execute("SELECT * FROM cakes ORDER BY price_kes").fetchall()
    return render(request, "index.html", cakes=cakes)


@app.post("/cart/add")
def add_to_cart(request: Request, cake_id: int = Form(), quantity: int = Form(1)):
    cart = get_cart(request)
    cart[str(cake_id)] = cart.get(str(cake_id), 0) + quantity
    request.session["cart"] = cart
    return RedirectResponse("/cart", status_code=303)


@app.post("/cart/update")
def update_cart(request: Request, cake_id: int = Form(), quantity: int = Form()):
    cart = get_cart(request)
    cart[str(cake_id)] = quantity
    request.session["cart"] = cart
    return RedirectResponse("/cart", status_code=303)


@app.post("/cart/remove")
def remove_from_cart(request: Request, cake_id: int = Form()):
    cart = get_cart(request)
    cart.pop(str(cake_id), None)
    request.session["cart"] = cart
    return RedirectResponse("/cart", status_code=303)


@app.get("/cart")
def view_cart(request: Request):
    lines, total = cart_lines(request)
    return render(request, "cart.html", lines=lines, total=total)


# ---------------------------------------------------------------- checkout

@app.get("/checkout")
def checkout_form(request: Request):
    lines, total = cart_lines(request)
    if not lines:
        return RedirectResponse("/cart", status_code=303)
    return render(request, "checkout.html", lines=lines, total=total, form={}, errors=[],
                  earliest=date.today() + timedelta(days=1))


@app.post("/checkout")
def place_order(request: Request, customer_name: str = Form(""), phone: str = Form(""),
                delivery_date: str = Form("")):
    lines, total = cart_lines(request)
    if not lines:
        return RedirectResponse("/cart", status_code=303)

    phone = mpesa.normalise_phone(phone)
    errors = []
    if not customer_name.strip():
        errors.append("Please tell us your name.")
    if not mpesa.is_valid_phone(phone):
        errors.append("Please enter a valid Safaricom number, e.g. 0712 345 678.")
    try:
        when = date.fromisoformat(delivery_date)
        if when <= date.today():
            errors.append("Cakes need at least a day — please choose a date from tomorrow.")
    except ValueError:
        errors.append("Please choose a delivery date.")
    if errors:
        form = {"customer_name": customer_name, "phone": phone, "delivery_date": delivery_date}
        return render(request, "checkout.html", status_code=422, lines=lines, total=total, form=form,
                      errors=errors, earliest=date.today() + timedelta(days=1))

    reference = "KT-" + secrets.token_hex(3).upper()
    with db.connect() as conn:
        order = conn.execute(
            """INSERT INTO orders (reference, customer_name, phone, delivery_date, total_kes)
               VALUES (%s, %s, %s, %s, %s) RETURNING id""",
            (reference, customer_name.strip(), phone, when, total),
        ).fetchone()
        conn.cursor().executemany(
            "INSERT INTO order_items (order_id, cake_id, quantity, unit_price_kes) VALUES (%s, %s, %s, %s)",
            [(order["id"], line["cake"]["id"], line["quantity"], line["cake"]["price_kes"]) for line in lines],
        )
    ORDERS.inc()
    log.info("order placed reference=%s total=%s", reference, total)
    return RedirectResponse(f"/orders/{reference}/pay", status_code=303)


def load_order(reference: str) -> dict:
    with db.connect() as conn:
        order = conn.execute("SELECT * FROM orders WHERE reference = %s", (reference,)).fetchone()
        if order is None:
            raise HTTPException(404, "We couldn't find that order.")
        order["paid_kes"] = conn.execute(
            "SELECT coalesce(sum(amount_kes), 0) AS paid FROM payments WHERE order_id = %s", (order["id"],)
        ).fetchone()["paid"]
    return order


@app.get("/orders/{reference}/pay")
def payment_prompt(request: Request, reference: str):
    return render(request, "pay.html", order=load_order(reference), error=None)


@app.post("/orders/{reference}/pay")
def pay(request: Request, reference: str, pin: str = Form("")):
    order = load_order(reference)
    ok, result = mpesa.stk_push(pin)
    if not ok:
        PAYMENTS.labels("failed").inc()
        log.info("payment failed reference=%s reason=%s", reference, result)
        return render(request, "pay.html", status_code=402, order=order, error=result)

    with db.connect() as conn:
        conn.execute(
            "INSERT INTO payments (order_id, receipt, phone, amount_kes) VALUES (%s, %s, %s, %s)",
            (order["id"], result, order["phone"], order["total_kes"]),
        )
        conn.execute("UPDATE orders SET status = 'paid' WHERE id = %s", (order["id"],))
    PAYMENTS.labels("success").inc()
    request.session["cart"] = {}
    log.info("payment received reference=%s receipt=%s", reference, result)
    return RedirectResponse(f"/orders/{reference}", status_code=303)


@app.get("/orders/{reference}")
def confirmation(request: Request, reference: str):
    order = load_order(reference)
    lines, total = cart_lines(request)
    return render(request, "order.html", order=order, lines=lines, total=total)


# ---------------------------------------------------------------- Mama Keki's order book

def require_admin(credentials: HTTPBasicCredentials = Depends(security)) -> None:
    expected = os.environ.get("ADMIN_PASSWORD", "")
    if not (expected and credentials.username == "mamakeki"
            and secrets.compare_digest(credentials.password, expected)):
        raise HTTPException(401, "Wrong username or password.", headers={"WWW-Authenticate": "Basic"})


@app.get("/admin/orders", dependencies=[Depends(require_admin)])
def order_book(request: Request):
    with db.connect() as conn:
        orders = conn.execute(
            """SELECT o.*, coalesce(sum(p.amount_kes), 0) AS paid_kes, count(p.id) AS payment_count
               FROM orders o LEFT JOIN payments p ON p.order_id = o.id
               GROUP BY o.id ORDER BY o.created_at DESC LIMIT 100"""
        ).fetchall()
    return render(request, "admin_orders.html", orders=orders)


# ---------------------------------------------------------------- operations

@app.api_route("/health", methods=["GET", "HEAD"])
def health():
    try:
        with db.connect() as conn:
            conn.execute("SELECT 1")
    except Exception as exc:
        log.error("health check failed: %s", exc)
        return JSONResponse({"status": "error", "database": "unreachable"}, status_code=503)
    return {"status": "ok", "database": "ok"}


@app.get("/metrics", include_in_schema=False)
def metrics():
    return metrics_response()
