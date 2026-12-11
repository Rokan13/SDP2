import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox

from database import create_tables, db_connection, delete_solution as db_delete_solution
from user_management import register_user, login_user, _hash_password
from user_progress import get_user_cases, get_user_dashboard, filter_user_cases
from case_management import (get_all_cases, get_case_details, get_case_by_id, add_case, update_case,
                             delete_case, search_cases, filter_cases)
from suspect_statement import (add_suspect, update_suspect, delete_suspect, get_suspects_by_case,
                               add_statement, update_statement, delete_statement, get_statements_by_case)
from evidence import add_evidence, update_evidence, delete_evidence, get_evidence_by_case
from solve_case import submit_case_answer, get_solution, add_solution

try:
    from database import load_default_cases
except ImportError:
    load_default_cases = None

ADMIN_USERNAME, ADMIN_EMAIL, ADMIN_PASSWORD = "admin", "admin@caseclosed.com", "Admin@123"

BG, DARK, ACCENT = "#f4f1ea", "#2b2d42", "#8d0801"
FONT, FONT_BOLD = ("Segoe UI", 11), ("Segoe UI", 11, "bold")
FONT_TITLE, FONT_HEAD = ("Segoe UI", 22, "bold"), ("Segoe UI", 16, "bold")

CASE_FIELDS = [
    ("case_title", "Title:", "entry"),
    ("case_type", "Type:", "entry"),
    ("difficulty_level", "Difficulty:", "combo", ["Easy", "Medium", "Hard"]),
    ("location", "Location:", "entry"),
    ("incident_date", "Date:", "entry"),
    ("description", "Description:", "text"),
]


def ensure_default_admin():
    """Protibar start-e fixed admin account toiri kore ba tar password/role reset kore."""
    with db_connection() as conn:
        conn.execute("""
            INSERT INTO users (username, email, password_hash, role) VALUES (?, ?, ?, 'admin')
            ON CONFLICT(username) DO UPDATE SET password_hash = excluded.password_hash, role = 'admin'
        """, (ADMIN_USERNAME, ADMIN_EMAIL, _hash_password(ADMIN_PASSWORD)))


def load_case_parts(case_id):
    """User-er case page-er jonno case, suspects, statements, evidence alada alada function diye ane.
    Ager get_case_details-er moto-i dict return kore; case na thakle ValueError dey."""
    case = get_case_by_id(case_id)
    if case is None:
        raise ValueError("Case does not exist.")
    return {"case": case,
            "suspects": get_suspects_by_case(case_id),
            "statements": get_statements_by_case(case_id),
            "evidence": get_evidence_by_case(case_id)}


val = lambda v: "-" if v in (None, "") else str(v)
line = lambda label, value: [(f"{label}: ", "label"), (f"{value}\n", None)]


def blank_to_none(data, keys):
    for k in keys:
        data[k] = data.get(k) or None
    return data


def read_widget(w):
    return w.get("1.0", "end").strip() if isinstance(w, tk.Text) else w.get().strip()


def make_text(parent, height=10):
    box = ttk.Frame(parent)
    text = tk.Text(box, wrap="word", font=FONT, state="disabled", relief="flat",
                   bg="white", padx=14, pady=10, height=height)
    scroll = ttk.Scrollbar(box, command=text.yview)
    text.configure(yscrollcommand=scroll.set)
    for tag, cfg in [
        ("section", {"font": ("Segoe UI", 13, "bold"), "foreground": "white", "background": DARK}),
        ("title", {"font": ("Segoe UI", 13, "bold"), "foreground": DARK}),
        ("label", {"font": FONT_BOLD, "foreground": ACCENT}),
        ("good", {"font": FONT_BOLD, "foreground": "#1b7f3b"}),
        ("bad", {"font": FONT_BOLD, "foreground": "#b00020"}),
    ]:
        text.tag_configure(tag, **cfg)
    text.pack(side="left", fill="both", expand=True)
    scroll.pack(side="right", fill="y")
    return box, text


def write(text, parts):
    text.configure(state="normal")
    text.delete("1.0", "end")
    for content, tag in parts:
        text.insert("end", content, tag) if tag else text.insert("end", content)
    text.configure(state="disabled")


def case_parts(details, status):
    """User-er case detail page-er text."""
    c, suspects = details["case"], details["suspects"]
    parts = [(" CASE INFO \n\n", "section")]
    parts += (line("Title", c["case_title"]) + line("Type", c["case_type"]) + line("Description", c["description"])
              + line("Location", val(c.get("location"))) + line("Date", val(c.get("incident_date")))
              + line("Status", status) + [("\n", None), (f" SUSPECTS ({len(suspects)}) \n\n", "section")])
    if not suspects:
        parts.append(("No suspects added.\n", None))
    for s in suspects:
        parts += ([(f"{s['name']}\n", "title")] + line("Age", val(s.get("age")))
                  + line("Occupation", val(s.get("occupation"))) + line("Address", val(s.get("address"))) + [("\n", None)])
    parts.append((" STATEMENTS \n\n", "section"))
    if not details["statements"]:
        parts.append(("No statements recorded.\n\n", None))
    for st in details["statements"]:
        parts += ([(f"{st['suspect_name']}\n", "title")] + line("Statement", st["statement"])
                  + line("Alibi", val(st.get("alibi"))) + [("\n", None)])
    parts.append((" EVIDENCE \n\n", "section"))
    if not details["evidence"]:
        parts.append(("No evidence recorded.\n", None))
    for i, ev in enumerate(details["evidence"], 1):
        parts += [(f"{i}. ", "label"), (f"{val(ev.get('description'))}\n\n", None)]
    return parts


def build_fields(parent, fields, initial, w_entry=44, w_text=42, h_text=5):
    """(key, label, 'entry'|'text'|'combo', [options]) onujayi form fields grid-e boshay."""
    widgets = {}
    for row, (key, label, kind, *opt) in enumerate(fields):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="ne", padx=8, pady=5)
        if kind == "text":
            w = tk.Text(parent, width=w_text, height=h_text, font=FONT, wrap="word")
            w.insert("1.0", str(initial.get(key) or ""))
        elif kind == "combo":
            w = ttk.Combobox(parent, values=opt[0], state="readonly", width=40, font=FONT)
            w.set(initial.get(key) or opt[0][0])
        else:
            w = ttk.Entry(parent, width=w_entry, font=FONT)
            w.insert(0, str(initial.get(key) or ""))
        w.grid(row=row, column=1, sticky="w", pady=5)
        widgets[key] = w
    return widgets


def run_form(parent, title, fields, initial, action):
    """Popup form dekhay; Save-e action(data) chalay. Error hole message dekhiye abar form kholo."""
    while True:
        dlg = tk.Toplevel(parent)
        dlg.title(title)
        dlg.configure(bg=BG, padx=20, pady=16)
        dlg.transient(parent)
        dlg.resizable(False, False)
        widgets = build_fields(dlg, fields, initial or {})
        result = {}

        def save():
            result.update({k: read_widget(w) for k, w in widgets.items()})
            dlg.destroy()

        btns = ttk.Frame(dlg)
        btns.grid(row=len(fields), columnspan=2, pady=(14, 0))
        ttk.Button(btns, text="Save", style="Accent.TButton", command=save).pack(side="left", padx=6)
        ttk.Button(btns, text="Cancel", command=dlg.destroy).pack(side="left", padx=6)
        dlg.wait_visibility()
        dlg.grab_set()
        next(iter(widgets.values())).focus_set()
        parent.wait_window(dlg)

        if not result:
            return False
        try:
            action(result)
            return True
        except (ValueError, TypeError, sqlite3.IntegrityError) as err:
            messagebox.showwarning(title, str(err), parent=parent)
            initial = result


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("CaseClosed")
        self.geometry("960x680")
        self.minsize(820, 600)
        self.configure(bg=BG)

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background=BG)
        style.configure("TLabel", background=BG, font=FONT)
        style.configure("TButton", font=FONT, padding=8)
        style.configure("Accent.TButton", font=FONT_BOLD, padding=10, background=ACCENT, foreground="white")
        style.map("Accent.TButton", background=[("active", "#a30b02")])
        style.configure("TRadiobutton", background="white", font=FONT)
        style.configure("Treeview", font=FONT, rowheight=30)
        style.configure("Treeview.Heading", font=FONT_BOLD)

        self.user = None
        self.screen = ttk.Frame(self)
        self.screen.pack(fill="both", expand=True)
        self.show_welcome()

    def clear(self):
        for w in self.screen.winfo_children():
            w.destroy()

    def centered_card(self):
        self.clear()
        card = ttk.Frame(self.screen)
        card.place(relx=0.5, rely=0.5, anchor="center")
        return card

    def header(self, back_text, back_cmd, title):
        top = ttk.Frame(self.screen)
        top.pack(fill="x", padx=20, pady=(16, 6))
        ttk.Button(top, text=back_text, command=back_cmd).pack(side="left")
        ttk.Label(top, text=title, font=FONT_HEAD).pack(side="left", padx=20)
        return top

    def form_card(self, title, labels, masks, buttons, on_enter):
        """Login/Registration-er moto label+entry form. Entry-r StringVar list return kore."""
        card = self.centered_card()
        ttk.Label(card, text=title, font=FONT_HEAD).grid(row=0, columnspan=2, pady=(0, 20))
        vars_ = []
        for i, (label, mask) in enumerate(zip(labels, masks), 1):
            vars_.append(tk.StringVar())
            ttk.Label(card, text=label).grid(row=i, column=0, sticky="e", padx=8, pady=6)
            ent = ttk.Entry(card, textvariable=vars_[-1], show=mask, width=30, font=FONT)
            ent.grid(row=i, column=1, pady=6)
            if i == 1:
                ent.focus()
        ent.bind("<Return>", on_enter)
        row = ttk.Frame(card)
        row.grid(row=len(labels) + 1, columnspan=2, pady=(20, 0))
        for text, cmd, style in buttons:
            ttk.Button(row, text=text, style=style, command=cmd).pack(side="left", padx=6)
        return vars_

    # ---------------- Welcome / Registration / Login ----------------
    def show_welcome(self):
        self.user = None
        card = self.centered_card()
        ttk.Label(card, text="CaseClosed", font=FONT_TITLE, foreground=ACCENT).pack(pady=(0, 4))
        ttk.Label(card, text="Welcome, detective.", font=("Segoe UI", 13)).pack(pady=(0, 30))
        ttk.Button(card, text="Registration", width=24, command=self.show_register).pack(pady=8)
        ttk.Button(card, text="Login", width=24, command=self.show_login).pack(pady=8)

    def show_register(self):
        def submit(e=None):
            u, em, pw, cpw = vars_[0].get().strip(), vars_[1].get().strip(), vars_[2].get(), vars_[3].get()
            if not all([u, em, pw, cpw]):
                return messagebox.showwarning("Registration", "Please fill in all fields.")
            if "@" not in em or "." not in em.split("@")[-1]:
                return messagebox.showwarning("Registration", "Please enter a valid email.")
            if pw != cpw:
                return messagebox.showwarning("Registration", "Passwords do not match.")
            try:
                if register_user(u, em, pw):
                    messagebox.showinfo("Registration", "Account created! Please log in.")
                    self.show_login()
                else:
                    messagebox.showerror("Registration", "Username or email already exists.")
            except ValueError as err:
                messagebox.showwarning("Registration", str(err))

        vars_ = self.form_card("Registration", ["User Name:", "Email:", "New Pass:", "Confirm Pass:"],
                               ["", "", "*", "*"],
                               [("Submit", submit, "Accent.TButton"), ("Login", self.show_login, "TButton"),
                                ("Back", self.show_welcome, "TButton")], submit)

    def show_login(self):
        def login(e=None):
            u, p = vars_[0].get().strip(), vars_[1].get()
            if not u or not p:
                return messagebox.showwarning("Login", "Enter username and password.")
            user = login_user(u, p)
            if not user:
                return messagebox.showerror("Login", "Invalid username or password.")
            self.user = user
            self.show_admin_home() if user["role"] == "admin" else self.show_dashboard()

        vars_ = self.form_card("Login", ["User Name:", "Pass:"], ["", "*"],
                               [("Login", login, "Accent.TButton"), ("Back", self.show_welcome, "TButton")], login)

    # =====================================================================
    #                              USER SIDE
    # =====================================================================
    def show_dashboard(self):
        card = self.centered_card()
        ttk.Label(card, text=f"Welcome, {self.user['username']}", font=FONT_TITLE, foreground=ACCENT).pack(pady=(0, 6))
        s = get_user_dashboard(self.user["user_id"])
        ttk.Label(card, text=f"Total: {s['total_cases']}    Solved: {s['solved_cases']}    Unsolved: {s['unsolved_cases']}",
                  font=("Segoe UI", 12)).pack(pady=(0, 28))
        for label, mode in [("View all cases", "all"), ("Solved case", "Solved"), ("Unsolved case", "Unsolved")]:
            ttk.Button(card, text=label, width=28, command=lambda m=mode: self.show_cases(m)).pack(pady=7)
        ttk.Button(card, text="Log out", width=28, command=self.show_welcome).pack(pady=(22, 0))

    def show_cases(self, mode="all"):
        self.clear()
        self.header("< Dashboard", self.show_dashboard,
                    {"all": "All Cases", "Solved": "Solved Cases", "Unsolved": "Unsolved Cases"}[mode])

        filters = ttk.Frame(self.screen)
        filters.pack(fill="x", padx=20, pady=6)
        t_var, d_var, s_var = tk.StringVar(value="All"), tk.StringVar(value="All"), tk.StringVar(value="All")
        types = ["All"] + sorted({c["case_type"] for c in filter_user_cases(self.user["user_id"])})
        combos = [("Type:", t_var, types), ("Difficulty:", d_var, ["All", "Easy", "Medium", "Hard"])]
        if mode == "all":
            combos.append(("Status:", s_var, ["All", "Solved", "Unsolved"]))
        for label, var, values in combos:
            ttk.Label(filters, text=label).pack(side="left")
            ttk.Combobox(filters, textvariable=var, state="readonly", width=16 if label == "Type:" else 10,
                         values=values).pack(side="left", padx=(4, 14))

        tree = ttk.Treeview(self.screen, columns=("id", "title", "type", "diff", "status"), show="headings", selectmode="browse")
        for key, label, width in [("id", "Case ID", 80), ("title", "Case Title", 320), ("type", "Type", 150),
                                  ("diff", "Difficulty", 100), ("status", "Status", 100)]:
            tree.heading(key, text=label)
            tree.column(key, width=width, anchor="w")
        tree.tag_configure("Solved", foreground="#1b7f3b")
        tree.tag_configure("Unsolved", foreground="#b00020")
        tree.pack(fill="both", expand=True, padx=20, pady=8)

        def load():
            pick = lambda var: None if var.get() == "All" else var.get()
            try:
                cases = filter_user_cases(self.user["user_id"], case_type=pick(t_var),
                                          status=pick(s_var) if mode == "all" else mode,
                                          difficulty_level=pick(d_var))
            except ValueError as err:
                return messagebox.showerror("Cases", str(err))
            tree.delete(*tree.get_children())
            for c in cases:
                tree.insert("", "end", iid=c["case_id"], tags=(c["status"],),
                            values=(c["case_id"], c["case_title"], c["case_type"], c["difficulty_level"], c["status"]))

        def open_case(e=None):
            sel = tree.selection()
            if sel:
                self.show_case_detail(sel[0], mode)
            else:
                messagebox.showinfo("Cases", "Please select a case first.")

        ttk.Button(filters, text="Apply", command=load).pack(side="left")
        tree.bind("<Double-1>", open_case)
        bottom = ttk.Frame(self.screen)
        bottom.pack(fill="x", padx=20, pady=(0, 16))
        ttk.Label(bottom, text="Double-click a case or select it and press Open.").pack(side="left")
        ttk.Button(bottom, text="Open Case", style="Accent.TButton", command=open_case).pack(side="right")
        load()

    def show_case_detail(self, case_id, mode="all"):
        self.clear()
        try:
            details = load_case_parts(case_id)
        except ValueError as err:
            messagebox.showerror("Case", str(err))
            return self.show_cases(mode)
        suspects = details["suspects"]
        self.header("< Back to cases", lambda: self.show_cases(mode), details["case"]["case_title"])

        bottom = ttk.Frame(self.screen)
        bottom.pack(side="bottom", fill="x", padx=20, pady=(6, 16))
        sol_box, sol_text = make_text(bottom, height=7)
        box, main_text = make_text(self.screen)
        box.pack(fill="both", expand=True, padx=20, pady=6)

        def fill_page():
            status = next((r["status"] for r in get_user_cases(self.user["user_id"]) if r["case_id"] == case_id), "Unsolved")
            write(main_text, case_parts(details, status))

        def choose_suspect():
            if not suspects:
                return messagebox.showinfo("Choose suspect", "This case has no suspects yet. The admin needs to add them first.")
            if getattr(self, "_suspect_dlg", None) is not None and self._suspect_dlg.winfo_exists():
                self._suspect_dlg.lift()
                return
            dlg = tk.Toplevel(self)
            self._suspect_dlg = dlg
            dlg.title("Choose suspect")
            dlg.configure(bg="white", padx=24, pady=18)
            dlg.transient(self)
            dlg.resizable(False, False)
            ttk.Label(dlg, text="Who is the culprit?", font=FONT_HEAD, background="white").pack(anchor="w", pady=(0, 10))
            choice = tk.IntVar(value=0)
            for s in suspects:
                ttk.Radiobutton(dlg, text=s["name"], value=s["suspect_id"], variable=choice).pack(anchor="w", pady=4)

            def confirm():
                if choice.get() <= 0:
                    return messagebox.showinfo("Choose suspect", "Please select a suspect.", parent=dlg)
                try:
                    res = submit_case_answer(self.user["user_id"], case_id, choice.get())
                except ValueError as err:
                    return messagebox.showerror("Choose suspect", str(err), parent=dlg)
                picked = next(s["name"] for s in suspects if s["suspect_id"] == choice.get())
                dlg.destroy()
                parts = ([("Right! You solved the case.\n\n", "good")] if res["is_correct"]
                         else [("Wrong! ", "bad"), (f"You chose {picked}.\n\n", None)])
                parts += line("Right answer (real culprit)", res["culprit_name"]) + line("Why", res["explanation"])
                sol_box.pack(fill="x", pady=(10, 0))
                write(sol_text, parts)
                fill_page()

            btns = ttk.Frame(dlg)
            btns.pack(anchor="e", pady=(14, 0))
            ttk.Button(btns, text="Submit", style="Accent.TButton", command=confirm).pack(side="left", padx=4)
            ttk.Button(btns, text="Cancel", command=dlg.destroy).pack(side="left", padx=4)

            # dialog ta main page er dan (right) side-e boshbe, jate suspect list dekha jay
            self.update_idletasks()
            dlg.update_idletasks()
            x = self.winfo_rootx() + self.winfo_width() - dlg.winfo_reqwidth() - 40
            y = self.winfo_rooty() + max(80, (self.winfo_height() - dlg.winfo_reqheight()) // 2)
            dlg.geometry(f"+{x}+{y}")
            dlg.lift()

        ttk.Button(bottom, text="Choose suspect", style="Accent.TButton", command=choose_suspect).pack(anchor="w")
        fill_page()

    # =====================================================================
    #                              ADMIN SIDE
    # =====================================================================
    def show_admin_home(self):
        card = self.centered_card()
        ttk.Label(card, text="Admin Panel", font=FONT_TITLE, foreground=ACCENT).pack(pady=(0, 6))
        ttk.Label(card, text=f"Welcome, {self.user['username']}", font=("Segoe UI", 12)).pack(pady=(0, 28))
        ttk.Button(card, text="Manage Case", width=28, command=lambda: self.show_admin_cases("all")).pack(pady=7)
        ttk.Button(card, text="Log out", width=28, command=self.show_welcome).pack(pady=(22, 0))

    def show_admin_cases(self, mode="all"):
        """Case list: + Add Case, protita row-te Edit / Delete (double-click-e Edit)."""
        self.clear()
        top = self.header("< Admin Home", self.show_admin_home, "Manage Cases")
        ttk.Button(top, text="+ Add Case", style="Accent.TButton", command=lambda: open_editor()).pack(side="right")
        hint = {"add": "Use the '+ Add Case' button to create a new case.",
                "update": "Click 'Edit' on a case to update it.",
                "delete": "Click 'Delete' on a case to remove it."}.get(mode, "Click 'Edit' or 'Delete' on a row.")
        ttk.Label(self.screen, text=hint).pack(anchor="w", padx=20)

        # Search + Type + Difficulty filter (search_cases / filter_cases)
        bar = ttk.Frame(self.screen)
        bar.pack(fill="x", padx=20, pady=(6, 0))
        q_var, t_var, d_var = tk.StringVar(), tk.StringVar(value="All"), tk.StringVar(value="All")
        ttk.Label(bar, text="Search:").pack(side="left")
        search_entry = ttk.Entry(bar, textvariable=q_var, width=24)
        search_entry.pack(side="left", padx=(4, 14))
        ttk.Label(bar, text="Type:").pack(side="left")
        type_cb = ttk.Combobox(bar, textvariable=t_var, state="readonly", width=16, values=["All"])
        type_cb.pack(side="left", padx=(4, 14))
        ttk.Label(bar, text="Difficulty:").pack(side="left")
        ttk.Combobox(bar, textvariable=d_var, state="readonly", width=10,
                     values=["All", "Easy", "Medium", "Hard"]).pack(side="left", padx=(4, 14))
        ttk.Button(bar, text="Apply", command=lambda: load()).pack(side="left")
        ttk.Button(bar, text="Clear", command=lambda: clear_filters()).pack(side="left", padx=(6, 0))

        cols = [("no", "No", 50, "center"), ("id", "Case ID", 80, "w"), ("title", "Case Title", 300, "w"),
                ("type", "Type", 140, "w"), ("diff", "Difficulty", 90, "w"),
                ("edit", "", 80, "center"), ("delete", "", 90, "center")]
        tree = ttk.Treeview(self.screen, columns=[c[0] for c in cols], show="headings", selectmode="browse")
        for key, label, width, anchor in cols:
            tree.heading(key, text=label)
            tree.column(key, width=width, anchor=anchor)
        tree.pack(fill="both", expand=True, padx=20, pady=8)

        def load():
            all_cases = get_all_cases()
            type_cb["values"] = ["All"] + sorted({c["case_type"] for c in all_cases})
            if t_var.get() not in type_cb["values"]:      # oi type-er case ar nei (delete/edit-er pore)
                t_var.set("All")
            pick = lambda var: None if var.get() == "All" else var.get()
            try:
                found = {c["case_id"] for c in search_cases(q_var.get())}
                found &= {c["case_id"] for c in filter_cases(pick(t_var), pick(d_var))}
            except ValueError as err:
                return messagebox.showerror("Cases", str(err))
            tree.delete(*tree.get_children())
            for i, c in enumerate([c for c in all_cases if c["case_id"] in found], 1):
                tree.insert("", "end", iid=c["case_id"], values=(
                    i, c["case_id"], c["case_title"], c["case_type"], c["difficulty_level"], "✎ Edit", "✖ Delete"))

        def clear_filters():
            q_var.set("")
            t_var.set("All")
            d_var.set("All")
            load()

        search_entry.bind("<Return>", lambda e: load())

        def open_editor(case_id=None):
            if self.case_editor(case_id):
                load()

        def remove(case_id):
            if messagebox.askyesno("Delete Case", f"Delete case {case_id} with all its suspects, statements and evidence?"):
                try:
                    delete_case(case_id)
                except (ValueError, sqlite3.IntegrityError) as err:
                    messagebox.showerror("Delete Case", str(err))
                load()

        def cell(e):
            if tree.identify("region", e.x, e.y) == "cell":
                return tree.identify_row(e.y), tree.identify_column(e.x)
            return None, None

        def on_click(e):
            row, col = cell(e)
            if row and col == "#6":
                open_editor(row)
            elif row and col == "#7":
                remove(row)

        tree.bind("<Button-1>", on_click)
        load()
        if mode == "add":
            self.after(150, open_editor)

    def case_editor(self, case_id=None):
        """Add ar Update-er ek-i form: Case Info | Suspects | Statements | Evidence | Solution.
        Save-e shob ekshathe save hoy. Save hole True return kore."""
        is_new = case_id is None
        info = {"difficulty_level": "Medium"}
        suspects, statements, evidence = [], [], []
        solution = {"culprit": None, "explanation": ""}

        if not is_new:
            try:
                details = get_case_details(case_id)
            except ValueError as err:
                messagebox.showerror("Case", str(err))
                return False
            info = dict(details["case"])
            suspects = [dict(s) for s in details["suspects"]]
            by_id = {s["suspect_id"]: s for s in suspects}
            statements = [{"id": st["statement_id"], "suspect": by_id[st["suspect_id"]], "statement": st["statement"],
                           "alibi": st.get("alibi"), "statement_date": st.get("statement_date")}
                          for st in details["statements"]]
            evidence = [dict(ev) for ev in details["evidence"]]
            sol = get_solution(case_id)
            if sol:
                solution = {"culprit": by_id.get(sol["culprit_id"]), "explanation": sol["explanation"]}

        # save-er somoy delete detect korar jonno database-er ager id gulo
        old = {"s": {s["suspect_id"] for s in suspects}, "st": {st["id"] for st in statements},
               "e": {e["evidence_id"] for e in evidence}}

        dlg = tk.Toplevel(self)
        dlg.title("Add Case" if is_new else f"Update Case {case_id}")
        dlg.geometry("900x640")
        dlg.configure(bg=BG)
        dlg.transient(self)
        bottom = ttk.Frame(dlg)
        bottom.pack(side="bottom", fill="x", padx=14, pady=12)
        nb = ttk.Notebook(dlg)
        nb.pack(fill="both", expand=True, padx=14, pady=(12, 0))

        reloaders = []
        suspect_labels = lambda: [f"{i + 1}. {s['name']}" for i, s in enumerate(suspects)]
        suspect_from = lambda label: suspects[int(label.split(".")[0]) - 1]

        # ---- Tab 1: Case Info ----
        tab = ttk.Frame(nb)
        nb.add(tab, text="1. Case Info")
        widgets = build_fields(tab, [("case_id", "Case ID:", "entry")] + CASE_FIELDS, info, 60, 70, 8)
        if not is_new:
            widgets["case_id"].configure(state="readonly")

        # ---- Suspects / Statements / Evidence: ek-i list-tab function ----
        def list_tab(title, columns, items, row_fn, fields, prep, name, add_fields=None, build=None, on_remove=None, note=""):
            frame = ttk.Frame(nb)
            nb.add(frame, text=title)
            btns = ttk.Frame(frame)
            btns.pack(side="bottom", fill="x", padx=8, pady=8)
            columns = list(columns) + [("edit", "", 70), ("delete", "", 80)]
            tree = ttk.Treeview(frame, columns=[c[0] for c in columns], show="headings", selectmode="browse")
            for key, label, width in columns:
                tree.heading(key, text=label)
                tree.column(key, width=width, anchor="w")
            tree.pack(fill="both", expand=True, padx=8, pady=8)

            def reload():
                tree.delete(*tree.get_children())
                for i, item in enumerate(items):
                    tree.insert("", "end", iid=str(i), values=(i + 1,) + tuple(row_fn(item)) + ("✎ Edit", "✖ Delete"))

            def add():
                f = add_fields() if add_fields else fields
                if f:
                    run_form(dlg, f"Add {name}", f, None, lambda d: items.append(build(d) if build else prep(d)))

            def edit(i):
                run_form(dlg, f"Edit {name}", fields, items[i], lambda d: items[i].update(prep(d)))

            def remove(i):
                if messagebox.askyesno(f"Delete {name}", f"Delete this {name.lower()}?{note}", parent=dlg):
                    removed = items.pop(i)
                    if on_remove:
                        on_remove(removed)

            def act(fn, need_selection):
                sel = tree.selection()
                if need_selection and not sel:
                    return messagebox.showinfo("Select", "Please select a row first.", parent=dlg)
                fn(int(sel[0])) if need_selection else fn()
                dlg.grab_set()
                for r in reloaders:
                    r()

            ttk.Button(btns, text="Add", style="Accent.TButton", command=lambda: act(add, False)).pack(side="left", padx=(0, 8))

            def on_click(e):
                row = tree.identify_row(e.y)
                col = tree.identify_column(e.x)
                if row and tree.identify("region", e.x, e.y) == "cell" and col in (f"#{len(columns) - 1}", f"#{len(columns)}"):
                    tree.selection_set(row)
                    act(edit if col == f"#{len(columns) - 1}" else remove, True)

            tree.bind("<Button-1>", on_click)
            reloaders.append(reload)
            reload()

        def sus_prep(d):
            if not d["name"]:
                raise ValueError("Suspect name is required.")
            if d["age"] and not d["age"].isdigit():
                raise ValueError("Age must be a number.")
            d["age"] = int(d["age"]) if d["age"] else None
            return blank_to_none(d, ("occupation", "address"))

        def sus_removed(s):
            statements[:] = [st for st in statements if st["suspect"] is not s]
            if solution["culprit"] is s:
                solution["culprit"] = None

        list_tab("2. Suspects",
                 [("no", "No", 50), ("name", "Name", 220), ("age", "Age", 70), ("occ", "Occupation", 200), ("addr", "Address", 280)],
                 suspects, lambda s: (s["name"], val(s.get("age")), val(s.get("occupation")), val(s.get("address"))),
                 [("name", "Name:", "entry"), ("age", "Age:", "entry"),
                  ("occupation", "Occupation:", "entry"), ("address", "Address:", "entry")],
                 sus_prep, "Suspect", on_remove=sus_removed, note=" Its statements will be deleted too.")

        st_fields = [("statement", "Statement:", "text"), ("alibi", "Alibi:", "entry"), ("statement_date", "Date:", "entry")]

        def st_prep(d):
            if not d["statement"]:
                raise ValueError("Statement is required.")
            return blank_to_none({k: d[k] for k in ("statement", "alibi", "statement_date")}, ("alibi", "statement_date"))

        def st_add_fields():
            if suspects:
                return [("suspect", "Suspect:", "combo", suspect_labels())] + st_fields
            messagebox.showinfo("Statements", "Add a suspect first (Suspects tab).", parent=dlg)

        list_tab("3. Statements",
                 [("no", "No", 50), ("suspect", "Suspect", 160), ("statement", "Statement", 340),
                  ("alibi", "Alibi", 200), ("date", "Date", 90)],
                 statements, lambda st: (st["suspect"]["name"], val(st["statement"])[:60],
                                         val(st.get("alibi")), val(st.get("statement_date"))),
                 st_fields, st_prep, "Statement", add_fields=st_add_fields,
                 build=lambda d: {"suspect": suspect_from(d["suspect"]), **st_prep(d)})

        def ev_prep(d):
            if not d["evidence_name"]:
                raise ValueError("Evidence name is required.")
            return blank_to_none(d, ("evidence_type", "description", "collected_date"))

        list_tab("4. Evidence",
                 [("no", "No", 50), ("name", "Name", 200), ("type", "Type", 130),
                  ("desc", "Description", 340), ("date", "Date", 100)],
                 evidence, lambda e: (e["evidence_name"], val(e.get("evidence_type")),
                                      val(e.get("description"))[:60], val(e.get("collected_date"))),
                 [("evidence_name", "Name:", "entry"), ("evidence_type", "Type:", "entry"),
                  ("description", "Description:", "text"), ("collected_date", "Collected date:", "entry")],
                 ev_prep, "Evidence")

        # ---- Tab 5: Solution ----
        sol_tab = ttk.Frame(nb)
        nb.add(sol_tab, text="5. Solution")
        ttk.Label(sol_tab, text="Real culprit:").grid(row=0, column=0, sticky="ne", padx=10, pady=8)
        culprit_cb = ttk.Combobox(sol_tab, state="readonly", width=40, font=FONT)
        culprit_cb.grid(row=0, column=1, sticky="w", pady=8)
        ttk.Label(sol_tab, text="Explanation:").grid(row=1, column=0, sticky="ne", padx=10, pady=8)
        expl = tk.Text(sol_tab, width=70, height=10, font=FONT, wrap="word")
        expl.insert("1.0", solution["explanation"])
        expl.grid(row=1, column=1, sticky="w", pady=8)

        def refresh_culprit():
            culprit_cb.configure(values=suspect_labels())
            labels = [f"{i + 1}. {s['name']}" for i, s in enumerate(suspects) if s is solution["culprit"]]
            solution["culprit"] = solution["culprit"] if labels else None
            culprit_cb.set(labels[0] if labels else "")

        culprit_cb.bind("<<ComboboxSelected>>", lambda e: solution.update(culprit=suspect_from(culprit_cb.get())))
        reloaders.append(refresh_culprit)
        refresh_culprit()

        # ---- Save ----
        saved = {"ok": False}

        def write_children(cid, explanation):
            if not is_new:
                db_delete_solution(cid)   # age solution soraite hobe, noile culprit delete kora jay na
                for sid in old["s"] - {s["suspect_id"] for s in suspects if "suspect_id" in s}:
                    delete_suspect(sid)
                for stid in old["st"] - {st["id"] for st in statements if "id" in st}:
                    delete_statement(stid)
                for eid in old["e"] - {e["evidence_id"] for e in evidence if "evidence_id" in e}:
                    delete_evidence(eid)
            ids = {}
            for s in suspects:
                data = {k: s.get(k) for k in ("name", "age", "occupation", "address")}
                if "suspect_id" in s:
                    update_suspect(s["suspect_id"], data)
                    ids[id(s)] = s["suspect_id"]
                else:
                    ids[id(s)] = add_suspect(cid, data)
            for st in statements:
                data = {k: st.get(k) for k in ("statement", "alibi", "statement_date")}
                if "id" in st:
                    update_statement(st["id"], data)
                else:
                    add_statement(ids[id(st["suspect"])], data)
            for e in evidence:
                data = {k: e.get(k) for k in ("evidence_name", "evidence_type", "description", "collected_date")}
                if "evidence_id" in e:
                    update_evidence(e["evidence_id"], data)
                else:
                    add_evidence(cid, data)
            if solution["culprit"] is not None:
                add_solution(cid, ids[id(solution["culprit"])], explanation)

        def save():
            case_info = blank_to_none({k: read_widget(w) for k, w in widgets.items()}, ("location", "incident_date"))
            explanation = expl.get("1.0", "end").strip()
            if bool(solution["culprit"]) != bool(explanation):
                nb.select(sol_tab)
                return messagebox.showwarning("Solution", "Please choose the real culprit and write the explanation.", parent=dlg)
            if solution["culprit"] is None and not messagebox.askyesno(
                    "No solution", "No solution added. Users will not be able to submit an answer "
                                   "for this case.\n\nSave anyway?", parent=dlg):
                return
            try:
                cid = add_case(case_info) if is_new else case_id
                if not is_new:
                    update_case(cid, case_info)
            except (ValueError, TypeError) as err:
                nb.select(0)
                return messagebox.showwarning("Case", str(err), parent=dlg)
            try:
                write_children(cid, explanation)
            except (ValueError, TypeError, sqlite3.IntegrityError) as err:
                if is_new:
                    try:
                        delete_case(cid)      # adha-save case rakhbo na
                    except (ValueError, sqlite3.IntegrityError):
                        pass
                    return messagebox.showerror("Save failed", str(err), parent=dlg)
                messagebox.showerror("Save failed", f"{err}\n\nSome changes may have been saved. "
                                                    "Please reopen the case to check.", parent=dlg)
            saved["ok"] = True
            dlg.destroy()

        ttk.Button(bottom, text="Save", style="Accent.TButton", command=save).pack(side="left", padx=(0, 8))
        ttk.Button(bottom, text="Cancel", command=dlg.destroy).pack(side="left")
        dlg.wait_visibility()
        dlg.grab_set()
        self.wait_window(dlg)
        return saved["ok"]


if __name__ == "__main__":
    create_tables()
    ensure_default_admin()
    if load_default_cases:
        load_default_cases()
    App().mainloop()