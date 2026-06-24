"""
ui_admin.py
===========
The Admin dashboard. Implements module 1 of the spec:

  Overview            -- key metrics at a glance
  Employees   (1b)    -- add / edit / delete / list / search
  Meals       (1c)    -- add / edit / delete / list / search
  Offers      (1e)    -- create marketing / loyalty / reward offers
                         (creating one fires notifications -- req 2d)
  Reports     (1d)    -- employee / customer / sales queries
  My Account  (1a/4b) -- change own info and credentials

Each screen is rebuilt fresh when its nav item is selected, so there are never
stale widgets to worry about.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

import ui_kit as ui
from models import Offer

POSITIONS = ["Waiter", "Cashier", "Chef", "Host", "Manager", "Cleaner", "Barista"]
CATEGORIES = ["Starter", "Main", "Dessert", "Drink", "Side"]


class AdminDashboard(ui.BaseDashboard):
    def __init__(self, master, app, system, user):
        super().__init__(master, app, system, user, brand_subtitle="Admin Panel")
        self.add_nav("overview",  "Overview",            self.build_overview,  "▣")
        self.add_nav("employees", "Employees",           self.build_employees, "👥")
        self.add_nav("meals",     "Meals",               self.build_meals,     "🍴")
        self.add_nav("offers",    "Offers & Programs",   self.build_offers,    "🎁")
        self.add_nav("reports",   "Reports",             self.build_reports,   "📊")
        self.add_nav("account",   "My Account",          self.build_account,   "⚙")
        self.select("overview")

    # ===================================================================== #
    # OVERVIEW
    # ===================================================================== #
    def build_overview(self):
        self.set_title("Overview")
        sales = self.system.report_sales()
        section_top = ui.section_header(
            self.content, f"Welcome, {self.user.name.split()[0]} 👋",
            "Here is how your restaurant is doing.")
        section_top.pack(fill="x", pady=(0, 16))

        grid = tk.Frame(self.content, bg=ui.BG)
        grid.pack(fill="x")
        cards = [
            ("Employees", len(self.system.list_employees()), ui.PRIMARY),
            ("Meals on menu", len(self.system.meals), ui.ACCENT),
            ("Customers", len(self.system.customers), ui.SUCCESS),
            ("Total revenue", ui.money(sales["total_revenue"]), ui.PRIMARY_DARK),
        ]
        for i, (label, value, color) in enumerate(cards):
            c = ui.stat_card(grid, label, value, color)
            c.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 12, 0))
            grid.columnconfigure(i, weight=1)

        # second row: orders / bills summary
        grid2 = tk.Frame(self.content, bg=ui.BG)
        grid2.pack(fill="x", pady=(12, 0))
        cards2 = [
            ("Active orders", sales["active_orders"], ui.PRIMARY),
            ("Cancelled orders", sales["cancelled_orders"], ui.DANGER),
            ("Bills paid", sales["bills_paid"], ui.SUCCESS),
            ("Bills unpaid", sales["bills_unpaid"], ui.ACCENT),
        ]
        for i, (label, value, color) in enumerate(cards2):
            c = ui.stat_card(grid2, label, value, color)
            c.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 12, 0))
            grid2.columnconfigure(i, weight=1)

        # best sellers
        panel = tk.Frame(self.content, bg=ui.SURFACE, highlightbackground=ui.BORDER,
                         highlightthickness=1)
        panel.pack(fill="both", expand=True, pady=(18, 0))
        tk.Label(panel, text="🔥 Best-selling meals", bg=ui.SURFACE, fg=ui.TEXT,
                 font=(ui.FONT, 12, "bold")).pack(anchor="w", padx=18, pady=(14, 6))
        if sales["best_sellers"]:
            for name, qty in sales["best_sellers"]:
                row = tk.Frame(panel, bg=ui.SURFACE)
                row.pack(fill="x", padx=18, pady=3)
                tk.Label(row, text=name, bg=ui.SURFACE, fg=ui.TEXT,
                         font=(ui.FONT, 10)).pack(side="left")
                tk.Label(row, text=f"{qty} sold", bg=ui.SURFACE, fg=ui.ACCENT,
                         font=(ui.FONT, 10, "bold")).pack(side="right")
        else:
            tk.Label(panel, text="No sales recorded yet.", bg=ui.SURFACE,
                     fg=ui.TEXT_MUTED, font=(ui.FONT, 10)).pack(anchor="w",
                                                                padx=18, pady=(0, 12))
        tk.Frame(panel, bg=ui.SURFACE, height=10).pack()

    # ===================================================================== #
    # EMPLOYEES  (1b)
    # ===================================================================== #
    def build_employees(self):
        self.set_title("Employees")
        toolbar = self.make_toolbar(self.content, search_cb=self._emp_search,
                                    action_label="+ Add Employee",
                                    action_cb=self._emp_add)
        toolbar.pack(fill="x", pady=(0, 14))

        self.emp_table = ui.DataTable(self.content, columns=[
            ("id", "ID", 110), ("name", "Name", 150), ("username", "Username", 110),
            ("position", "Position", 110), ("salary", "Salary", 110),
            ("phone", "Phone", 120),
        ], on_double=lambda did: self._emp_edit(did))
        self.emp_table.pack(fill="both", expand=True)

        actions = tk.Frame(self.content, bg=ui.BG)
        actions.pack(fill="x", pady=(12, 0))
        ttk.Button(actions, text="Edit", style="Pill.TButton",
                   command=lambda: self._emp_edit(self.emp_table.selected_id())).pack(side="left")
        ttk.Button(actions, text="Delete", style="Danger.TButton",
                   command=self._emp_delete).pack(side="left", padx=8)
        self._emp_refresh()

    def _emp_rows(self, employees):
        return [(e.id, (e.id, e.name, e.username, e.position,
                        ui.money(e.salary), e.phone or "-")) for e in employees]

    def _emp_refresh(self, term=""):
        emps = self.system.search_employees(term)
        self.emp_table.set_rows(self._emp_rows(emps))

    def _emp_search(self, term):
        self._emp_refresh(term)

    def _emp_add(self):
        dlg = ui.FormDialog(self, "Add Employee", fields=[
            {"key": "name", "label": "Full name", "required": True},
            {"key": "username", "label": "Username", "required": True},
            {"key": "password", "label": "Password", "type": "password", "required": True},
            {"key": "position", "label": "Position", "type": "combo", "options": POSITIONS},
            {"key": "salary", "label": "Salary (EGP)", "type": "number", "default": 0},
            {"key": "phone", "label": "Phone"},
            {"key": "email", "label": "Email"},
        ])
        if not dlg.result:
            return
        d = dlg.result
        try:
            self.system.add_employee(d["name"], d["username"], d["password"],
                                     phone=d["phone"], email=d["email"],
                                     position=d["position"], salary=d["salary"] or 0)
            self._emp_refresh()
        except ValueError as e:
            ui.error(self, str(e))

    def _emp_edit(self, emp_id):
        if not emp_id:
            ui.warn(self, "Select an employee first.")
            return
        emp = self.system.get_user(emp_id)
        if not emp:
            return
        dlg = ui.FormDialog(self, "Edit Employee", fields=[
            {"key": "name", "label": "Full name", "required": True},
            {"key": "username", "label": "Username", "required": True},
            {"key": "password", "label": "New password (blank = keep)", "type": "password"},
            {"key": "position", "label": "Position", "type": "combo", "options": POSITIONS},
            {"key": "salary", "label": "Salary (EGP)", "type": "number"},
            {"key": "phone", "label": "Phone"},
            {"key": "email", "label": "Email"},
        ], initial={"name": emp.name, "username": emp.username,
                    "position": emp.position, "salary": emp.salary,
                    "phone": emp.phone, "email": emp.email})
        if not dlg.result:
            return
        d = dlg.result
        try:
            self.system.update_employee(
                emp_id, name=d["name"], phone=d["phone"], email=d["email"],
                position=d["position"], salary=d["salary"],
                username=d["username"],
                password=(d["password"] or None))
            self._emp_refresh()
        except ValueError as e:
            ui.error(self, str(e))

    def _emp_delete(self):
        emp_id = self.emp_table.selected_id()
        if not emp_id:
            ui.warn(self, "Select an employee first.")
            return
        emp = self.system.get_user(emp_id)
        if ui.confirm(self, f"Delete employee '{emp.name}'? This cannot be undone."):
            self.system.delete_employee(emp_id)
            self._emp_refresh()

    # ===================================================================== #
    # MEALS  (1c)
    # ===================================================================== #
    def build_meals(self):
        self.set_title("Meals")
        toolbar = self.make_toolbar(self.content, search_cb=self._meal_search,
                                    action_label="+ Add Meal",
                                    action_cb=self._meal_add)
        toolbar.pack(fill="x", pady=(0, 14))

        self.meal_table = ui.DataTable(self.content, columns=[
            ("id", "ID", 120), ("name", "Name", 180), ("category", "Category", 110),
            ("price", "Price", 110), ("available", "Available", 100),
            ("desc", "Description", 200),
        ], on_double=lambda did: self._meal_edit(did))
        self.meal_table.pack(fill="both", expand=True)

        actions = tk.Frame(self.content, bg=ui.BG)
        actions.pack(fill="x", pady=(12, 0))
        ttk.Button(actions, text="Edit", style="Pill.TButton",
                   command=lambda: self._meal_edit(self.meal_table.selected_id())).pack(side="left")
        ttk.Button(actions, text="Delete", style="Danger.TButton",
                   command=self._meal_delete).pack(side="left", padx=8)
        self._meal_refresh()

    def _meal_refresh(self, term=""):
        meals = self.system.search_meals(term)
        rows = [(m.id, (m.id, m.name, m.category, ui.money(m.price),
                        "Yes" if m.available else "No",
                        (m.description or "-")[:40])) for m in meals]
        self.meal_table.set_rows(rows)

    def _meal_search(self, term):
        self._meal_refresh(term)

    def _meal_add(self):
        dlg = ui.FormDialog(self, "Add Meal", fields=[
            {"key": "name", "label": "Name", "required": True},
            {"key": "price", "label": "Price (EGP)", "type": "number", "required": True},
            {"key": "category", "label": "Category", "type": "combo", "options": CATEGORIES},
            {"key": "description", "label": "Description", "type": "textarea"},
            {"key": "available", "label": "Available", "type": "check", "default": True},
        ])
        if not dlg.result:
            return
        d = dlg.result
        self.system.add_meal(d["name"], d["price"], category=d["category"],
                             description=d["description"], available=d["available"])
        self._meal_refresh()

    def _meal_edit(self, meal_id):
        if not meal_id:
            ui.warn(self, "Select a meal first.")
            return
        m = self.system.get_meal(meal_id)
        if not m:
            return
        dlg = ui.FormDialog(self, "Edit Meal", fields=[
            {"key": "name", "label": "Name", "required": True},
            {"key": "price", "label": "Price (EGP)", "type": "number", "required": True},
            {"key": "category", "label": "Category", "type": "combo", "options": CATEGORIES},
            {"key": "description", "label": "Description", "type": "textarea"},
            {"key": "available", "label": "Available", "type": "check"},
        ], initial={"name": m.name, "price": m.price, "category": m.category,
                    "description": m.description, "available": m.available})
        if not dlg.result:
            return
        d = dlg.result
        self.system.update_meal(meal_id, name=d["name"], price=d["price"],
                                category=d["category"], description=d["description"],
                                available=d["available"])
        self._meal_refresh()

    def _meal_delete(self):
        meal_id = self.meal_table.selected_id()
        if not meal_id:
            ui.warn(self, "Select a meal first.")
            return
        m = self.system.get_meal(meal_id)
        if ui.confirm(self, f"Delete meal '{m.name}'?"):
            self.system.delete_meal(meal_id)
            self._meal_refresh()

    # ===================================================================== #
    # OFFERS & PROGRAMS  (1e + notifications 2d)
    # ===================================================================== #
    def build_offers(self):
        self.set_title("Offers & Programs")
        info = tk.Label(
            self.content,
            text="Creating an offer notifies every employee, and is delivered to "
                 "customers enrolled in the matching program.",
            bg=ui.BG, fg=ui.TEXT_MUTED, font=(ui.FONT, 10), wraplength=720,
            justify="left")
        info.pack(anchor="w", pady=(0, 10))

        toolbar = self.make_toolbar(self.content, action_label="+ Add Offer",
                                    action_cb=self._offer_add)
        toolbar.pack(fill="x", pady=(0, 14))

        self.offer_table = ui.DataTable(self.content, columns=[
            ("id", "ID", 120), ("title", "Title", 170), ("type", "Program", 110),
            ("discount", "Discount", 100), ("active", "Active", 90),
            ("created", "Created", 160),
        ], on_double=lambda did: self._offer_toggle(did))
        self.offer_table.pack(fill="both", expand=True)

        actions = tk.Frame(self.content, bg=ui.BG)
        actions.pack(fill="x", pady=(12, 0))
        ttk.Button(actions, text="Toggle active",  style="Pill.TButton",
                   command=lambda: self._offer_toggle(self.offer_table.selected_id())).pack(side="left")
        tk.Label(actions, text="(double-click a row to toggle)", bg=ui.BG,
                 fg=ui.TEXT_MUTED, font=(ui.FONT, 9)).pack(side="left", padx=10)
        self._offer_refresh()

    def _offer_refresh(self):
        rows = [(o.id, (o.id, o.title, o.offer_type.title(),
                        f"{o.discount_percent:.0f}%",
                        "Yes" if o.active else "No",
                        o.created_at.replace("T", "  "))) for o in self.system.offers]
        self.offer_table.set_rows(rows)

    def _offer_add(self):
        dlg = ui.FormDialog(self, "Add Offer", fields=[
            {"key": "title", "label": "Title", "required": True},
            {"key": "offer_type", "label": "Program", "type": "combo",
             "options": [Offer.MARKETING, Offer.LOYALTY, Offer.REWARD]},
            {"key": "discount_percent", "label": "Discount %", "type": "number", "default": 10},
            {"key": "description", "label": "Description", "type": "textarea"},
            {"key": "active", "label": "Active", "type": "check", "default": True},
        ])
        if not dlg.result:
            return
        d = dlg.result
        offer = self.system.add_offer(
            d["title"], description=d["description"],
            discount_percent=d["discount_percent"] or 0,
            offer_type=d["offer_type"], active=d["active"])
        n_emp = len(self.system.list_employees())
        n_cust = sum(1 for c in self.system.customers
                     if offer.offer_type in c.enrolled_programs)
        ui.info(self, f"Offer '{offer.title}' created.\n\n"
                      f"Notified {n_emp} employee(s) and delivered to "
                      f"{n_cust} enrolled customer(s).", "Offer added")
        self._offer_refresh()

    def _offer_toggle(self, offer_id):
        if not offer_id:
            ui.warn(self, "Select an offer first.")
            return
        self.system.toggle_offer(offer_id)
        self._offer_refresh()

    # ===================================================================== #
    # REPORTS  (1d)
    # ===================================================================== #
    def build_reports(self):
        self.set_title("Reports")
        nb = ttk.Notebook(self.content)
        nb.pack(fill="both", expand=True)

        # ----- sales tab ----- #
        sales_tab = tk.Frame(nb, bg=ui.BG)
        nb.add(sales_tab, text="  Sales  ")
        s = self.system.report_sales()
        grid = tk.Frame(sales_tab, bg=ui.BG)
        grid.pack(fill="x", pady=12)
        metrics = [
            ("Total revenue", ui.money(s["total_revenue"]), ui.PRIMARY),
            ("Avg order value", ui.money(s["avg_order_value"]), ui.ACCENT),
            ("Total orders", s["total_orders"], ui.SUCCESS),
            ("Bills unpaid", s["bills_unpaid"], ui.DANGER),
        ]
        for i, (lbl, val, col) in enumerate(metrics):
            ui.stat_card(grid, lbl, val, col).grid(row=0, column=i, sticky="ew",
                                                   padx=(0 if i == 0 else 12, 0))
            grid.columnconfigure(i, weight=1)
        bs = ui.DataTable(sales_tab, columns=[("meal", "Meal", 300),
                                              ("qty", "Quantity sold", 160)], height=7)
        bs.pack(fill="both", expand=True, pady=(8, 0))
        bs.set_rows([(name, (name, qty)) for name, qty in s["best_sellers"]])

        # ----- employees tab ----- #
        emp_tab = tk.Frame(nb, bg=ui.BG)
        nb.add(emp_tab, text="  Employees  ")
        e = self.system.report_employees()
        tk.Label(emp_tab,
                 text=f"Total employees: {e['total_employees']}     "
                      f"Monthly payroll: {ui.money(e['total_payroll'])}",
                 bg=ui.BG, fg=ui.TEXT, font=(ui.FONT, 11, "bold")).pack(
                     anchor="w", pady=12)
        et = ui.DataTable(emp_tab, columns=[
            ("name", "Name", 180), ("position", "Position", 130),
            ("salary", "Salary", 120), ("orders", "Orders handled", 140)], height=9)
        et.pack(fill="both", expand=True)
        et.set_rows([(r["id"], (r["name"], r["position"], ui.money(r["salary"]),
                                r["orders_handled"])) for r in e["employees"]])

        # ----- customers tab ----- #
        cust_tab = tk.Frame(nb, bg=ui.BG)
        nb.add(cust_tab, text="  Customers  ")
        c = self.system.report_customers()
        tk.Label(cust_tab,
                 text=f"Total customers: {c['total_customers']}     "
                      f"Loyalty members: {c['enrolled_loyalty']}     "
                      f"Gifts given: {c['total_gifts_given']}",
                 bg=ui.BG, fg=ui.TEXT, font=(ui.FONT, 11, "bold")).pack(
                     anchor="w", pady=12)
        ct = ui.DataTable(cust_tab, columns=[
            ("name", "Name", 150), ("orders", "Orders", 80),
            ("spent", "Total spent", 120), ("points", "Points", 80),
            ("gifts", "Gifts", 70), ("programs", "Programs", 160)], height=9)
        ct.pack(fill="both", expand=True)
        ct.set_rows([(r["id"], (r["name"], r["orders"], ui.money(r["total_spent"]),
                                r["points"], r["gifts"], r["programs"]))
                     for r in c["customers"]])

    # ===================================================================== #
    # MY ACCOUNT  (1a / 4b)
    # ===================================================================== #
    def build_account(self):
        self.set_title("My Account")
        card = tk.Frame(self.content, bg=ui.SURFACE, highlightbackground=ui.BORDER,
                        highlightthickness=1)
        card.pack(fill="x")
        inner = tk.Frame(card, bg=ui.SURFACE, padx=26, pady=22)
        inner.pack(fill="x")

        tk.Label(inner, text="👤  Administrator profile", bg=ui.SURFACE, fg=ui.TEXT,
                 font=(ui.FONT, 14, "bold")).pack(anchor="w", pady=(0, 14))

        self._account_rows = inner
        self._render_account_rows()

        btns = tk.Frame(inner, bg=ui.SURFACE)
        btns.pack(anchor="w", pady=(18, 0))
        ttk.Button(btns, text="Edit profile", style="Primary.TButton",
                   command=self._account_edit_profile).pack(side="left")
        ttk.Button(btns, text="Change credentials", style="Accent.TButton",
                   command=self._account_change_creds).pack(side="left", padx=8)

    def _render_account_rows(self):
        # remove any previous rows (keep header + later buttons by tag)
        for w in getattr(self, "_acct_widgets", []):
            w.destroy()
        self._acct_widgets = []
        fields = [("Full name", self.user.name), ("Username", self.user.username),
                  ("ID (read-only)", self.user.id), ("Email", self.user.email or "-"),
                  ("Phone", self.user.phone or "-")]
        for label, value in fields:
            row = tk.Frame(self._account_rows, bg=ui.SURFACE)
            row.pack(fill="x", pady=4, anchor="w")
            tk.Label(row, text=label, bg=ui.SURFACE, fg=ui.TEXT_MUTED,
                     font=(ui.FONT, 10), width=18, anchor="w").pack(side="left")
            tk.Label(row, text=value, bg=ui.SURFACE, fg=ui.TEXT,
                     font=(ui.FONT, 11, "bold")).pack(side="left")
            self._acct_widgets.append(row)

    def _account_edit_profile(self):
        dlg = ui.FormDialog(self, "Edit Profile", fields=[
            {"key": "name", "label": "Full name", "required": True},
            {"key": "email", "label": "Email"},
            {"key": "phone", "label": "Phone"},
        ], initial={"name": self.user.name, "email": self.user.email,
                    "phone": self.user.phone})
        if not dlg.result:
            return
        d = dlg.result
        self.system.update_user_info(self.user, name=d["name"], email=d["email"],
                                     phone=d["phone"])
        self._render_account_rows()

    def _account_change_creds(self):
        dlg = ui.FormDialog(self, "Change Credentials", fields=[
            {"key": "username", "label": "Username", "required": True},
            {"key": "password", "label": "New password (blank = keep)", "type": "password"},
        ], initial={"username": self.user.username})
        if not dlg.result:
            return
        d = dlg.result
        try:
            self.system.change_credentials(self.user, username=d["username"],
                                           password=(d["password"] or None))
            ui.info(self, "Credentials updated.")
            self._render_account_rows()
        except ValueError as e:
            ui.error(self, str(e))
