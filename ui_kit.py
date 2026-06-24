"""
ui_kit.py
=========
The shared "design system" for the whole application:

  * COLOURS / FONTS            -- a warm, restaurant-style palette
  * init_style(root)           -- configures all the ttk styles in one place
  * helpers                    -- money(), info(), error(), confirm(), stat_card()
  * DataTable                  -- a styled ttk.Treeview wrapper (rows + selection)
  * FormDialog                 -- a generic modal form that builds itself from a
                                  field spec and returns a dict of values
  * BaseDashboard              -- the sidebar + topbar + content "chrome" that the
                                  Admin and Employee dashboards both reuse

Keeping all of this in one module means ui_login / ui_admin / ui_employee stay
short and only describe *their* screens.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

# --------------------------------------------------------------------------- #
# palette  (warm / restaurant)
# --------------------------------------------------------------------------- #
BG            = "#FBF7F2"   # app background (warm cream)
SURFACE       = "#FFFFFF"   # cards / panels
SIDEBAR       = "#3B2A1E"   # dark espresso
SIDEBAR_HOVER = "#4C3829"
SIDEBAR_ACTIVE= "#5E4632"
PRIMARY       = "#8C2F39"   # wine / burgundy
PRIMARY_DARK  = "#6E2029"
ACCENT        = "#C8A45C"   # gold
TEXT          = "#2B2622"
TEXT_MUTED    = "#857A6E"
TEXT_ON_DARK  = "#EFE6DA"
SUCCESS       = "#2E7D5B"
SUCCESS_DARK  = "#236147"
DANGER        = "#B23A3A"
DANGER_DARK   = "#8F2C2C"
BORDER        = "#E7DFD4"
ROW_ALT       = "#F7F2EB"

FONT  = "Segoe UI"          # present on Windows; tk falls back gracefully
MONO  = "Consolas"


def money(v: float) -> str:
    return f"{float(v):,.2f} EGP"


# --------------------------------------------------------------------------- #
# ttk styling
# --------------------------------------------------------------------------- #
def init_style(root: tk.Misc) -> None:
    style = ttk.Style(root)
    try:
        style.theme_use("clam")          # most configurable built-in theme
    except tk.TclError:
        pass

    style.configure(".", font=(FONT, 10), background=BG, foreground=TEXT)

    # ---- buttons --------------------------------------------------------- #
    def button(name, bg, bg_active, fg="#FFFFFF"):
        style.configure(name, background=bg, foreground=fg, borderwidth=0,
                        focuscolor=bg, padding=(14, 8), font=(FONT, 10, "bold"))
        style.map(name,
                  background=[("active", bg_active), ("pressed", bg_active)],
                  foreground=[("disabled", "#C9BFB2")])

    button("Primary.TButton", PRIMARY, PRIMARY_DARK)
    button("Accent.TButton",  ACCENT,  "#B08E45", fg="#3B2A1E")
    button("Success.TButton", SUCCESS, SUCCESS_DARK)
    button("Danger.TButton",  DANGER,  DANGER_DARK)

    style.configure("Ghost.TButton", background=SURFACE, foreground=TEXT,
                    borderwidth=1, padding=(14, 7), font=(FONT, 10),
                    relief="solid", bordercolor=BORDER)
    style.map("Ghost.TButton", background=[("active", "#F1EAE0")])

    # small pill button for table actions
    style.configure("Pill.TButton", background="#F1EAE0", foreground=TEXT,
                    borderwidth=0, padding=(10, 5), font=(FONT, 9, "bold"))
    style.map("Pill.TButton", background=[("active", "#E5DBCD")])

    # ---- entries / combos ----------------------------------------------- #
    style.configure("TEntry", fieldbackground=SURFACE, bordercolor=BORDER,
                    relief="solid", padding=6)
    style.configure("TCombobox", fieldbackground=SURFACE, bordercolor=BORDER,
                    padding=5, arrowsize=14)
    style.map("TCombobox", fieldbackground=[("readonly", SURFACE)])

    style.configure("Search.TEntry", fieldbackground=SURFACE, padding=8,
                    relief="solid", bordercolor=BORDER)

    # ---- treeview (tables) ---------------------------------------------- #
    style.configure("RMS.Treeview", background=SURFACE, fieldbackground=SURFACE,
                    foreground=TEXT, rowheight=30, borderwidth=0, font=(FONT, 10))
    style.configure("RMS.Treeview.Heading", background="#EFE7DB",
                    foreground=TEXT, font=(FONT, 10, "bold"), relief="flat",
                    padding=8)
    style.map("RMS.Treeview.Heading", background=[("active", "#E7DDCE")])
    style.map("RMS.Treeview",
              background=[("selected", PRIMARY)],
              foreground=[("selected", "#FFFFFF")])

    style.configure("TCheckbutton", background=SURFACE, font=(FONT, 10))
    style.configure("Card.TFrame", background=SURFACE)
    style.configure("Vertical.TScrollbar", background="#E7DFD4",
                    troughcolor=BG, borderwidth=0, arrowsize=12)


# --------------------------------------------------------------------------- #
# message helpers (so call sites stay tidy)
# --------------------------------------------------------------------------- #
def info(parent, msg, title="Info"):       messagebox.showinfo(title, msg, parent=parent)
def error(parent, msg, title="Error"):     messagebox.showerror(title, msg, parent=parent)
def warn(parent, msg, title="Warning"):    messagebox.showwarning(title, msg, parent=parent)
def confirm(parent, msg, title="Confirm"): return messagebox.askyesno(title, msg, parent=parent)


def stat_card(parent, label, value, accent=PRIMARY):
    """A little metric tile for the overview screens."""
    card = tk.Frame(parent, bg=SURFACE, highlightbackground=BORDER,
                    highlightthickness=1)
    bar = tk.Frame(card, bg=accent, width=5)
    bar.pack(side="left", fill="y")
    inner = tk.Frame(card, bg=SURFACE, padx=16, pady=14)
    inner.pack(side="left", fill="both", expand=True)
    tk.Label(inner, text=str(value), bg=SURFACE, fg=TEXT,
             font=(FONT, 20, "bold")).pack(anchor="w")
    tk.Label(inner, text=label, bg=SURFACE, fg=TEXT_MUTED,
             font=(FONT, 10)).pack(anchor="w")
    return card


def section_header(parent, title, subtitle=""):
    f = tk.Frame(parent, bg=BG)
    tk.Label(f, text=title, bg=BG, fg=TEXT, font=(FONT, 17, "bold")).pack(anchor="w")
    if subtitle:
        tk.Label(f, text=subtitle, bg=BG, fg=TEXT_MUTED,
                 font=(FONT, 10)).pack(anchor="w", pady=(2, 0))
    return f


# --------------------------------------------------------------------------- #
# DataTable -- a friendly wrapper around ttk.Treeview
# --------------------------------------------------------------------------- #
class DataTable(tk.Frame):
    """columns = list of (key, heading, width). Rows are added as
    (domain_id, (value, value, ...)). selected_id() returns the domain id."""

    def __init__(self, master, columns, on_double=None, height=12):
        super().__init__(master, bg=SURFACE, highlightbackground=BORDER,
                         highlightthickness=1)
        keys = [c[0] for c in columns]
        self.tree = ttk.Treeview(self, columns=keys, show="headings",
                                 style="RMS.Treeview", selectmode="browse",
                                 height=height)
        for key, head, width in columns:
            anchor = "e" if key in ("price", "salary", "total", "spent",
                                    "points", "amount", "qty") else "w"
            self.tree.heading(key, text=head)
            self.tree.column(key, width=width, anchor=anchor, stretch=True)

        vsb = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        self.tree.tag_configure("odd", background=ROW_ALT)
        self.tree.tag_configure("even", background=SURFACE)
        self._ids: dict[str, str] = {}
        if on_double:
            self.tree.bind("<Double-1>", lambda e: self._fire(on_double))

    def _fire(self, cb):
        did = self.selected_id()
        if did is not None:
            cb(did)

    def set_rows(self, rows):
        self.tree.delete(*self.tree.get_children())
        self._ids.clear()
        for i, (domain_id, values) in enumerate(rows):
            tag = "odd" if i % 2 else "even"
            iid = self.tree.insert("", "end", values=values, tags=(tag,))
            self._ids[iid] = domain_id

    def selected_id(self):
        sel = self.tree.selection()
        return self._ids.get(sel[0]) if sel else None


# --------------------------------------------------------------------------- #
# FormDialog -- generic modal form built from a field spec
# --------------------------------------------------------------------------- #
class FormDialog(tk.Toplevel):
    """
    fields: list of dicts, each:
        {"key", "label", "type", "options"?, "default"?, "required"?}
      type in {"text","number","password","textarea","combo","check","multicheck"}

    After the dialog closes, `.result` is a dict of values, or None if cancelled.
    """

    def __init__(self, parent, title, fields, initial=None):
        super().__init__(parent)
        self.title(title)
        self.configure(bg=SURFACE)
        self.resizable(False, False)
        self.transient(parent)
        self.result = None
        self._fields = fields
        self._holders = {}
        initial = initial or {}

        wrap = tk.Frame(self, bg=SURFACE, padx=26, pady=22)
        wrap.pack(fill="both", expand=True)
        tk.Label(wrap, text=title, bg=SURFACE, fg=TEXT,
                 font=(FONT, 15, "bold")).grid(row=0, column=0, columnspan=2,
                                               sticky="w", pady=(0, 16))

        r = 1
        for f in fields:
            key, ftype = f["key"], f.get("type", "text")
            tk.Label(wrap, text=f["label"], bg=SURFACE, fg=TEXT_MUTED,
                     font=(FONT, 10)).grid(row=r, column=0, sticky="nw",
                                           pady=7, padx=(0, 16))
            init = initial.get(key, f.get("default", ""))

            if ftype in ("text", "number", "password"):
                var = tk.StringVar(value="" if init is None else str(init))
                ent = ttk.Entry(wrap, textvariable=var, width=30,
                                show="•" if ftype == "password" else "")
                ent.grid(row=r, column=1, sticky="ew", pady=7)
                self._holders[key] = (ftype, var)
                if r == 1:
                    ent.focus_set()

            elif ftype == "textarea":
                txt = tk.Text(wrap, width=30, height=3, font=(FONT, 10),
                              relief="solid", bd=1, highlightthickness=1,
                              highlightbackground=BORDER)
                txt.insert("1.0", "" if init is None else str(init))
                txt.grid(row=r, column=1, sticky="ew", pady=7)
                self._holders[key] = ("textarea", txt)

            elif ftype == "combo":
                opts = f.get("options", [])
                var = tk.StringVar(value=str(init) if init else (opts[0] if opts else ""))
                ttk.Combobox(wrap, textvariable=var, values=opts,
                             state="readonly", width=28).grid(
                                 row=r, column=1, sticky="ew", pady=7)
                self._holders[key] = ("combo", var)

            elif ftype == "check":
                var = tk.BooleanVar(value=bool(init) if init != "" else
                                    f.get("default", True))
                ttk.Checkbutton(wrap, variable=var).grid(
                    row=r, column=1, sticky="w", pady=7)
                self._holders[key] = ("check", var)

            elif ftype == "multicheck":
                box = tk.Frame(wrap, bg=SURFACE)
                box.grid(row=r, column=1, sticky="w", pady=7)
                sel = init if isinstance(init, (list, tuple)) else []
                vmap = {}
                for opt in f.get("options", []):
                    bv = tk.BooleanVar(value=opt in sel)
                    ttk.Checkbutton(box, text=opt.title(), variable=bv).pack(anchor="w")
                    vmap[opt] = bv
                self._holders[key] = ("multicheck", vmap)
            r += 1

        wrap.columnconfigure(1, weight=1)
        bar = tk.Frame(wrap, bg=SURFACE)
        bar.grid(row=r, column=0, columnspan=2, sticky="e", pady=(18, 0))
        ttk.Button(bar, text="Cancel", style="Ghost.TButton",
                   command=self._cancel).pack(side="right", padx=(8, 0))
        ttk.Button(bar, text="Save", style="Primary.TButton",
                   command=self._save).pack(side="right")

        self.bind("<Return>", lambda e: self._save())
        self.bind("<Escape>", lambda e: self._cancel())
        self.protocol("WM_DELETE_WINDOW", self._cancel)
        self._center(parent)
        self.grab_set()
        self.wait_window(self)

    # ----- internals ------------------------------------------------------ #
    def _collect(self) -> dict:
        out = {}
        for key, (ftype, holder) in self._holders.items():
            if ftype == "textarea":
                out[key] = holder.get("1.0", "end").strip()
            elif ftype == "check":
                out[key] = holder.get()
            elif ftype == "multicheck":
                out[key] = [o for o, bv in holder.items() if bv.get()]
            else:
                out[key] = holder.get().strip()
        return out

    def _save(self):
        data = self._collect()
        for f in self._fields:
            key, ftype = f["key"], f.get("type", "text")
            if f.get("required") and ftype not in ("check", "multicheck") and not data.get(key):
                error(self, f"{f['label']} is required.", "Missing field")
                return
            if ftype == "number" and data.get(key) != "":
                try:
                    float(data[key])
                except ValueError:
                    error(self, f"{f['label']} must be a number.", "Invalid number")
                    return
        for f in self._fields:                       # cast numbers
            if f.get("type") == "number" and data.get(f["key"]) != "":
                data[f["key"]] = float(data[f["key"]])
        self.result = data
        self.destroy()

    def _cancel(self):
        self.result = None
        self.destroy()

    def _center(self, parent):
        self.update_idletasks()
        w, h = self.winfo_reqwidth(), self.winfo_reqheight()
        try:
            px, py = parent.winfo_rootx(), parent.winfo_rooty()
            pw, ph = parent.winfo_width(), parent.winfo_height()
            x, y = px + (pw - w) // 2, py + (ph - h) // 2
        except tk.TclError:
            x = y = 120
        self.geometry(f"+{max(0, x)}+{max(0, y)}")


# --------------------------------------------------------------------------- #
# BaseDashboard -- sidebar + topbar + content chrome (shared by Admin/Employee)
# --------------------------------------------------------------------------- #
class BaseDashboard(tk.Frame):
    def __init__(self, master, app, system, user, brand_subtitle="Dashboard"):
        super().__init__(master, bg=BG)
        self.app = app
        self.system = system
        self.user = user
        self._nav = {}
        self._active = None
        self._build_chrome(brand_subtitle)

    def _build_chrome(self, subtitle):
        # ---- sidebar ---- #
        self.sidebar = tk.Frame(self, bg=SIDEBAR, width=216)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        tk.Label(self.sidebar, text="🍽  RMS", bg=SIDEBAR, fg=ACCENT,
                 font=(FONT, 19, "bold")).pack(anchor="w", padx=20, pady=(24, 2))
        tk.Label(self.sidebar, text=subtitle, bg=SIDEBAR, fg=TEXT_ON_DARK,
                 font=(FONT, 10)).pack(anchor="w", padx=20, pady=(0, 20))

        self.nav_area = tk.Frame(self.sidebar, bg=SIDEBAR)
        self.nav_area.pack(fill="x")

        # logout pinned to the bottom
        bottom = tk.Frame(self.sidebar, bg=SIDEBAR)
        bottom.pack(side="bottom", fill="x", pady=16, padx=14)
        ttk.Button(bottom, text="Log out", style="Ghost.TButton",
                   command=self.app.logout).pack(fill="x")

        # ---- main area ---- #
        main = tk.Frame(self, bg=BG)
        main.pack(side="left", fill="both", expand=True)

        self.topbar = tk.Frame(main, bg=SURFACE, height=66,
                               highlightbackground=BORDER, highlightthickness=1)
        self.topbar.pack(fill="x")
        self.topbar.pack_propagate(False)
        self.title_lbl = tk.Label(self.topbar, text="", bg=SURFACE, fg=TEXT,
                                  font=(FONT, 16, "bold"))
        self.title_lbl.pack(side="left", padx=24)

        chip = tk.Frame(self.topbar, bg=SURFACE)
        chip.pack(side="right", padx=20)
        tk.Label(chip, text=self.user.name, bg=SURFACE, fg=TEXT,
                 font=(FONT, 10, "bold")).pack(side="top", anchor="e")
        tk.Label(chip, text=self.user.role.title(), bg=SURFACE, fg=ACCENT,
                 font=(FONT, 9, "bold")).pack(side="top", anchor="e")

        self.content = tk.Frame(main, bg=BG)
        self.content.pack(fill="both", expand=True, padx=24, pady=20)

    def add_nav(self, key, label, command, icon="•"):
        btn = tk.Label(self.nav_area, text=f"   {icon}   {label}", bg=SIDEBAR,
                       fg=TEXT_ON_DARK, font=(FONT, 11), anchor="w",
                       padx=10, pady=11, cursor="hand2")
        btn.pack(fill="x")
        btn.bind("<Button-1>", lambda e: self.select(key))
        btn.bind("<Enter>", lambda e: self._hover(key, True))
        btn.bind("<Leave>", lambda e: self._hover(key, False))
        self._nav[key] = (btn, command)

    def _hover(self, key, on):
        if key == self._active:
            return
        self._nav[key][0].config(bg=SIDEBAR_HOVER if on else SIDEBAR)

    def select(self, key):
        if key not in self._nav:
            return
        if self._active and self._active in self._nav:
            self._nav[self._active][0].config(bg=SIDEBAR, fg=TEXT_ON_DARK)
        self._active = key
        btn, command = self._nav[key]
        btn.config(bg=SIDEBAR_ACTIVE, fg="#FFFFFF")
        self.clear_content()
        command()

    def clear_content(self):
        for w in self.content.winfo_children():
            w.destroy()

    def set_title(self, text):
        self.title_lbl.config(text=text)

    # convenient toolbar: search box + a Primary action button on the right
    def make_toolbar(self, parent, search_cb=None, action_label=None,
                     action_cb=None, placeholder="Search..."):
        bar = tk.Frame(parent, bg=BG)
        if search_cb is not None:
            var = tk.StringVar()
            ent = ttk.Entry(bar, textvariable=var, style="Search.TEntry", width=32)
            ent.pack(side="left", ipady=2)
            ent.insert(0, "")
            var.trace_add("write", lambda *_: search_cb(var.get()))
            bar._search_var = var
        if action_label and action_cb:
            ttk.Button(bar, text=action_label, style="Primary.TButton",
                       command=action_cb).pack(side="right")
        return bar
