# Keki Tamu — Manual API Checks (Postman)

Executed manually using Postman against the live Keki Tamu server (`http://34.35.72.55`) on **2026-12-11**.

| # | Request | Expected Status & Response | Actual Status & Response | Pass/Fail |
| :--- | :--- | :--- | :--- | :--- |
| **1** | `GET /health` | `200 OK` with JSON body `{"status": "ok", "database": "ok"}`. | Returned `200 OK` with JSON body `{"status": "ok", "database": "ok"}`. | **Pass** |
| **2** | `GET /` | `200 OK`; response body contains the cake catalogue with names and prices in KES. | Returned `200 OK`; response body listed all cakes with prices (e.g., *Birthday Rainbow*, `KES 5,600`). | **Pass** |
| **3** | `POST /cart/add` (`cake_id=1`, `quantity=2`) | `200 OK` (after redirect to `/cart`); session cart stores 2 cakes (`KES 5,600`). | Returned `200 OK`; cart updated to 2 items totaling `KES 5,600` and stored session cookie. | **Pass** |
| **4** | `POST /checkout` (Negative: `customer_name=""`, `phone="123"`, `delivery_date="2020-01-01"`) | `422 Unprocessable Entity` with clear validation error messages (no `500` server crash). | Returned `422 Unprocessable Entity` with validation errors for empty name, invalid phone, and past date. | **Pass** |
| **5** | `POST /checkout` (API -> DB check: `customer_name="Postman QA"`, `phone="0712345678"`, `delivery_date="2026-12-20"`) | `200 OK` (redirects to `/orders/{ref}/pay`) and inserts matching order row into PostgreSQL `orders` table. | Returned `200 OK` (order `KT-6B9001`). Verified in Postgres (`SELECT ... FROM orders`): `id=31 \| KT-6B9001 \| Postman QA \| 0712345678 \| 2026-12-20 \| 5600 \| pending`. | **Pass** |
| **6** | `GET /admin/orders` (Basic Auth: `mamakeki`) | `200 OK`; response body displays order `KT-6B9001` (`Postman QA`) in Mama Keki's order book. | Returned `200 OK`; response body displayed Mama Keki's order book with `KT-6B9001` (`Postman QA`). | **Pass** |

## Database Verification Query (Check #5)
```sql
SELECT id, reference, customer_name, phone, delivery_date, total_kes, status
FROM orders
ORDER BY id DESC LIMIT 3;
```
Output:
```text
 id | reference | customer_name |   phone    | delivery_date | total_kes | status  
----+-----------+---------------+------------+---------------+-----------+---------
 31 | KT-6B9001 | Postman QA    | 0712345678 | 2026-12-20    |      5600 | pending
```
