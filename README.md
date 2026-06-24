# 🍽️ Restaurant Management System

A complete desktop application for managing a restaurant's daily operations —
employees, menu, customers, orders, billing, offers, loyalty rewards and
notifications. Built with **Python + Tkinter** (the GUI ships with Python, so
it runs on any machine with Python installed) and stores everything in plain
**JSON files** — no database server to set up.

---

## 📸 Screenshots

### 🔐 Login
![Login screen](screenshots/login.png)

### 👑 Admin — Overview
![Admin overview](screenshots/admin-overview.png)

### 🍴 Admin — Menu management
![Admin meals](screenshots/admin-meals.png)

### 📊 Admin — Reports
![Admin reports](screenshots/admin-reports.png)

### 🧑 Employee — Customers
![Employee customers](screenshots/employee-customers.png)

### 💳 Employee — Billing
![Employee billing](screenshots/employee-billing.png)

---

## 1. How to run

**Requirements:** Python 3.8 or newer. Tkinter is included with the standard
Python installer on Windows and macOS. (On Linux: `sudo apt install python3-tk`.)

```bash
# from inside this folder
python main.py
```

On Windows you can also just double-click **`run.bat`**.

A `data/` folder is created automatically on first launch and is filled with a
few sample meals and customers so you can try everything immediately.

### Default accounts (created on first run)

| Role          | Username | Password   |
|---------------|----------|------------|
| Administrator | `admin`  | `admin123` |
| Employee      | `waiter` | `waiter123`|

> Customers do **not** have accounts and cannot log in — this is required by the
> specification (see the OOP notes below).

---

## 2. What each role can do

### 👑 Administrator (module 1)
- **Employees** — add, edit, delete, list and search staff.
- **Meals** — full menu management (add / edit / delete / search).
- **Offers & Programs** — create marketing / loyalty / reward offers. Creating
  an offer automatically **notifies every employee** and is delivered to every
  customer enrolled in the matching program.
- **Reports** — sales, employees and customers queries (revenue, best sellers,
  payroll, top spenders, gifts given…).
- **My Account** — change own profile and login credentials.

### 🧑‍🍳 Employee (module 2)
- **Customers** — add, edit, delete, list, search; **enroll** customers into
  programs; open a full **customer profile** (orders, bills, gifts, offers).
- **Orders** — build a multi-item order for a customer and cancel orders.
- **Billing** — generate a bill for an order (optionally applying an offer
  discount) and take payment.
- **Notifications** — read the messages the system generated for this employee.

### 🙋 Customer (module 3) — a *data* entity, not a login
Everything about a customer is saved on their profile: enrolled programs,
every order and payment, every gift earned, and every offer received.

---

## 3. Project structure

```
restaurant_management_system/
├── main.py          # entry point + window/navigation controller
├── models.py        # the OOP domain model (the class hierarchy)
├── datastore.py     # reads/writes the JSON files (persistence)
├── services.py      # RestaurantSystem: all business rules live here
├── ui_kit.py        # shared theme + reusable widgets (table, form, dashboard)
├── ui_login.py      # login screen
├── ui_admin.py      # admin dashboard (module 1)
├── ui_employee.py   # employee dashboard (module 2)
├── run.bat / run.sh # convenience launchers
└── data/            # created at runtime: users/customers/meals/orders/...json
```

The code is layered: **GUI → services → datastore**. The GUI never touches the
files directly; it only calls `RestaurantSystem`, which keeps the model objects
in memory and persists every change.

---

## 4. OOP design (the part to explain in the defense)

```
Person                         # shared identity: id, name, phone, email
│                              #   update_info() can change anything EXCEPT id
├── User(Person)              # adds username/password + login()/logout()
│   ├── Admin(User)
│   └── Employee(User)        # adds position, salary
└── Customer(Person)          # NO login — shares Person's fields only
```

**Why is `Customer` *not* a `User`?**
Requirement 4a says *"all users can log in and log out **except customer**."*
Instead of giving `Customer` a login method and then disabling it (which would
be a misleading design), login behaviour is defined on `User`, and `Customer`
simply inherits from `Person` and therefore **has no way to log in at all**.
The shared attributes (id, name, phone, email) live one level up in `Person`,
so there is no duplication. Authentication only ever searches the list of
`User` objects, so a customer can never authenticate.

**Why does `update_info()` live on `Person`?**
Requirement 4b says users may update everything *except their ID*. `id` is set
once in the constructor and no `update_*` method ever reassigns it.

**Serialization.** Every model implements `to_dict()` / `from_dict()`. Those
dictionaries are exactly what gets written to / read from the JSON files, which
keeps the persistence layer completely generic.

---

## 5. Requirement → code map

| # | Requirement | Where it is implemented |
|---|-------------|--------------------------|
| 1a | Admin has credentials & can change them | `User.change_credentials`, `services.change_credentials`, *My Account* screen |
| 1b | Manage employees (CRUD + search) | `services.add/update/delete/list/search_employees`, `ui_admin` → Employees |
| 1c | Manage meals (CRUD + search) | `services.*_meal(s)`, `ui_admin` → Meals |
| 1d | Reports / queries | `services.report_sales/report_employees/report_customers`, `ui_admin` → Reports |
| 1e | Offers, marketing, loyalty, rewards | `services.add_offer`, `Offer` model, `ui_admin` → Offers |
| 2a | Manage customers (CRUD + search) | `services.*_customer(s)`, `ui_employee` → Customers |
| 2b | Make / cancel orders | `services.create_order / cancel_order`, `CreateOrderDialog` |
| 2c | Manage billing | `services.create_bill / pay_bill`, `ui_employee` → Billing |
| 2d | Notification when an offer is added | `services.add_offer` notifies every employee |
| 2e | Gift to customer when payments reach a range | `services.pay_bill` checks `GIFT_TIERS` |
| 3a | Customer registers in programs | `services.enroll_customer`, `Customer.enroll` |
| 3b | Payments & orders saved to profile | `Customer.order_ids` / `bill_ids`, updated in `create_order` / `pay_bill` |
| 3c | Gifts & offers saved to profile | `Customer.gifts` / `received_offer_ids` |
| 4a | Everyone logs in except customers | `Customer` is not a `User`; `authenticate` only searches users |
| 4b | Update info except ID | `Person.update_info` never touches `id` |

---

## 6. Loyalty & rewards logic

- **Loyalty points:** customers earn **1 point per 10 EGP** actually paid.
- **Gift tiers** (awarded once, when cumulative spending crosses the threshold):

  | Total spent | Gift unlocked |
  |-------------|----------------|
  | 500 EGP  | Free Dessert |
  | 1000 EGP | Free Main Course Voucher |
  | 2000 EGP | VIP 15% Discount Card |
  | 5000 EGP | Free Dinner for Two |

  When a payment pushes a customer past a tier, the gift is stored on their
  profile **and** a notification is generated for them (requirement 2e / 3c).

- **Offers** carry a percentage discount and a program type. Applying an offer
  while billing reduces the bill total accordingly.

---

## 7. Data storage

All data lives in human-readable JSON inside the `data/` folder, one file per
collection (`users.json`, `customers.json`, `meals.json`, `orders.json`,
`bills.json`, `offers.json`, `notifications.json`). Writes are **atomic** (write
to a temp file, then replace) so the data can never be corrupted by a crash
mid-save. Delete the `data/` folder to reset the system to a fresh state.

---

## 8. License

This project is released under the **MIT License** — see the [LICENSE](LICENSE)
file for details. You are free to use, modify and share it.
