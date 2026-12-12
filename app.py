import sqlite3
from flask import Flask, g, redirect, render_template, request, url_for, flash

DB_PATH = "expenses.db"

app = Flask(__name__)
app.secret_key = "dev-only-secret"


#opens one connection per request and reuses it
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row 
        g.db.execute("PRAGMA foreign_keys = ON")    #needed for foreign keys
    return g.db


@app.teardown_appcontext
def close_db(exception):
    db = g.pop("db", None)
    if db is not None:
        db.close()


#help build the dropdown options dynamically so anything that is added to categories or payment methods or tags will automatically
#show up instead of having to hardcode stuff
def load_lookups():
    db = get_db()
    return {
        "categories":      db.execute("SELECT id, name FROM Categories ORDER BY name").fetchall(),
        "payment_methods": db.execute("SELECT id, name FROM PaymentMethods ORDER BY name").fetchall(),
        "tags":            db.execute("SELECT id, name FROM Tags ORDER BY name").fetchall(),
    }

#reads the submitted add or edit form and converts each field to the right type
def read_expense_form():
    return {
        "expense_date":      request.form["expense_date"],
        "amount":            float(request.form["amount"]),
        "description":       request.form.get("description", "").strip(),
        "category_id":       int(request.form["category_id"]),
        "payment_method_id": int(request.form["payment_method_id"]),
        "tag_ids":           [int(t) for t in request.form.getlist("tag_ids")],
    }

@app.route("/")
def index():
    return redirect(url_for("list_expenses"))


@app.route("/expenses")
def list_expenses():
    rows = get_db().execute(
        """
        SELECT e.id, e.expense_date, e.amount, e.description,
               c.name AS category, p.name AS payment_method,
               GROUP_CONCAT(t.name, ', ') AS tags
        FROM Expenses e
        JOIN Categories c     ON e.category_id = c.id
        JOIN PaymentMethods p ON e.payment_method_id = p.id
        LEFT JOIN ExpenseTags et ON et.expense_id = e.id
        LEFT JOIN Tags t         ON t.id = et.tag_id
        GROUP BY e.id
        ORDER BY e.expense_date DESC, e.id DESC
        """
    ).fetchall()
    return render_template("expenses.html", expenses=rows)


@app.route("/expenses/new", methods=["GET", "POST"])
def create_expense():
    if request.method == "POST":
        f = read_expense_form()
        db = get_db()
        with db:
            cur = db.execute(
                "INSERT INTO Expenses (expense_date, amount, description, category_id, payment_method_id) "
                "VALUES (?, ?, ?, ?, ?)",
                (f["expense_date"], f["amount"], f["description"], f["category_id"], f["payment_method_id"]),
            )
            new_id = cur.lastrowid
            db.executemany(
                "INSERT INTO ExpenseTags (expense_id, tag_id) VALUES (?, ?)",
                [(new_id, t) for t in f["tag_ids"]],
            )
        flash("Expense added.")
        return redirect(url_for("list_expenses"))

    return render_template("expense_form.html", expense=None, selected_tags=[], **load_lookups())

@app.route("/expenses/<int:expense_id>/edit", methods=["GET", "POST"])
def edit_expense(expense_id):
    db = get_db()

    if request.method == "POST":
        f = read_expense_form()
        with db:
            db.execute(
                "UPDATE Expenses "
                "SET expense_date = ?, amount = ?, description = ?, category_id = ?, payment_method_id = ? "
                "WHERE id = ?",
                (f["expense_date"], f["amount"], f["description"],
                 f["category_id"], f["payment_method_id"], expense_id),
            )
            db.execute("DELETE FROM ExpenseTags WHERE expense_id = ?", (expense_id,))
            db.executemany(
                "INSERT INTO ExpenseTags (expense_id, tag_id) VALUES (?, ?)",
                [(expense_id, t) for t in f["tag_ids"]],
            )
        flash("Expense updated.")
        return redirect(url_for("list_expenses"))

    expense = db.execute("SELECT * FROM Expenses WHERE id = ?", (expense_id,)).fetchone()
    if expense is None:
        flash("Expense not found.")
        return redirect(url_for("list_expenses"))
    selected_tags = [r["tag_id"] for r in
                     db.execute("SELECT tag_id FROM ExpenseTags WHERE expense_id = ?", (expense_id,))]
    return render_template("expense_form.html", expense=expense, selected_tags=selected_tags, **load_lookups())

@app.route("/expenses/<int:expense_id>/delete", methods=["POST"])
def delete_expense(expense_id):
    db = get_db()
    with db:
        db.execute("DELETE FROM Expenses WHERE id = ?", (expense_id,))
    flash("Expense deleted.")
    return redirect(url_for("list_expenses"))


#converts a filter value to a number returns None if it's blank or invalid
def to_number(value, kind):
    try:
        return kind(value) if value != "" else None
    except ValueError:
        return None


@app.route("/report")
def report():
    args = request.args
    filters = {
        "start_date":        args.get("start_date", ""),
        "end_date":          args.get("end_date", ""),
        "category_id":       args.get("category_id", ""),
        "payment_method_id": args.get("payment_method_id", ""),
        "tag_id":            args.get("tag_id", ""),
        "min_amount":        args.get("min_amount", ""),
        "max_amount":        args.get("max_amount", ""),
    }

    # Build the WHERE clause from only the filters the user filled in.
    # The user's values go into params never directly into the SQL string.
    where, params = [], []
    category_id       = to_number(filters["category_id"], int)
    payment_method_id = to_number(filters["payment_method_id"], int)
    tag_id            = to_number(filters["tag_id"], int)
    min_amount        = to_number(filters["min_amount"], float)
    max_amount        = to_number(filters["max_amount"], float)

    if filters["start_date"]:
        where.append("e.expense_date >= ?"); params.append(filters["start_date"])
    if filters["end_date"]:
        where.append("e.expense_date <= ?"); params.append(filters["end_date"])
    if category_id is not None:
        where.append("e.category_id = ?"); params.append(category_id)
    if payment_method_id is not None:
        where.append("e.payment_method_id = ?"); params.append(payment_method_id)
    if min_amount is not None:
        where.append("e.amount >= ?"); params.append(min_amount)
    if max_amount is not None:
        where.append("e.amount <= ?"); params.append(max_amount)
    if tag_id is not None:
        where.append("EXISTS (SELECT 1 FROM ExpenseTags x WHERE x.expense_id = e.id AND x.tag_id = ?)")
        params.append(tag_id)
    where_sql = ("WHERE " + " AND ".join(where)) if where else ""

    db = get_db()

    #list of expenses matching the filter
    rows = db.execute(
        f"""
        SELECT e.id, e.expense_date, e.amount, e.description,
               c.name AS category, p.name AS payment_method,
               (SELECT GROUP_CONCAT(t.name, ', ')
                  FROM ExpenseTags et JOIN Tags t ON t.id = et.tag_id
                 WHERE et.expense_id = e.id) AS tags
        FROM Expenses e
        JOIN Categories c     ON e.category_id = c.id
        JOIN PaymentMethods p ON e.payment_method_id = p.id
        {where_sql}
        ORDER BY e.expense_date
        """,
        params,
    ).fetchall()

    #overall stats for the same filtered set
    stats = db.execute(
        f"""
        SELECT COUNT(*)      AS count,
               SUM(e.amount) AS total,
               AVG(e.amount) AS average,
               MIN(e.amount) AS smallest,
               MAX(e.amount) AS largest
        FROM Expenses e
        {where_sql}
        """,
        params,
    ).fetchone()

    #breaking down the same filtered set by category
    by_category = db.execute(
        f"""
        SELECT c.name AS category, COUNT(*) AS count, SUM(e.amount) AS total
        FROM Expenses e
        JOIN Categories c ON e.category_id = c.id
        {where_sql}
        GROUP BY c.name
        ORDER BY total DESC
        """,
        params,
    ).fetchall()

    return render_template("report.html", rows=rows, stats=stats, by_category=by_category,
                           filters=filters, **load_lookups())

if __name__ == "__main__":
    app.run(debug=True)