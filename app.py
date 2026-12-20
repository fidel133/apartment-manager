import os
from datetime import datetime
from flask import Flask, render_template_string, request, redirect, session, flash
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "my-super-secret-apartment-key-99")

# Connects to Supabase online, or saves locally on your phone right now
db_url = os.environ.get("DATABASE_URL", "sqlite:///apartments.db")
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql://", 1)

app.config["SQLALCHEMY_DATABASE_URI"] = db_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

# CHANGE THIS PASSWORD before putting online, or set OWNER_PASS on Render
ADMIN_PASS = os.environ.get("OWNER_PASS", "admin123")

class Tenant(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    unit = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    rent_total = db.Column(db.Integer, default=0)
    rent_paid = db.Column(db.Integer, default=0)
    water_total = db.Column(db.Integer, default=0)
    water_paid = db.Column(db.Integer, default=0)

class Activity(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.String(20), default=lambda: datetime.now().strftime("%d %b %Y"))
    unit = db.Column(db.String(20))
    desc = db.Column(db.String(250), nullable=False)
    cost = db.Column(db.Integer, default=0)

with app.app_context():
    db.create_all()

LOGIN_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Apartment Management System - Owner Portal</title>
    <meta name="google-site-verification" content="ToVepOg10BfMCO-LKR4HUpZOZoZ7pxVD-mmF8qKEU8c" />

    <meta name="google-site-verification" content="ToVep0g10BfMC0-LKR4HUpZ0Z0z7pxVD-mmF8qKEU8c" />
    <meta name="description" content="Online apartment management portal to track rent paid, due rent, water bills, and property maintenance.">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body { font-family: Arial, sans-serif; background: #0f172a; color: white; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; padding: 15px; }
        .card { background: white; color: #1e293b; padding: 25px; border-radius: 10px; width: 100%; max-width: 360px; box-shadow: 0 4px 15px rgba(0,0,0,0.3); }
        h2 { margin-top: 0; color: #0f172a; }
        p { color: #64748b; font-size: 14px; }
        input { width: 100%; padding: 12px; margin: 10px 0; border: 1px solid #cbd5e1; border-radius: 6px; box-sizing: border-box; font-size: 16px; }
        button { width: 100%; padding: 12px; background: #2563eb; color: white; border: none; border-radius: 6px; font-size: 16px; font-weight: bold; cursor: pointer; }
        .err { color: #dc2626; font-size: 14px; margin-bottom: 10px; }
    </style>
</head>
<body>
    <div class="card">
        <h2>Apartment Manager</h2>
        <p>Track rent paid, rent arrears, water bills, and maintenance records.</p>
        {% with msgs = get_flashed_messages() %}{% if msgs %}<div class="err">{{ msgs[0] }}</div>{% endif %}{% endwith %}
        <form method="POST" action="/login">
            <input type="password" name="password" placeholder="Enter Owner Password" required>
            <button type="submit">Open Records</button>
        </form>
    </div>
</body>
</html>
"""

DASH_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Apartment Records Dashboard</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body { font-family: Arial, sans-serif; background: #f1f5f9; margin: 0; padding: 15px; color: #1e293b; }
        .top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px; }
        .top a { background: #dc2626; color: white; padding: 8px 12px; border-radius: 5px; text-decoration: none; font-size: 13px; font-weight: bold; }
        .totals { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-bottom: 15px; }
        .tbox { background: white; padding: 12px; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }
        .tbox small { color: #64748b; display: block; font-size: 11px; text-transform: uppercase; }
        .tbox b { font-size: 16px; }
        .box { background: white; padding: 15px; border-radius: 8px; margin-bottom: 15px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); overflow-x: auto; }
        h3 { margin: 0 0 10px; font-size: 16px; }
        input { width: 100%; padding: 10px; margin: 5px 0 10px; border: 1px solid #cbd5e1; border-radius: 5px; box-sizing: border-box; }
        button { width: 100%; padding: 12px; background: #2563eb; color: white; border: none; border-radius: 5px; font-weight: bold; }
        table { width: 100%; border-collapse: collapse; font-size: 13px; margin-top: 10px; }
        th, td { padding: 8px; border-bottom: 1px solid #e2e8f0; text-align: left; }
        th { background: #f8fafc; }
        .due { color: #dc2626; font-weight: bold; }
        .paid { color: #16a34a; font-weight: bold; }
        .del { background: #ef4444; color: white; border: none; padding: 4px 8px; border-radius: 4px; width: auto; font-size: 11px; }
    </style>
</head>
<body>
    <div class="top">
        <h2 style="margin:0;">Apartment Records</h2>
        <a href="/logout">Logout</a>
    </div>

    <div class="totals">
        <div class="tbox"><small>Total Rent Paid</small><b class="paid">KES {{ "{:,}".format(r_paid) }}</b></div>
        <div class="tbox"><small>Total Rent Due</small><b class="due">KES {{ "{:,}".format(r_due) }}</b></div>
        <div class="tbox"><small>Total Water Paid</small><b class="paid">KES {{ "{:,}".format(w_paid) }}</b></div>
        <div class="tbox"><small>Total Water Due</small><b class="due">KES {{ "{:,}".format(w_due) }}</b></div>
    </div>

    <div class="box">
        <h3>+ Add / Update Tenant Rent & Water</h3>
        <form method="POST" action="/save_tenant">
            <input name="unit" placeholder="House / Unit No. (e.g. A1)" required>
            <input name="name" placeholder="Tenant Name" required>
            <input type="number" name="rent_total" placeholder="Monthly Rent (KES)" required>
            <input type="number" name="rent_paid" placeholder="Rent Paid (KES)" required>
            <input type="number" name="water_total" placeholder="Water Bill (KES)" required>
            <input type="number" name="water_paid" placeholder="Water Paid (KES)" required>
            <button type="submit">Save Tenant Record</button>
        </form>
    </div>

    <div class="box">
        <h3>Rent & Water Summary</h3>
        <table>
            <tr><th>Unit</th><th>Tenant</th><th>Rent Paid</th><th>Rent Due</th><th>Water Paid</th><th>Water Due</th><th></th></tr>
            {% for t in tenants %}
            <tr>
                <td><b>{{ t.unit }}</b></td>
                <td>{{ t.name }}</td>
                <td class="paid">{{ "{:,}".format(t.rent_paid) }}</td>
                <td class="due">{{ "{:,}".format(t.rent_total - t.rent_paid) }}</td>
                <td class="paid">{{ "{:,}".format(t.water_paid) }}</td>
                <td class="due">{{ "{:,}".format(t.water_total - t.water_paid) }}</td>
                <td><form method="POST" action="/del/{{ t.id }}"><button class="del">X</button></form></td>
            </tr>
            {% endfor %}
        </table>
    </div>

    <div class="box">
        <h3>+ Log Maintenance / Activity</h3>
        <form method="POST" action="/save_activity">
            <input name="unit" placeholder="Unit No. or General" required>
            <input name="desc" placeholder="What happened? (e.g. Repaired gate)" required>
            <input type="number" name="cost" placeholder="Cost in KES (0 if none)" value="0">
            <button type="submit" style="background:#16a34a;">Save Activity</button>
        </form>
        <table>
            <tr><th>Date</th><th>Unit</th><th>Activity</th><th>Cost</th></tr>
            {% for a in activities %}
            <tr><td>{{ a.date }}</td><td>{{ a.unit }}</td><td>{{ a.desc }}</td><td>{{ "{:,}".format(a.cost) }}</td></tr>
            {% endfor %}
        </table>
    </div>
</body>
</html>
"""

@app.route("/")
def index():
    if session.get("ok"):
        tenants = Tenant.query.order_by(Tenant.unit).all()
        activities = Activity.query.order_by(Activity.id.desc()).all()
        return render_template_string(
            DASH_HTML, tenants=tenants, activities=activities,
            r_paid=sum(t.rent_paid for t in tenants),
            r_due=sum(t.rent_total - t.rent_paid for t in tenants),
            w_paid=sum(t.water_paid for t in tenants),
            w_due=sum(t.water_total - t.water_paid for t in tenants)
        )
    return render_template_string(LOGIN_HTML)

@app.route("/login", methods=["POST"])
def login():
    if request.form.get("password") == ADMIN_PASS:
        session["ok"] = True
    else:
        flash("Wrong password!")
    return redirect("/")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

@app.route("/save_tenant", methods=["POST"])
def save_tenant():
    if not session.get("ok"): return redirect("/")
    unit = request.form["unit"].strip().upper()
    t = Tenant.query.filter_by(unit=unit).first() or Tenant(unit=unit)
    t.name = request.form["name"]
    t.rent_total = int(request.form["rent_total"])
    t.rent_paid = int(request.form["rent_paid"])
    t.water_total = int(request.form["water_total"])
    t.water_paid = int(request.form["water_paid"])
    db.session.add(t)
    db.session.commit()
    return redirect("/")

@app.route("/del/<int:tid>", methods=["POST"])
def delete_tenant(tid):
    if not session.get("ok"): return redirect("/")
    t = Tenant.query.get(tid)
    if t:
        db.session.delete(t)
        db.session.commit()
    return redirect("/")

@app.route("/save_activity", methods=["POST"])
def save_activity():
    if not session.get("ok"): return redirect("/")
    a = Activity(unit=request.form["unit"], desc=request.form["desc"], cost=int(request.form["cost"] or 0))



    db.session.add(a)
    db.session.commit()
    return redirect("/")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
