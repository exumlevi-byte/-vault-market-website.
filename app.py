import os, sqlite3, secrets
from datetime import datetime, timezone
from functools import wraps
from flask import Flask, request, redirect, url_for, session, render_template, flash, abort
from werkzeug.security import check_password_hash, generate_password_hash

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("DATABASE_PATH", os.path.join(BASE, "vault_market.sqlite3"))
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "")
if not app.secret_key:
    raise RuntimeError("Set a long random SECRET_KEY environment variable before starting.")
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "true").lower() == "true",
    MAX_CONTENT_LENGTH=64 * 1024,
)

PACKAGES = [
    ("100K", "$2"), ("250K", "$4"), ("500K", "$6"),
    ("1M", "$10"), ("2M", "$20"),
]
EXTRAS = [("Switch", "$3"), ("FRT", "$4"), ("Binary", "$2")]
SELLERS = [
    ("48-Hour Seller", "$10", "48 hours"),
    ("Weekly Seller", "$25", "7 days"),
    ("Lifetime Seller", "$75", "Lifetime"),
]
DISCORD_URL = "https://discord.gg/b547YkQ3md"

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            discord TEXT NOT NULL, package TEXT NOT NULL, reason TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pending', created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            discord TEXT NOT NULL, item TEXT NOT NULL, listed_price TEXT NOT NULL,
            quantity INTEGER NOT NULL, details TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'New inquiry', created_at TEXT NOT NULL
        );
        """)
init_db()

def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_urlsafe(32)
    return session["_csrf"]

@app.context_processor
def inject_globals():
    return {"csrf": csrf_token(), "discord_url": DISCORD_URL,
            "packages": PACKAGES, "extras": EXTRAS, "sellers": SELLERS}

def verify_csrf():
    if request.form.get("_csrf") != session.get("_csrf"):
        abort(400, "Invalid form token. Refresh the page and try again.")

def admin_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("admin_login"))
        return fn(*args, **kwargs)
    return wrapped

@app.get("/")
def home():
    return render_template("index.html")

@app.post("/apply")
def apply():
    verify_csrf()
    discord = request.form.get("discord", "").strip()[:80]
    package = request.form.get("package", "").strip()[:100]
    reason = request.form.get("reason", "").strip()[:1000]
    allowed = {f"{n} — {p} / {d}" for n, p, d in SELLERS}
    if not discord or package not in allowed or not reason:
        flash("Please complete all application fields.", "error")
        return redirect(url_for("home") + "#apply")
    with db() as con:
        con.execute("INSERT INTO applications(discord,package,reason,created_at) VALUES(?,?,?,?)",
                    (discord, package, reason, datetime.now(timezone.utc).isoformat()))
    flash("Application received. Join Discord and open a ticket so the team can follow up.", "success")
    return redirect(url_for("home") + "#apply")

@app.post("/order")
def order():
    verify_csrf()
    discord = request.form.get("discord", "").strip()[:80]
    item = request.form.get("item", "").strip()[:80]
    price = request.form.get("listed_price", "").strip()[:20]
    quantity = request.form.get("quantity", "1").strip()
    details = request.form.get("details", "").strip()[:1000]
    valid = dict(PACKAGES + EXTRAS)
    if not discord or item not in valid or price != valid[item]:
        flash("Choose a listed package and enter your Discord username.", "error")
        return redirect(url_for("home") + "#checkout")
    try:
        qty = int(quantity)
        if not 1 <= qty <= 100:
            raise ValueError()
    except ValueError:
        flash("Quantity must be between 1 and 100.", "error")
        return redirect(url_for("home") + "#checkout")
    with db() as con:
        con.execute("INSERT INTO orders(discord,item,listed_price,quantity,details,created_at) VALUES(?,?,?,?,?,?)",
                    (discord, item, price, qty, details, datetime.now(timezone.utc).isoformat()))
    flash("Order inquiry received. Join Discord and open a ticket to confirm details.", "success")
    return redirect(url_for("home") + "#checkout")

@app.route("/owner/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        verify_csrf()
        password = os.environ.get("ADMIN_PASSWORD", "")
        if not password:
            flash("Owner login is not configured. Set ADMIN_PASSWORD on your hosting service.", "error")
        elif check_password_hash(generate_password_hash(password), request.form.get("password", "")):
            session.clear()
            session["admin"] = True
            return redirect(url_for("admin"))
        else:
            flash("Incorrect password.", "error")
    return render_template("login.html")

@app.post("/owner/logout")
@admin_required
def admin_logout():
    verify_csrf()
    session.clear()
    return redirect(url_for("home"))

@app.get("/owner")
@admin_required
def admin():
    with db() as con:
        apps = con.execute("SELECT * FROM applications ORDER BY id DESC").fetchall()
        orders = con.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
    return render_template("admin.html", apps=apps, orders=orders)

@app.post("/owner/application/<int:item_id>")
@admin_required
def update_application(item_id):
    verify_csrf()
    status = request.form.get("status")
    if status not in {"Pending", "Approved", "Denied"}:
        abort(400)
    with db() as con:
        con.execute("UPDATE applications SET status=? WHERE id=?", (status, item_id))
    return redirect(url_for("admin") + "#applications")

@app.post("/owner/order/<int:item_id>")
@admin_required
def update_order(item_id):
    verify_csrf()
    status = request.form.get("status")
    if status not in {"New inquiry", "Contacted", "Closed"}:
        abort(400)
    with db() as con:
        con.execute("UPDATE orders SET status=? WHERE id=?", (status, item_id))
    return redirect(url_for("admin") + "#orders")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
