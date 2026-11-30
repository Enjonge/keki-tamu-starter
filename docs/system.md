# System Architecture & Operations Guide (`keki-tamu`)

Think of our server as a small bakery shop. Customers do not walk straight into the kitchen or open the ingredient fridge themselves. Instead, a front-desk attendant greets them, takes their order to the baker in the back, and brings back the finished cake.

---

## 1. The Journey of a Request (Shop Analogy)

* **Step 1: The Customer Arrives at the Street Address (`34.35.72.55` on Port `80` or `443`)**
  A visitor types our web address into their browser. Google Cloud's network receives the request at our public External IP (`34.35.72.55`) and forwards it straight to our VM's private door (`10.218.0.2`).
* **Step 2: The Front-Desk Attendant Greets Them (`nginx` on Port `80` / `443`)**
  **Nginx** is our shop attendant standing at the front counter. It checks whether the customer wants a static menu photo (which it hands over right away) or a custom order that needs to be made in the kitchen.
* **Step 3: Passing the Order to the Kitchen (`app` on Port `8000`)**
  For dynamic pages or form submissions, Nginx passes the order through an internal kitchen window to our **App** container on port `8000`. Because we closed off port `8000` from the outside street, no customer can sneak directly into the kitchen.
* **Step 4: Checking the Recipe Book & Pantry (`db` on Port `5432`)**
  To prepare the order, the **App** talks to the **Database (`db`)** over Docker's private internal network on port `5432` (PostgreSQL). The database fetches the stored records and hands them back to the App.
* **Step 5: Serving the Customer (`nginx` back to Browser)**
  The **App** finishes building the response and hands it back to **Nginx** on port `8000`. Nginx delivers the final page out the front door (`80`/`443`) to the visitor's screen.

---

## 2. Ports in Use & What Listens on Them

* **Port `22` (TCP) — SSH (`sshd` on the host VM)**
  The private staff backdoor used by you (`ssh keki-tamu`) to log in and manage the server.
* **Port `80` (TCP) — Nginx Container (`0.0.0.0:80 -> 80/tcp`)**
  The main front door for standard web traffic (`HTTP`). Open to the public internet.
* **Port `443` (TCP) — Nginx Container (`0.0.0.0:443 -> 443/tcp`)**
  The secure front door for encrypted web traffic (`HTTPS`). Open to the public internet.
* **Port `8000` (TCP) — App Container (`8000/tcp` internal only)**
  The kitchen counter where our backend code runs. Only Nginx can reach it inside Docker's private network.
* **Port `5432` (TCP) — Database Container (`5432/tcp` internal only)**
  The locked pantry where our data lives. Only the App container can talk to it inside Docker.

---

## 3. Where Logs Live & How to Read Them

Because all three services run inside Docker containers with `unless-stopped` restart policies, Docker collects their logs automatically in one place. Run these commands from `~/ki-tamu-starter`:

* **Nginx Logs (Front-desk visitor log — shows who visited and any `404`/`502` errors)**
  * *Where it lives:* Inside the `nginx` container (`/var/log/nginx/access.log` and `error.log`), routed to Docker's log driver.
  * *Command to read:* `docker compose logs --tail=50 nginx`
* **App Logs (Kitchen log — shows Python/backend errors, crashes, or slow queries)**
  * *Where it lives:* Captured from the `app` container's standard output (`stdout`/`stderr`) by Docker.
  * *Command to read:* `docker compose logs --tail=50 app`
* **Database Logs (Pantry log — shows startup checks, connection errors, or failed SQL queries)**
  * *Where it lives:* Captured from the `db` container's standard output by Docker.
  * *Command to read:* `docker compose logs --tail=50 db`

*(Tip: Add `-f` to any command above, like `docker compose logs -f app`, to watch live logs in real time. Press `Ctrl + C` to stop watching.)*

---

## 4. First Four Commands to Run If the Site Goes Down

If the website stops loading, run these four checks in order from `~/ki-tamu-starter`:

* **1. `docker compose ps`**
  * *Why:* Checks if all three staff members (`nginx`, `app`, `db`) are still standing at their posts (`Up`). If one says `Exited` or `Restarting`, you immediately know which container crashed.
* **2. `docker compose logs --tail=50 app nginx`**
  * *Why:* Reads the last 50 lines from the kitchen (`app`) and front desk (`nginx`) to see the exact error message explaining why they stopped working (for example, a syntax error or a `502 Bad Gateway`).
* **3. `curl -I http://localhost`**
  * *Why:* Tests the front door from inside the shop itself. If `localhost` returns `200 OK`, your containers are healthy and the problem is outside the server (such as DNS, SSL, or Google Cloud's firewall).
* **4. `df -h && free -h`**
  * *Why:* Checks if the shop ran out of storage space (`df -h`) or memory (`free -h`). A full disk or out-of-memory spike is one of the most common reasons a database or app suddenly freezes.

---

## 5. What Happens When the VM Restarts and Gets a New IP

If the VM stops and starts without a reserved static IP, Google Cloud releases the old public IP and assigns a new **External IP** (street address). Inside the shop, `nginx`, `app`, and `db` keep running normally because they listen on internal interfaces rather than a hardcoded public IP, but your laptop's `~/.ssh/config` will hang and time out trying to reach the old address.

* **On your local laptop (update your SSH shortcut and reconnect):**
  ```bash
  sed -i 's/HostName .*/HostName <NEW_EXTERNAL_IP>/' ~/.ssh/config && ssh keki-tamu
  ```
* **Inside the VM (verify the new External/Internal IPs and check if any config still holds the old IP):**
  ```bash
  echo "External IP: \$(curl -s ifconfig.me)" && echo "Internal IP: \$(hostname -I | awk '{print \$1}')" && grep -rn "<OLD_EXTERNAL_IP>" ~/ki-tamu-starter/
  ```
* **In Google Cloud Console:**
  * Update your domain's **DNS A record** (if using a custom domain) to the new External IP.
  * To stop the IP from changing again, go to **VPC network > IP addresses** and promote the External IP from **Ephemeral** to **Static** (and release any unused old static IPs to avoid idle charges).
