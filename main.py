"""
main.py  --  Restaurant Management System
=========================================
Run me:   python main.py

This is the application controller. It owns the single Tk root window and the
RestaurantSystem (the backend), and swaps the visible frame between the login
screen and the correct dashboard.

    login  --(admin)-----> AdminDashboard
           --(employee)--> EmployeeDashboard
    logout ---------------> login

Default demo accounts (created automatically on first run):
    admin  / admin123     (Administrator)
    waiter / waiter123    (Employee)
"""

from __future__ import annotations

import tkinter as tk

import ui_kit as ui
from services import RestaurantSystem
from ui_login import LoginFrame
from ui_admin import AdminDashboard
from ui_employee import EmployeeDashboard


class App:
    def __init__(self):
        self.system = RestaurantSystem(data_dir="data")

        self.root = tk.Tk()
        self.root.title("Restaurant Management System")
        self.root.configure(bg=ui.BG)
        self._center_root(1040, 660)
        self.root.minsize(940, 600)
        ui.init_style(self.root)

        # a single container that holds whichever frame is active
        self.container = tk.Frame(self.root, bg=ui.BG)
        self.container.pack(fill="both", expand=True)
        self.current_frame: tk.Frame | None = None

        self.show_login()

    # ------------------------------------------------------------------ #
    def _swap(self, frame: tk.Frame):
        if self.current_frame is not None:
            self.current_frame.destroy()
        self.current_frame = frame
        frame.pack(fill="both", expand=True)

    def show_login(self):
        self.system.logout()
        self.root.title("Restaurant Management System — Sign in")
        self._swap(LoginFrame(self.container, self, self.system))

    def show_dashboard(self, user):
        if user.role == "admin":
            frame = AdminDashboard(self.container, self, self.system, user)
            self.root.title(f"RMS — Admin · {user.name}")
        else:
            frame = EmployeeDashboard(self.container, self, self.system, user)
            self.root.title(f"RMS — Staff · {user.name}")
        self._swap(frame)

    def logout(self):
        self.show_login()

    # ------------------------------------------------------------------ #
    def _center_root(self, w, h):
        self.root.update_idletasks()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 3
        self.root.geometry(f"{w}x{h}+{max(0, x)}+{max(0, y)}")

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    App().run()
