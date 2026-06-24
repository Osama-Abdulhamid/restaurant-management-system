"""
services.py
===========
RestaurantSystem -- the single facade the GUI talks to. It owns all the data in
memory (as model objects), persists every change through the DataStore, and
implements every business rule from the specification.

Requirement map
---------------
Admin (1)
  a  change_credentials / update_user_info
  b  add_employee / delete_employee / update_employee / list_employees / search_employees
  c  add_meal / delete_meal / update_meal / list_meals / search_meals
  d  report_employees / report_customers / report_sales / top_customers
  e  add_offer  (creates marketing / loyalty / reward offers)
Employee (2)
  a  add_customer / delete_customer / update_customer / list_customers / search_customers
  b  create_order / cancel_order
  c  create_bill / pay_bill
  d  add_offer notifies every employee                     ("offer added")
  e  pay_bill awards a gift + notifies the customer when    ("payments reach a range")
     total spending crosses a tier
Customer (3)
  a  enroll_customer
  b  order_ids / bill_ids saved on the Customer profile
  c  gifts / received_offer_ids saved on the Customer profile
User (4)
  a  authenticate() only searches USERS, so customers can never log in
  b  every update_* method leaves the ID untouched
"""

from __future__ import annotations

from datastore import DataStore
from models import (
    Admin, Bill, Customer, Employee, Meal, Notification, Offer, Order,
    OrderItem, User, now_iso, user_from_dict,
)


class RestaurantSystem:
    # Spend tiers -> gift. When a customer's cumulative paid total crosses a
    # threshold, the gift on that row is awarded once (requirement 2e / 3c).
    GIFT_TIERS = [
        (500.0,  "Free Dessert"),
        (1000.0, "Free Main Course Voucher"),
        (2000.0, "VIP 15% Discount Card"),
        (5000.0, "Free Dinner for Two"),
    ]
    # 1 loyalty point for every this-many EGP paid.
    EGP_PER_POINT = 10.0

    def __init__(self, data_dir: str = "data", seed: bool = True):
        self._store = DataStore(data_dir)
        self.current_user: User | None = None

        # in-memory object lists
        self.users: list[User] = [user_from_dict(d) for d in self._store.load("users")]
        self.customers: list[Customer] = [Customer.from_dict(d) for d in self._store.load("customers")]
        self.meals: list[Meal] = [Meal.from_dict(d) for d in self._store.load("meals")]
        self.orders: list[Order] = [Order.from_dict(d) for d in self._store.load("orders")]
        self.bills: list[Bill] = [Bill.from_dict(d) for d in self._store.load("bills")]
        self.offers: list[Offer] = [Offer.from_dict(d) for d in self._store.load("offers")]
        self.notifications: list[Notification] = [Notification.from_dict(d) for d in self._store.load("notifications")]

        if seed:
            self._seed_if_empty()

    # ===================================================================== #
    # persistence helpers
    # ===================================================================== #
    def _persist_users(self):         self._store.save("users", [u.to_dict() for u in self.users])
    def _persist_customers(self):     self._store.save("customers", [c.to_dict() for c in self.customers])
    def _persist_meals(self):         self._store.save("meals", [m.to_dict() for m in self.meals])
    def _persist_orders(self):        self._store.save("orders", [o.to_dict() for o in self.orders])
    def _persist_bills(self):         self._store.save("bills", [b.to_dict() for b in self.bills])
    def _persist_offers(self):        self._store.save("offers", [o.to_dict() for o in self.offers])
    def _persist_notifications(self): self._store.save("notifications", [n.to_dict() for n in self.notifications])

    # ===================================================================== #
    # first-run seed data (so the app is demonstrable immediately)
    # ===================================================================== #
    def _seed_if_empty(self):
        changed = False
        if not self.users:
            self.users.append(Admin(name="System Administrator",
                                    username="admin", password="admin123",
                                    email="admin@restaurant.local"))
            self.users.append(Employee(name="Sara Hany", username="waiter",
                                       password="waiter123", position="Waiter",
                                       salary=6000, phone="01000000001"))
            self._persist_users()
            changed = True

        if not self.meals:
            samples = [
                ("Margherita Pizza", 120, "Main", "Tomato, mozzarella, basil"),
                ("Grilled Chicken",  150, "Main", "With rice and salad"),
                ("Beef Burger",      110, "Main", "200g beef, cheddar, fries"),
                ("Caesar Salad",      75, "Starter", "Romaine, parmesan, croutons"),
                ("Lentil Soup",       45, "Starter", "Classic Egyptian shorba"),
                ("Molten Lava Cake",  65, "Dessert", "Warm chocolate cake"),
                ("Fresh Orange Juice",35, "Drink",   "Freshly squeezed"),
                ("Mineral Water",     15, "Drink",   "600 ml"),
            ]
            for name, price, cat, desc in samples:
                self.meals.append(Meal(name=name, price=price, category=cat, description=desc))
            self._persist_meals()
            changed = True

        if not self.customers:
            c1 = Customer(name="Ahmed Mostafa", phone="01111111111", email="ahmed@mail.com")
            c1.enroll("loyalty"); c1.enroll("marketing")
            c2 = Customer(name="Mona Adel", phone="01222222222", email="mona@mail.com")
            c2.enroll("reward")
            self.customers.extend([c1, c2])
            self._persist_customers()
            changed = True
        return changed

    # ===================================================================== #
    # AUTHENTICATION  (requirement 4a)
    # ===================================================================== #
    def authenticate(self, username: str, password: str) -> User | None:
        """Try to log a USER in. Customers are not in self.users, so they can
        never authenticate -- that is how 4a is enforced."""
        for u in self.users:
            if u.login(username, password):
                self.current_user = u
                return u
        return None

    def logout(self):
        if self.current_user:
            self.current_user.logout()
        self.current_user = None

    def _username_taken(self, username: str, ignore_id: str | None = None) -> bool:
        return any(u.username == username and u.id != ignore_id for u in self.users)

    # ----- requirement 4b / 1a : update own info & credentials ----------- #
    def update_user_info(self, user: User, name=None, phone=None, email=None) -> None:
        user.update_info(name=name, phone=phone, email=email)   # never touches id
        self._persist_users()

    def change_credentials(self, user: User, username=None, password=None) -> None:
        if username and self._username_taken(username, ignore_id=user.id):
            raise ValueError(f"Username '{username}' is already taken.")
        user.change_credentials(username=username, password=password)
        self._persist_users()

    # ===================================================================== #
    # EMPLOYEE management  (requirement 1b)  -- admin
    # ===================================================================== #
    def list_employees(self) -> list[Employee]:
        return [u for u in self.users if isinstance(u, Employee)]

    def add_employee(self, name, username, password, phone="", email="",
                     position="Waiter", salary=0.0) -> Employee:
        if self._username_taken(username):
            raise ValueError(f"Username '{username}' is already taken.")
        emp = Employee(name=name, username=username, password=password,
                       phone=phone, email=email, position=position, salary=salary)
        self.users.append(emp)
        self._persist_users()
        return emp

    def update_employee(self, emp_id, name=None, phone=None, email=None,
                        position=None, salary=None, username=None, password=None):
        emp = self.get_user(emp_id)
        if not isinstance(emp, Employee):
            raise ValueError("Employee not found.")
        emp.update_info(name=name, phone=phone, email=email)
        if position is not None:
            emp.position = position
        if salary is not None:
            emp.salary = float(salary)
        if username and self._username_taken(username, ignore_id=emp.id):
            raise ValueError(f"Username '{username}' is already taken.")
        emp.change_credentials(username=username, password=password)
        self._persist_users()
        return emp

    def delete_employee(self, emp_id) -> bool:
        emp = self.get_user(emp_id)
        if isinstance(emp, Employee):
            self.users.remove(emp)
            self._persist_users()
            return True
        return False

    def search_employees(self, term: str) -> list[Employee]:
        term = (term or "").lower().strip()
        if not term:
            return self.list_employees()
        return [e for e in self.list_employees()
                if term in e.name.lower() or term in e.username.lower()
                or term in e.position.lower() or term in e.id.lower()]

    # ===================================================================== #
    # MEAL management  (requirement 1c)  -- admin
    # ===================================================================== #
    def add_meal(self, name, price, category="Main", description="", available=True) -> Meal:
        meal = Meal(name=name, price=price, category=category,
                    description=description, available=available)
        self.meals.append(meal)
        self._persist_meals()
        return meal

    def update_meal(self, meal_id, name=None, price=None, category=None,
                    description=None, available=None) -> Meal:
        meal = self.get_meal(meal_id)
        if not meal:
            raise ValueError("Meal not found.")
        if name is not None:        meal.name = name
        if price is not None:       meal.price = float(price)
        if category is not None:    meal.category = category
        if description is not None: meal.description = description
        if available is not None:   meal.available = bool(available)
        self._persist_meals()
        return meal

    def delete_meal(self, meal_id) -> bool:
        meal = self.get_meal(meal_id)
        if meal:
            self.meals.remove(meal)
            self._persist_meals()
            return True
        return False

    def search_meals(self, term: str) -> list[Meal]:
        term = (term or "").lower().strip()
        if not term:
            return list(self.meals)
        return [m for m in self.meals
                if term in m.name.lower() or term in m.category.lower()
                or term in m.id.lower()]

    # ===================================================================== #
    # CUSTOMER management  (requirement 2a)  -- employee
    # ===================================================================== #
    def add_customer(self, name, phone="", email="") -> Customer:
        cust = Customer(name=name, phone=phone, email=email)
        self.customers.append(cust)
        self._persist_customers()
        return cust

    def update_customer(self, cust_id, name=None, phone=None, email=None) -> Customer:
        cust = self.get_customer(cust_id)
        if not cust:
            raise ValueError("Customer not found.")
        cust.update_info(name=name, phone=phone, email=email)   # id untouched
        self._persist_customers()
        return cust

    def delete_customer(self, cust_id) -> bool:
        cust = self.get_customer(cust_id)
        if cust:
            self.customers.remove(cust)
            self._persist_customers()
            return True
        return False

    def search_customers(self, term: str) -> list[Customer]:
        term = (term or "").lower().strip()
        if not term:
            return list(self.customers)
        return [c for c in self.customers
                if term in c.name.lower() or term in c.phone.lower()
                or term in c.email.lower() or term in c.id.lower()]

    # ----- requirement 3a : enroll in programs -------------------------- #
    def enroll_customer(self, cust_id, program: str) -> bool:
        cust = self.get_customer(cust_id)
        if not cust:
            raise ValueError("Customer not found.")
        done = cust.enroll(program)
        if done:
            self._persist_customers()
            self._notify(cust.id, "customer",
                         f"You joined the {program.title()} program.")
        return done

    # ===================================================================== #
    # ORDERS  (requirement 2b)  -- employee
    # ===================================================================== #
    def create_order(self, customer_id, employee_id, items: list[tuple[str, int]]) -> Order:
        """items = list of (meal_id, quantity)."""
        cust = self.get_customer(customer_id)
        if not cust:
            raise ValueError("Customer not found.")
        if not items:
            raise ValueError("An order must contain at least one item.")
        order_items = []
        for meal_id, qty in items:
            meal = self.get_meal(meal_id)
            if not meal:
                raise ValueError(f"Meal {meal_id} not found.")
            if qty <= 0:
                continue
            order_items.append(OrderItem(meal.id, meal.name, meal.price, qty))
        if not order_items:
            raise ValueError("An order must contain at least one item.")
        order = Order(customer_id=customer_id, employee_id=employee_id, items=order_items)
        self.orders.append(order)
        # requirement 3b: save the order reference on the customer profile.
        cust.order_ids.append(order.id)
        self._persist_orders()
        self._persist_customers()
        return order

    def cancel_order(self, order_id) -> bool:
        order = self.get_order(order_id)
        if not order:
            return False
        if order.status == Order.CANCELLED:
            return False
        # If the order already has an unpaid bill, void it too.
        for b in self.bills:
            if b.order_id == order.id and not b.paid:
                self.bills.remove(b)
                cust = self.get_customer(b.customer_id)
                if cust and b.id in cust.bill_ids:
                    cust.bill_ids.remove(b.id)
        order.status = Order.CANCELLED
        self._persist_orders()
        self._persist_bills()
        self._persist_customers()
        return True

    def orders_for_customer(self, customer_id) -> list[Order]:
        return [o for o in self.orders if o.customer_id == customer_id]

    # ===================================================================== #
    # BILLING  (requirement 2c)  -- employee
    # ===================================================================== #
    def create_bill(self, order_id, offer_id: str | None = None) -> Bill:
        order = self.get_order(order_id)
        if not order:
            raise ValueError("Order not found.")
        if order.status == Order.CANCELLED:
            raise ValueError("Cannot bill a cancelled order.")
        if any(b.order_id == order.id for b in self.bills):
            raise ValueError("This order already has a bill.")

        subtotal = order.total
        discount = 0.0
        applied_offer = None
        if offer_id:
            offer = self.get_offer(offer_id)
            if offer and offer.active:
                discount = round(subtotal * offer.discount_percent / 100.0, 2)
                applied_offer = offer

        bill = Bill(order_id=order.id, customer_id=order.customer_id,
                    subtotal=subtotal, discount=discount,
                    offer_id=applied_offer.id if applied_offer else None)
        self.bills.append(bill)

        cust = self.get_customer(order.customer_id)
        if cust:
            cust.bill_ids.append(bill.id)                       # req 3b
            if applied_offer and applied_offer.id not in cust.received_offer_ids:
                cust.received_offer_ids.append(applied_offer.id)  # req 3c
        self._persist_bills()
        self._persist_customers()
        return bill

    def pay_bill(self, bill_id) -> dict:
        """Mark a bill paid, update the customer's spending, award loyalty
        points, and grant any newly-unlocked gift (requirement 2e / 3c).

        Returns a small summary dict the UI can show:
            {"paid": float, "new_gifts": [str], "points_added": int}
        """
        bill = self.get_bill(bill_id)
        if not bill:
            raise ValueError("Bill not found.")
        if bill.paid:
            raise ValueError("Bill is already paid.")
        bill.paid = True
        order = self.get_order(bill.order_id)
        if order and order.status == Order.PENDING:
            order.status = Order.COMPLETED

        new_gifts: list[str] = []
        points_added = 0
        cust = self.get_customer(bill.customer_id)
        if cust:
            cust.total_spent = round(cust.total_spent + bill.total, 2)
            points_added = int(bill.total // self.EGP_PER_POINT)
            cust.loyalty_points += points_added
            # requirement 2e: gift when cumulative payments cross a tier.
            for threshold, gift_name in self.GIFT_TIERS:
                if cust.total_spent >= threshold and threshold not in cust.awarded_tiers:
                    cust.awarded_tiers.append(threshold)
                    cust.gifts.append({                         # req 3c
                        "name": gift_name,
                        "reason": f"Reached {threshold:.0f} EGP in total spending",
                        "date": now_iso(),
                    })
                    new_gifts.append(gift_name)
                    self._notify(cust.id, "customer",
                                 f"Gift unlocked: {gift_name} "
                                 f"(you've spent {cust.total_spent:.0f} EGP).")

        self._persist_bills()
        self._persist_orders()
        self._persist_customers()
        self._persist_notifications()
        return {"paid": bill.total, "new_gifts": new_gifts, "points_added": points_added}

    def unpaid_bills(self) -> list[Bill]:
        return [b for b in self.bills if not b.paid]

    # ===================================================================== #
    # OFFERS & PROGRAMS  (requirement 1e + notifications 2d)  -- admin
    # ===================================================================== #
    def add_offer(self, title, description="", discount_percent=0.0,
                  offer_type=Offer.MARKETING, active=True) -> Offer:
        offer = Offer(title=title, description=description,
                      discount_percent=discount_percent,
                      offer_type=offer_type, active=active)
        self.offers.append(offer)
        self._persist_offers()

        # requirement 2d: notify every employee that an offer was added.
        msg_emp = (f"New {offer.offer_type} offer: '{offer.title}' "
                   f"({offer.discount_percent:.0f}% off).")
        for emp in self.list_employees():
            self._notify(emp.id, "employee", msg_emp, persist=False)

        # tie offers to customer profiles: customers enrolled in the matching
        # program receive the offer (requirement 3c) and get notified.
        for cust in self.customers:
            if offer.offer_type in cust.enrolled_programs:
                if offer.id not in cust.received_offer_ids:
                    cust.received_offer_ids.append(offer.id)
                self._notify(cust.id, "customer",
                             f"New offer for you: '{offer.title}' "
                             f"({offer.discount_percent:.0f}% off).", persist=False)

        self._persist_notifications()
        self._persist_customers()
        return offer

    def toggle_offer(self, offer_id) -> Offer:
        offer = self.get_offer(offer_id)
        if not offer:
            raise ValueError("Offer not found.")
        offer.active = not offer.active
        self._persist_offers()
        return offer

    def active_offers(self) -> list[Offer]:
        return [o for o in self.offers if o.active]

    # ===================================================================== #
    # NOTIFICATIONS  (requirements 2d / 2e)
    # ===================================================================== #
    def _notify(self, recipient_id, recipient_role, message, persist=True):
        n = Notification(recipient_id=recipient_id, recipient_role=recipient_role,
                         message=message)
        self.notifications.append(n)
        if persist:
            self._persist_notifications()
        return n

    def notifications_for(self, recipient_id) -> list[Notification]:
        items = [n for n in self.notifications if n.recipient_id == recipient_id]
        return sorted(items, key=lambda n: n.created_at, reverse=True)

    def unread_count(self, recipient_id) -> int:
        return sum(1 for n in self.notifications
                   if n.recipient_id == recipient_id and not n.read)

    def mark_notification_read(self, notif_id):
        for n in self.notifications:
            if n.id == notif_id:
                n.read = True
        self._persist_notifications()

    def mark_all_read(self, recipient_id):
        for n in self.notifications:
            if n.recipient_id == recipient_id:
                n.read = True
        self._persist_notifications()

    # ===================================================================== #
    # REPORTS  (requirement 1d)  -- admin
    # ===================================================================== #
    def report_employees(self) -> dict:
        emps = self.list_employees()
        per_emp = []
        for e in emps:
            handled = sum(1 for o in self.orders if o.employee_id == e.id)
            per_emp.append({"id": e.id, "name": e.name, "position": e.position,
                            "salary": e.salary, "orders_handled": handled})
        return {
            "total_employees": len(emps),
            "total_payroll": round(sum(e.salary for e in emps), 2),
            "employees": per_emp,
        }

    def report_customers(self) -> dict:
        custs = self.customers
        per_cust = []
        for c in custs:
            per_cust.append({
                "id": c.id, "name": c.name,
                "orders": len(c.order_ids),
                "total_spent": c.total_spent,
                "points": c.loyalty_points,
                "gifts": len(c.gifts),
                "programs": ", ".join(c.enrolled_programs) or "-",
            })
        per_cust.sort(key=lambda r: r["total_spent"], reverse=True)
        return {
            "total_customers": len(custs),
            "enrolled_loyalty": sum(1 for c in custs if "loyalty" in c.enrolled_programs),
            "total_gifts_given": sum(len(c.gifts) for c in custs),
            "customers": per_cust,
        }

    def report_sales(self) -> dict:
        paid = [b for b in self.bills if b.paid]
        revenue = round(sum(b.total for b in paid), 2)
        # best sellers across all (non-cancelled) orders
        counter: dict[str, int] = {}
        for o in self.orders:
            if o.status == Order.CANCELLED:
                continue
            for it in o.items:
                counter[it.meal_name] = counter.get(it.meal_name, 0) + it.quantity
        best = sorted(counter.items(), key=lambda kv: kv[1], reverse=True)[:5]
        active_orders = [o for o in self.orders if o.status != Order.CANCELLED]
        return {
            "total_orders": len(self.orders),
            "active_orders": len(active_orders),
            "cancelled_orders": sum(1 for o in self.orders if o.status == Order.CANCELLED),
            "bills_paid": len(paid),
            "bills_unpaid": sum(1 for b in self.bills if not b.paid),
            "total_revenue": revenue,
            "avg_order_value": round(revenue / len(paid), 2) if paid else 0.0,
            "best_sellers": best,            # list of (meal_name, qty)
        }

    def top_customers(self, limit=5) -> list[Customer]:
        return sorted(self.customers, key=lambda c: c.total_spent, reverse=True)[:limit]

    # ===================================================================== #
    # lookups
    # ===================================================================== #
    def get_user(self, user_id) -> User | None:
        return next((u for u in self.users if u.id == user_id), None)

    def get_customer(self, cust_id) -> Customer | None:
        return next((c for c in self.customers if c.id == cust_id), None)

    def get_meal(self, meal_id) -> Meal | None:
        return next((m for m in self.meals if m.id == meal_id), None)

    def get_order(self, order_id) -> Order | None:
        return next((o for o in self.orders if o.id == order_id), None)

    def get_bill(self, bill_id) -> Bill | None:
        return next((b for b in self.bills if b.id == bill_id), None)

    def get_offer(self, offer_id) -> Offer | None:
        return next((o for o in self.offers if o.id == offer_id), None)

    # convenience display helpers used by the GUI
    def customer_name(self, cust_id) -> str:
        c = self.get_customer(cust_id)
        return c.name if c else "(deleted)"

    def employee_name(self, emp_id) -> str:
        e = self.get_user(emp_id)
        return e.name if e else "(deleted)"
