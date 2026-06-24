"""
ui_employee.py
==============
The Employee dashboard. Implements module 2 of the spec:

  Overview              -- quick metrics + active offers
  Customers   (2a/3a)   -- add / edit / delete / list / search + enroll + profile
  Orders      (2b)      -- create an order (multi-item) and cancel orders
  Billing     (2c)      -- bill an order (optionally with an offer) and take payment
                           (payment can unlock a gift -- req 2e)
  Notifications (2d/2e) -- the messages the system sent this employee

Two helper dialogs live here too: CreateOrderDialog (build a multi-line order)
and CustomerProfileDialog (everything stored on a customer -- req 3b/3c).
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

import ui_kit as ui

PROGRAMS = ["marketing", "loyalty", "reward"]


# ===================================================================== #
# helper dialog: build a multi-line order
# ===================================================================== #
class CreateOrderDialog(tk.Toplevel):
    """Returns .result = {"customer_id":..., "items":[(meal_id, qty), ...]}"""

    def __init__(self, parent, system):
        super().__init__(parent)
        self.system = system
        self.result = None
        self._items: dict[str, list] = {}     # meal_id -> [name, price, qty]

        self.title("New Order")
        self.configure(bg=ui.SURFACE)
        self.transient(parent)
        self.resizable(False, False)

        wrap = tk.Frame(self, bg=ui.SURFACE, padx=24, pady=20)
        wrap.pack(fill="both", expand=True)
        tk.Label(wrap, text="Create New Order", bg=ui.SURFACE, fg=ui.TEXT,
                 font=(ui.FONT, 15, "bold")).grid(row=0, column=0, columnspan=4,
                                                  sticky="w", pady=(0, 14))

        # customer picker
        tk.Label(wrap, text="Customer", bg=ui.SURFACE, fg=ui.TEXT_MUTED,
                 font=(ui.FONT, 10)).grid(row=1, column=0, sticky="w")
        self._cust_map = {f"{c.name}  ({c.phone or 'no phone'})": c.id
                          for c in system.customers}
        self.cust_var = tk.StringVar()
        cb = ttk.Combobox(wrap, textvariable=self.cust_var,
                          values=list(self._cust_map.keys()), state="readonly",
                          width=44)
        cb.grid(row=1, column=1, columnspan=3, sticky="ew", pady=6)
        if self._cust_map:
            cb.current(0)

        # meal + qty adder
        avail = [m for m in system.meals if m.available]
        self._meal_map = {f"{m.name}  —  {ui.money(m.price)}": m.id for m in avail}
        tk.Label(wrap, text="Add item", bg=ui.SURFACE, fg=ui.TEXT_MUTED,
                 font=(ui.FONT, 10)).grid(row=2, column=0, sticky="w", pady=(14, 0))
        self.meal_var = tk.StringVar()
        mb = ttk.Combobox(wrap, textvariable=self.meal_var,
                          values=list(self._meal_map.keys()), state="readonly",
                          width=30)
        mb.grid(row=2, column=1, sticky="ew", pady=(14, 0))
        if self._meal_map:
            mb.current(0)
        self.qty_var = tk.IntVar(value=1)
        tk.Spinbox(wrap, from_=1, to=99, textvariable=self.qty_var, width=5,
                   font=(ui.FONT, 10)).grid(row=2, column=2, padx=8, pady=(14, 0))
        ttk.Button(wrap, text="Add", style="Accent.TButton",
                   command=self._add_item).grid(row=2, column=3, pady=(14, 0))

        # items table
        self.table = ui.DataTable(wrap, columns=[
            ("meal", "Meal", 220), ("qty", "Qty", 60), ("price", "Unit", 110),
            ("sub", "Subtotal", 120)], height=6)
        self.table.grid(row=3, column=0, columnspan=4, sticky="ew", pady=(14, 6))

        bottom = tk.Frame(wrap, bg=ui.SURFACE)
        bottom.grid(row=4, column=0, columnspan=4, sticky="ew")
        ttk.Button(bottom, text="Remove selected", style="Pill.TButton",
                   command=self._remove_item).pack(side="left")
        self.total_lbl = tk.Label(bottom, text="Total: 0.00 EGP", bg=ui.SURFACE,
                                  fg=ui.PRIMARY, font=(ui.FONT, 13, "bold"))
        self.total_lbl.pack(side="right")

        btns = tk.Frame(wrap, bg=ui.SURFACE)
        btns.grid(row=5, column=0, columnspan=4, sticky="e", pady=(16, 0))
        ttk.Button(btns, text="Cancel", style="Ghost.TButton",
                   command=self._cancel).pack(side="right", padx=(8, 0))
        ttk.Button(btns, text="Create Order", style="Primary.TButton",
                   command=self._create).pack(side="right")

        wrap.columnconfigure(1, weight=1)
        if not self._cust_map:
            ui.warn(self, "No customers exist yet. Add a customer first.")
        self.protocol("WM_DELETE_WINDOW", self._cancel)
        self._center(parent)
        self.grab_set()
        self.wait_window(self)

    def _refresh(self):
        rows, total = [], 0.0
        for meal_id, (name, price, qty) in self._items.items():
            sub = price * qty
            total += sub
            rows.append((meal_id, (name, qty, ui.money(price), ui.money(sub))))
        self.table.set_rows(rows)
        self.total_lbl.config(text=f"Total: {ui.money(total)}")

    def _add_item(self):
        key = self.meal_var.get()
        if not key:
            return
        meal_id = self._meal_map[key]
        meal = self.system.get_meal(meal_id)
        qty = max(1, int(self.qty_var.get()))
        if meal_id in self._items:
            self._items[meal_id][2] += qty
        else:
            self._items[meal_id] = [meal.name, meal.price, qty]
        self._refresh()

    def _remove_item(self):
        mid = self.table.selected_id()
        if mid and mid in self._items:
            del self._items[mid]
            self._refresh()

    def _create(self):
        if not self.cust_var.get():
            ui.error(self, "Please choose a customer.")
            return
        if not self._items:
            ui.error(self, "Add at least one item to the order.")
            return
        self.result = {
            "customer_id": self._cust_map[self.cust_var.get()],
            "items": [(mid, v[2]) for mid, v in self._items.items()],
        }
        self.destroy()

    def _cancel(self):
        self.result = None
        self.destroy()

    def _center(self, parent):
        self.update_idletasks()
        w, h = self.winfo_reqwidth(), self.winfo_reqheight()
        try:
            x = parent.winfo_rootx() + (parent.winfo_width() - w) // 2
            y = parent.winfo_rooty() + (parent.winfo_height() - h) // 2
        except tk.TclError:
            x = y = 100
        self.geometry(f"+{max(0, x)}+{max(0, y)}")


# ===================================================================== #
# helper dialog: full customer profile (req 3b / 3c)
# ===================================================================== #
class CustomerProfileDialog(tk.Toplevel):
    def __init__(self, parent, system, customer):
        super().__init__(parent)
        self.title(f"Customer · {customer.name}")
        self.configure(bg=ui.SURFACE)
        self.transient(parent)
        self.geometry("640x540")

        head = tk.Frame(self, bg=ui.SIDEBAR)
        head.pack(fill="x")
        tk.Label(head, text=customer.name, bg=ui.SIDEBAR, fg="#FFFFFF",
                 font=(ui.FONT, 16, "bold")).pack(anchor="w", padx=20, pady=(16, 0))
        tk.Label(head,
                 text=f"{customer.id}   ·   {customer.phone or 'no phone'}   ·   "
                      f"{customer.email or 'no email'}",
                 bg=ui.SIDEBAR, fg=ui.TEXT_ON_DARK, font=(ui.FONT, 9)).pack(
                     anchor="w", padx=20, pady=(2, 14))

        strip = tk.Frame(self, bg=ui.BG)
        strip.pack(fill="x", padx=16, pady=12)
        chips = [("Total spent", ui.money(customer.total_spent), ui.PRIMARY),
                 ("Loyalty points", customer.loyalty_points, ui.ACCENT),
                 ("Gifts", len(customer.gifts), ui.SUCCESS),
                 ("Programs", len(customer.enrolled_programs), ui.PRIMARY_DARK)]
        for i, (lbl, val, col) in enumerate(chips):
            ui.stat_card(strip, lbl, val, col).grid(row=0, column=i, sticky="ew",
                                                    padx=(0 if i == 0 else 8, 0))
            strip.columnconfigure(i, weight=1)

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        # orders
        o_tab = tk.Frame(nb, bg=ui.BG); nb.add(o_tab, text="  Orders  ")
        ot = ui.DataTable(o_tab, columns=[("id", "Order", 130), ("date", "Date", 150),
                                          ("items", "Items", 70), ("total", "Total", 110),
                                          ("status", "Status", 100)], height=8)
        ot.pack(fill="both", expand=True, padx=6, pady=6)
        ot.set_rows([(o.id, (o.id, o.created_at.replace("T", " "), o.item_count,
                             ui.money(o.total), o.status.title()))
                     for o in system.orders_for_customer(customer.id)])

        # bills
        b_tab = tk.Frame(nb, bg=ui.BG); nb.add(b_tab, text="  Bills / Payments  ")
        bt = ui.DataTable(b_tab, columns=[("id", "Bill", 130), ("sub", "Subtotal", 110),
                                          ("disc", "Discount", 100), ("total", "Total", 110),
                                          ("paid", "Paid", 80)], height=8)
        bt.pack(fill="both", expand=True, padx=6, pady=6)
        cust_bills = [b for b in system.bills if b.customer_id == customer.id]
        bt.set_rows([(b.id, (b.id, ui.money(b.subtotal), ui.money(b.discount),
                             ui.money(b.total), "Yes" if b.paid else "No"))
                     for b in cust_bills])

        # gifts
        g_tab = tk.Frame(nb, bg=ui.BG); nb.add(g_tab, text="  Gifts  ")
        gt = ui.DataTable(g_tab, columns=[("name", "Gift", 200), ("reason", "Reason", 250),
                                          ("date", "Date", 150)], height=8)
        gt.pack(fill="both", expand=True, padx=6, pady=6)
        gt.set_rows([(str(i), (g["name"], g.get("reason", ""),
                               g.get("date", "").replace("T", " ")))
                     for i, g in enumerate(customer.gifts)])

        # offers
        f_tab = tk.Frame(nb, bg=ui.BG); nb.add(f_tab, text="  Offers  ")
        ft = ui.DataTable(f_tab, columns=[("title", "Offer", 220), ("type", "Program", 120),
                                          ("disc", "Discount", 100)], height=8)
        ft.pack(fill="both", expand=True, padx=6, pady=6)
        rows = []
        for oid in customer.received_offer_ids:
            off = system.get_offer(oid)
            if off:
                rows.append((oid, (off.title, off.offer_type.title(),
                                   f"{off.discount_percent:.0f}%")))
        ft.set_rows(rows)

        tk.Label(self, text="Enrolled programs: " +
                 (", ".join(p.title() for p in customer.enrolled_programs) or "none"),
                 bg=ui.SURFACE, fg=ui.TEXT_MUTED, font=(ui.FONT, 9)).pack(pady=(0, 8))


# ===================================================================== #
# the dashboard
# ===================================================================== #
class EmployeeDashboard(ui.BaseDashboard):
    def __init__(self, master, app, system, user):
        super().__init__(master, app, system, user, brand_subtitle="Staff Panel")
        self.add_nav("overview",  "Overview",      self.build_overview,     "▣")
        self.add_nav("customers", "Customers",     self.build_customers,    "🧑")
        self.add_nav("orders",    "Orders",        self.build_orders,       "🧾")
        self.add_nav("billing",   "Billing",       self.build_billing,      "💳")
        self.add_nav("notifs",    "Notifications", self.build_notifications,"🔔")
        self.select("overview")

    # ------------------------------------------------------------------ #
    # OVERVIEW
    # ------------------------------------------------------------------ #
    def build_overview(self):
        self.set_title("Overview")
        pending = sum(1 for o in self.system.orders if o.status == "pending")
        unpaid = len(self.system.unpaid_bills())
        unread = self.system.unread_count(self.user.id)

        hdr = ui.section_header(self.content, f"Hello, {self.user.name.split()[0]} 👋",
                                "Your shift at a glance.")
        hdr.pack(fill="x", pady=(0, 16))

        grid = tk.Frame(self.content, bg=ui.BG); grid.pack(fill="x")
        cards = [("Customers", len(self.system.customers), ui.PRIMARY),
                 ("Pending orders", pending, ui.ACCENT),
                 ("Unpaid bills", unpaid, ui.DANGER),
                 ("Unread alerts", unread, ui.SUCCESS)]
        for i, (lbl, val, col) in enumerate(cards):
            ui.stat_card(grid, lbl, val, col).grid(row=0, column=i, sticky="ew",
                                                   padx=(0 if i == 0 else 12, 0))
            grid.columnconfigure(i, weight=1)

        panel = tk.Frame(self.content, bg=ui.SURFACE, highlightbackground=ui.BORDER,
                         highlightthickness=1)
        panel.pack(fill="both", expand=True, pady=(18, 0))
        tk.Label(panel, text="🎁 Active offers you can apply", bg=ui.SURFACE,
                 fg=ui.TEXT, font=(ui.FONT, 12, "bold")).pack(anchor="w",
                                                              padx=18, pady=(14, 6))
        active = self.system.active_offers()
        if active:
            for o in active:
                row = tk.Frame(panel, bg=ui.SURFACE); row.pack(fill="x", padx=18, pady=3)
                tk.Label(row, text=f"{o.title}  ·  {o.offer_type.title()}",
                         bg=ui.SURFACE, fg=ui.TEXT, font=(ui.FONT, 10)).pack(side="left")
                tk.Label(row, text=f"{o.discount_percent:.0f}% off", bg=ui.SURFACE,
                         fg=ui.ACCENT, font=(ui.FONT, 10, "bold")).pack(side="right")
        else:
            tk.Label(panel, text="No active offers right now.", bg=ui.SURFACE,
                     fg=ui.TEXT_MUTED, font=(ui.FONT, 10)).pack(anchor="w",
                                                                padx=18, pady=(0, 12))
        tk.Frame(panel, bg=ui.SURFACE, height=10).pack()

    # ------------------------------------------------------------------ #
    # CUSTOMERS  (2a / 3a)
    # ------------------------------------------------------------------ #
    def build_customers(self):
        self.set_title("Customers")
        toolbar = self.make_toolbar(self.content, search_cb=self._cust_search,
                                    action_label="+ Add Customer",
                                    action_cb=self._cust_add)
        toolbar.pack(fill="x", pady=(0, 14))

        self.cust_table = ui.DataTable(self.content, columns=[
            ("id", "ID", 110), ("name", "Name", 150), ("phone", "Phone", 120),
            ("email", "Email", 160), ("points", "Points", 80),
            ("spent", "Spent", 110), ("programs", "Programs", 150),
        ], on_double=lambda did: self._cust_profile(did))
        self.cust_table.pack(fill="both", expand=True)

        actions = tk.Frame(self.content, bg=ui.BG)
        actions.pack(fill="x", pady=(12, 0))
        ttk.Button(actions, text="View profile", style="Primary.TButton",
                   command=lambda: self._cust_profile(self.cust_table.selected_id())).pack(side="left")
        ttk.Button(actions, text="Enroll in program", style="Accent.TButton",
                   command=self._cust_enroll).pack(side="left", padx=8)
        ttk.Button(actions, text="Edit", style="Pill.TButton",
                   command=lambda: self._cust_edit(self.cust_table.selected_id())).pack(side="left")
        ttk.Button(actions, text="Delete", style="Danger.TButton",
                   command=self._cust_delete).pack(side="left", padx=8)
        self._cust_refresh()

    def _cust_refresh(self, term=""):
        custs = self.system.search_customers(term)
        rows = [(c.id, (c.id, c.name, c.phone or "-", c.email or "-",
                        c.loyalty_points, ui.money(c.total_spent),
                        ", ".join(c.enrolled_programs) or "-")) for c in custs]
        self.cust_table.set_rows(rows)

    def _cust_search(self, term):
        self._cust_refresh(term)

    def _cust_add(self):
        dlg = ui.FormDialog(self, "Add Customer", fields=[
            {"key": "name", "label": "Full name", "required": True},
            {"key": "phone", "label": "Phone"},
            {"key": "email", "label": "Email"},
        ])
        if not dlg.result:
            return
        d = dlg.result
        self.system.add_customer(d["name"], phone=d["phone"], email=d["email"])
        self._cust_refresh()

    def _cust_edit(self, cust_id):
        if not cust_id:
            ui.warn(self, "Select a customer first.")
            return
        c = self.system.get_customer(cust_id)
        dlg = ui.FormDialog(self, "Edit Customer", fields=[
            {"key": "name", "label": "Full name", "required": True},
            {"key": "phone", "label": "Phone"},
            {"key": "email", "label": "Email"},
        ], initial={"name": c.name, "phone": c.phone, "email": c.email})
        if not dlg.result:
            return
        d = dlg.result
        self.system.update_customer(cust_id, name=d["name"], phone=d["phone"],
                                    email=d["email"])
        self._cust_refresh()

    def _cust_delete(self):
        cust_id = self.cust_table.selected_id()
        if not cust_id:
            ui.warn(self, "Select a customer first.")
            return
        c = self.system.get_customer(cust_id)
        if ui.confirm(self, f"Delete customer '{c.name}'?"):
            self.system.delete_customer(cust_id)
            self._cust_refresh()

    def _cust_enroll(self):
        cust_id = self.cust_table.selected_id()
        if not cust_id:
            ui.warn(self, "Select a customer first.")
            return
        c = self.system.get_customer(cust_id)
        dlg = ui.FormDialog(self, f"Enroll {c.name}", fields=[
            {"key": "program", "label": "Program", "type": "combo", "options": PROGRAMS},
        ])
        if not dlg.result:
            return
        prog = dlg.result["program"]
        added = self.system.enroll_customer(cust_id, prog)
        if added:
            ui.info(self, f"{c.name} joined the {prog.title()} program.")
        else:
            ui.info(self, f"{c.name} is already in the {prog.title()} program.")
        self._cust_refresh()

    def _cust_profile(self, cust_id):
        if not cust_id:
            ui.warn(self, "Select a customer first.")
            return
        c = self.system.get_customer(cust_id)
        if c:
            CustomerProfileDialog(self, self.system, c)

    # ------------------------------------------------------------------ #
    # ORDERS  (2b)
    # ------------------------------------------------------------------ #
    def build_orders(self):
        self.set_title("Orders")
        toolbar = self.make_toolbar(self.content, action_label="+ New Order",
                                    action_cb=self._order_new)
        toolbar.pack(fill="x", pady=(0, 14))

        self.order_table = ui.DataTable(self.content, columns=[
            ("id", "Order ID", 130), ("customer", "Customer", 150),
            ("items", "Items", 70), ("total", "Total", 110),
            ("status", "Status", 100), ("date", "Date", 150),
        ])
        self.order_table.pack(fill="both", expand=True)

        actions = tk.Frame(self.content, bg=ui.BG)
        actions.pack(fill="x", pady=(12, 0))
        ttk.Button(actions, text="Cancel order", style="Danger.TButton",
                   command=self._order_cancel).pack(side="left")
        self._order_refresh()

    def _order_refresh(self):
        rows = []
        for o in sorted(self.system.orders, key=lambda x: x.created_at, reverse=True):
            rows.append((o.id, (o.id, self.system.customer_name(o.customer_id),
                                o.item_count, ui.money(o.total),
                                o.status.title(), o.created_at.replace("T", " "))))
        self.order_table.set_rows(rows)

    def _order_new(self):
        if not self.system.customers:
            ui.warn(self, "Add a customer before creating an order.")
            return
        dlg = CreateOrderDialog(self, self.system)
        if not dlg.result:
            return
        try:
            order = self.system.create_order(
                dlg.result["customer_id"], self.user.id, dlg.result["items"])
            ui.info(self, f"Order {order.id} created.\nTotal: {ui.money(order.total)}",
                    "Order created")
            self._order_refresh()
        except ValueError as e:
            ui.error(self, str(e))

    def _order_cancel(self):
        order_id = self.order_table.selected_id()
        if not order_id:
            ui.warn(self, "Select an order first.")
            return
        o = self.system.get_order(order_id)
        if o.status == "cancelled":
            ui.info(self, "This order is already cancelled.")
            return
        if ui.confirm(self, f"Cancel order {order_id}?\n"
                            "Any unpaid bill for it will be voided."):
            self.system.cancel_order(order_id)
            self._order_refresh()

    # ------------------------------------------------------------------ #
    # BILLING  (2c)
    # ------------------------------------------------------------------ #
    def build_billing(self):
        self.set_title("Billing")

        # --- top: orders awaiting a bill --- #
        tk.Label(self.content, text="Orders awaiting billing", bg=ui.BG, fg=ui.TEXT,
                 font=(ui.FONT, 12, "bold")).pack(anchor="w")
        self.tobill_table = ui.DataTable(self.content, columns=[
            ("id", "Order", 130), ("customer", "Customer", 150),
            ("items", "Items", 70), ("total", "Total", 120),
            ("date", "Date", 150)], height=6)
        self.tobill_table.pack(fill="x", pady=(6, 6))
        b1 = tk.Frame(self.content, bg=ui.BG); b1.pack(fill="x")
        ttk.Button(b1, text="Create bill", style="Primary.TButton",
                   command=self._bill_create).pack(side="left")

        # --- bottom: unpaid bills --- #
        tk.Label(self.content, text="Unpaid bills", bg=ui.BG, fg=ui.TEXT,
                 font=(ui.FONT, 12, "bold")).pack(anchor="w", pady=(18, 0))
        self.unpaid_table = ui.DataTable(self.content, columns=[
            ("id", "Bill", 130), ("customer", "Customer", 150),
            ("sub", "Subtotal", 110), ("disc", "Discount", 100),
            ("total", "Total", 120)], height=6)
        self.unpaid_table.pack(fill="x", pady=(6, 6))
        b2 = tk.Frame(self.content, bg=ui.BG); b2.pack(fill="x")
        ttk.Button(b2, text="Take payment", style="Success.TButton",
                   command=self._bill_pay).pack(side="left")

        self._billing_refresh()

    def _billing_refresh(self):
        billed_order_ids = {b.order_id for b in self.system.bills}
        to_bill = [o for o in self.system.orders
                   if o.status != "cancelled" and o.id not in billed_order_ids]
        self.tobill_table.set_rows([
            (o.id, (o.id, self.system.customer_name(o.customer_id), o.item_count,
                    ui.money(o.total), o.created_at.replace("T", " ")))
            for o in to_bill])

        self.unpaid_table.set_rows([
            (b.id, (b.id, self.system.customer_name(b.customer_id),
                    ui.money(b.subtotal), ui.money(b.discount), ui.money(b.total)))
            for b in self.system.unpaid_bills()])

    def _bill_create(self):
        order_id = self.tobill_table.selected_id()
        if not order_id:
            ui.warn(self, "Select an order to bill.")
            return
        # optionally choose an active offer
        active = self.system.active_offers()
        offer_id = None
        if active:
            omap = {"None": None}
            for o in active:
                omap[f"{o.title}  ({o.discount_percent:.0f}% · {o.offer_type})"] = o.id
            dlg = ui.FormDialog(self, "Apply an offer?", fields=[
                {"key": "offer", "label": "Offer", "type": "combo",
                 "options": list(omap.keys())},
            ], initial={"offer": "None"})
            if not dlg.result:
                return
            offer_id = omap.get(dlg.result["offer"])
        try:
            bill = self.system.create_bill(order_id, offer_id=offer_id)
            msg = (f"Bill {bill.id} created.\n\nSubtotal: {ui.money(bill.subtotal)}\n"
                   f"Discount: {ui.money(bill.discount)}\nTotal due: {ui.money(bill.total)}")
            ui.info(self, msg, "Bill created")
            self._billing_refresh()
        except ValueError as e:
            ui.error(self, str(e))

    def _bill_pay(self):
        bill_id = self.unpaid_table.selected_id()
        if not bill_id:
            ui.warn(self, "Select a bill to settle.")
            return
        bill = self.system.get_bill(bill_id)
        if not ui.confirm(self, f"Confirm payment of {ui.money(bill.total)} "
                                f"for bill {bill_id}?"):
            return
        try:
            res = self.system.pay_bill(bill_id)
            lines = [f"Payment received: {ui.money(res['paid'])}",
                     f"Loyalty points added: {res['points_added']}"]
            if res["new_gifts"]:
                lines.append("\n🎁 Gift(s) unlocked for the customer:")
                lines += [f"   • {g}" for g in res["new_gifts"]]
            ui.info(self, "\n".join(lines), "Payment complete")
            self._billing_refresh()
        except ValueError as e:
            ui.error(self, str(e))

    # ------------------------------------------------------------------ #
    # NOTIFICATIONS  (2d / 2e)
    # ------------------------------------------------------------------ #
    def build_notifications(self):
        self.set_title("Notifications")
        bar = tk.Frame(self.content, bg=ui.BG)
        bar.pack(fill="x", pady=(0, 14))
        ttk.Button(bar, text="Mark selected read", style="Pill.TButton",
                   command=self._notif_mark_one).pack(side="left")
        ttk.Button(bar, text="Mark all read", style="Accent.TButton",
                   command=self._notif_mark_all).pack(side="left", padx=8)

        self.notif_table = ui.DataTable(self.content, columns=[
            ("status", "", 40), ("message", "Message", 460),
            ("date", "Received", 170)], on_double=lambda did: self._notif_mark(did))
        self.notif_table.pack(fill="both", expand=True)
        self._notif_refresh()

    def _notif_refresh(self):
        rows = []
        for n in self.system.notifications_for(self.user.id):
            dot = "●" if not n.read else "○"
            rows.append((n.id, (dot, n.message, n.created_at.replace("T", " "))))
        self.notif_table.set_rows(rows)

    def _notif_mark(self, notif_id):
        if notif_id:
            self.system.mark_notification_read(notif_id)
            self._notif_refresh()

    def _notif_mark_one(self):
        self._notif_mark(self.notif_table.selected_id())

    def _notif_mark_all(self):
        self.system.mark_all_read(self.user.id)
        self._notif_refresh()
