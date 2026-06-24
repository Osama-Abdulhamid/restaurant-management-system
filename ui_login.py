"""
ui_login.py
===========
The login screen. A two-pane layout: a branded panel on the left and the
credentials form on the right. On a successful login it hands the authenticated
user back to the App controller, which then shows the right dashboard.

Only USERS (admin / employee) can authenticate here -- customers have no
credentials at all (requirement 4a), enforced inside RestaurantSystem.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

import ui_kit as ui


class LoginFrame(tk.Frame):
    def __init__(self, master, app, system):
        super().__init__(master, bg=ui.BG)
        self.app = app
        self.system = system
        self._build()

    def _build(self):
        # centre everything
        outer = tk.Frame(self, bg=ui.BG)
        outer.place(relx=0.5, rely=0.5, anchor="center")

        card = tk.Frame(outer, bg=ui.SURFACE, highlightbackground=ui.BORDER,
                        highlightthickness=1)
        card.pack()

        # ---- left brand panel ---- #
        brand = tk.Frame(card, bg=ui.SIDEBAR, width=300, height=380)
        brand.pack(side="left", fill="both")
        brand.pack_propagate(False)
        tk.Label(brand, text="🍽", bg=ui.SIDEBAR, fg=ui.ACCENT,
                 font=(ui.FONT, 52)).pack(pady=(64, 6))
        tk.Label(brand, text="Restaurant", bg=ui.SIDEBAR, fg="#FFFFFF",
                 font=(ui.FONT, 24, "bold")).pack()
        tk.Label(brand, text="Management System", bg=ui.SIDEBAR, fg=ui.ACCENT,
                 font=(ui.FONT, 14)).pack(pady=(0, 18))
        tk.Label(brand, text="Sign in to manage your\nrestaurant operations.",
                 bg=ui.SIDEBAR, fg=ui.TEXT_ON_DARK, font=(ui.FONT, 10),
                 justify="center").pack()

        # ---- right form panel ---- #
        form = tk.Frame(card, bg=ui.SURFACE, width=340, height=380,
                        padx=40, pady=44)
        form.pack(side="left", fill="both")
        form.pack_propagate(False)

        tk.Label(form, text="Welcome back", bg=ui.SURFACE, fg=ui.TEXT,
                 font=(ui.FONT, 20, "bold")).pack(anchor="w")
        tk.Label(form, text="Enter your credentials to continue", bg=ui.SURFACE,
                 fg=ui.TEXT_MUTED, font=(ui.FONT, 10)).pack(anchor="w", pady=(2, 26))

        tk.Label(form, text="Username", bg=ui.SURFACE, fg=ui.TEXT_MUTED,
                 font=(ui.FONT, 10)).pack(anchor="w")
        self.username = ttk.Entry(form, width=30)
        self.username.pack(anchor="w", ipady=4, pady=(4, 16), fill="x")

        tk.Label(form, text="Password", bg=ui.SURFACE, fg=ui.TEXT_MUTED,
                 font=(ui.FONT, 10)).pack(anchor="w")
        self.password = ttk.Entry(form, width=30, show="•")
        self.password.pack(anchor="w", ipady=4, pady=(4, 10), fill="x")

        self.error_lbl = tk.Label(form, text="", bg=ui.SURFACE, fg=ui.DANGER,
                                  font=(ui.FONT, 9), wraplength=260, justify="left")
        self.error_lbl.pack(anchor="w", pady=(0, 8))

        ttk.Button(form, text="Log in", style="Primary.TButton",
                   command=self._login).pack(fill="x", ipady=3)

        hint = tk.Label(
            form,
            text="Demo accounts:\nadmin / admin123      ·      waiter / waiter123",
            bg=ui.SURFACE, fg=ui.TEXT_MUTED, font=(ui.MONO, 8), justify="left")
        hint.pack(anchor="w", pady=(22, 0))

        self.username.focus_set()
        self.bind_all("<Return>", lambda e: self._login())

    def _login(self):
        u = self.username.get().strip()
        p = self.password.get().strip()
        if not u or not p:
            self.error_lbl.config(text="Please enter both username and password.")
            return
        user = self.system.authenticate(u, p)
        if user is None:
            self.error_lbl.config(text="Invalid username or password.")
            self.password.delete(0, "end")
            return
        self.error_lbl.config(text="")
        self.unbind_all("<Return>")
        self.app.show_dashboard(user)

    def destroy(self):
        try:
            self.unbind_all("<Return>")
        except tk.TclError:
            pass
        super().destroy()
