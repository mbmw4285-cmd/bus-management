from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3, os
from functools import wraps
from datetime import datetime

APP_DIR=os.path.dirname(os.path.abspath(__file__))
DB=os.path.join(APP_DIR,"bus_management.db")
app=Flask(__name__)
app.secret_key=os.environ.get("SECRET_KEY","change-this-secret-key-before-deployment")

def db():
    con=sqlite3.connect(DB)
    con.row_factory=sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con

def init_db():
    con=db()
    con.executescript("""
    CREATE TABLE IF NOT EXISTS users(
      id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
      password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('admin','student','driver')),
      roll_no TEXT, department TEXT, year TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS buses(
      id INTEGER PRIMARY KEY AUTOINCREMENT, bus_number TEXT UNIQUE NOT NULL,
      registration_number TEXT, capacity INTEGER DEFAULT 40, driver_name TEXT,
      driver_phone TEXT, latitude REAL, longitude REAL, last_seen TEXT
    );
    CREATE TABLE IF NOT EXISTS routes(
      id INTEGER PRIMARY KEY AUTOINCREMENT, route_name TEXT NOT NULL, bus_id INTEGER,
      description TEXT, FOREIGN KEY(bus_id) REFERENCES buses(id) ON DELETE SET NULL
    );
    CREATE TABLE IF NOT EXISTS stops(
      id INTEGER PRIMARY KEY AUTOINCREMENT, route_id INTEGER NOT NULL, stop_name TEXT NOT NULL,
      latitude REAL NOT NULL, longitude REAL NOT NULL, arrival_time TEXT,
      FOREIGN KEY(route_id) REFERENCES routes(id) ON DELETE CASCADE
    );
    CREATE TABLE IF NOT EXISTS assignments(
      id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER NOT NULL UNIQUE,
      route_id INTEGER, stop_id INTEGER,
      FOREIGN KEY(student_id) REFERENCES users(id) ON DELETE CASCADE,
      FOREIGN KEY(route_id) REFERENCES routes(id) ON DELETE SET NULL,
      FOREIGN KEY(stop_id) REFERENCES stops(id) ON DELETE SET NULL
    );
    CREATE TABLE IF NOT EXISTS notifications(
      id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, message TEXT NOT NULL,
      created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    """)
    if not con.execute("SELECT id FROM users WHERE role='admin' LIMIT 1").fetchone():
        con.execute("INSERT INTO users(name,email,password_hash,role) VALUES(?,?,?,?)",
                    ("System Admin","admin@college.edu",generate_password_hash("Admin@123"),"admin"))
    if not con.execute("SELECT id FROM users WHERE role='student' LIMIT 1").fetchone():
        cur=con.execute("INSERT INTO users(name,email,password_hash,role,roll_no,department,year) VALUES(?,?,?,?,?,?,?)",
                    ("Demo Student","student@college.edu",generate_password_hash("Student@123"),"student","22CSE001","CSE","3rd Year"))
        sid=cur.lastrowid
        cur=con.execute("INSERT INTO buses(bus_number,registration_number,capacity,driver_name,driver_phone,latitude,longitude,last_seen) VALUES(?,?,?,?,?,?,?,?)",
                    ("BUS-01","TS 09 AB 1234",40,"Ramesh Kumar","9876543210",17.4399,78.4983,datetime.utcnow().isoformat()))
        bid=cur.lastrowid
        cur=con.execute("INSERT INTO routes(route_name,bus_id,description) VALUES(?,?,?)",("Uppal - College",bid,"Demo route for initial setup"))
        rid=cur.lastrowid
        stop=con.execute("INSERT INTO stops(route_id,stop_name,latitude,longitude,arrival_time) VALUES(?,?,?,?,?)",
                    (rid,"Uppal Metro Station",17.4010,78.5590,"08:00 AM"))
        con.execute("INSERT INTO stops(route_id,stop_name,latitude,longitude,arrival_time) VALUES(?,?,?,?,?)",
                    (rid,"Habsiguda",17.4130,78.5430,"08:15 AM"))
        con.execute("INSERT INTO assignments(student_id,route_id,stop_id) VALUES(?,?,?)",(sid,rid,stop.lastrowid))
    con.commit()
    con.close()

def login_required(fn):
    @wraps(fn)
    def wrapper(*args,**kwargs):
        if not session.get("user_id"): return redirect(url_for("login"))
        return fn(*args,**kwargs)
    return wrapper

def role_required(*roles):
    def deco(fn):
        @wraps(fn)
        def wrapper(*args,**kwargs):
            if not session.get("user_id"): return redirect(url_for("login"))
            if session.get("role") not in roles:
                flash("You don't have permission to access that page.","error")
                return redirect(url_for("dashboard"))
            return fn(*args,**kwargs)
        return wrapper
    return deco

@app.context_processor
def inject_user():
    return {"current_user":session}

@app.route("/")
def home():
    return redirect(url_for("dashboard") if session.get("user_id") else url_for("login"))

@app.route("/login",methods=["GET","POST"])
def login():
    if request.method=="POST":
        email=request.form.get("email","").strip().lower()
        password=request.form.get("password","")
        con=db(); user=con.execute("SELECT * FROM users WHERE email=?",(email,)).fetchone(); con.close()
        if user and check_password_hash(user["password_hash"],password):
            session.clear()
            session.update(user_id=user["id"],name=user["name"],role=user["role"],email=user["email"])
            return redirect(url_for("dashboard"))
        flash("Invalid email or password.","error")
    return render_template("login.html")

@app.route("/register",methods=["GET","POST"])
def register():
    if request.method=="POST":
        name=request.form.get("name","").strip(); email=request.form.get("email","").strip().lower()
        password=request.form.get("password",""); roll=request.form.get("roll_no","").strip()
        dept=request.form.get("department","").strip(); year=request.form.get("year","").strip()
        if not all([name,email,password,roll]):
            flash("Please complete all required fields.","error")
        else:
            try:
                con=db()
                cur=con.execute("INSERT INTO users(name,email,password_hash,role,roll_no,department,year) VALUES(?,?,?,?,?,?,?)",
                    (name,email,generate_password_hash(password),"student",roll,dept,year))
                con.execute("INSERT INTO assignments(student_id) VALUES(?)",(cur.lastrowid,))
                con.commit(); con.close()
                flash("Account created. Please sign in.","success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                flash("That email is already registered.","error")
    return render_template("register.html")

@app.route("/logout")
def logout():
    session.clear(); return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    con=db()
    if session["role"]=="admin":
        stats={t:con.execute(f"SELECT COUNT(*) n FROM {t}").fetchone()["n"] for t in ["users","buses","routes","stops"]}
        buses=con.execute("SELECT * FROM buses ORDER BY bus_number").fetchall()
        routes=con.execute("SELECT r.*,b.bus_number FROM routes r LEFT JOIN buses b ON b.id=r.bus_id ORDER BY r.id DESC").fetchall()
        stops=con.execute("SELECT s.*,r.route_name FROM stops s JOIN routes r ON r.id=s.route_id ORDER BY s.id DESC").fetchall()
        students=con.execute("SELECT u.*,r.route_name,s.stop_name FROM users u LEFT JOIN assignments a ON a.student_id=u.id LEFT JOIN routes r ON r.id=a.route_id LEFT JOIN stops s ON s.id=a.stop_id WHERE u.role='student' ORDER BY u.name").fetchall()
        notices=con.execute("SELECT * FROM notifications ORDER BY id DESC LIMIT 6").fetchall()
        con.close()
        return render_template("admin.html",stats=stats,buses=buses,routes=routes,stops=stops,students=students,notices=notices)
    if session["role"]=="driver":
        buses=con.execute("SELECT * FROM buses ORDER BY bus_number").fetchall()
        con.close(); return render_template("driver.html",buses=buses)
    info=con.execute("""SELECT u.*,a.route_id,a.stop_id,r.route_name,b.bus_number,b.driver_name,b.driver_phone,
        s.stop_name,s.latitude stop_lat,s.longitude stop_lon,s.arrival_time
        FROM users u LEFT JOIN assignments a ON a.student_id=u.id
        LEFT JOIN routes r ON r.id=a.route_id LEFT JOIN buses b ON b.id=r.bus_id
        LEFT JOIN stops s ON s.id=a.stop_id WHERE u.id=?""",(session["user_id"],)).fetchone()
    routes=con.execute("SELECT * FROM routes ORDER BY route_name").fetchall()
    stops=con.execute("SELECT s.*,r.route_name FROM stops s JOIN routes r ON r.id=s.route_id ORDER BY r.route_name,s.stop_name").fetchall()
    notices=con.execute("SELECT * FROM notifications ORDER BY id DESC LIMIT 5").fetchall()
    buses=con.execute("SELECT b.*,r.route_name FROM buses b LEFT JOIN routes r ON r.bus_id=b.id ORDER BY b.bus_number").fetchall()
    con.close()
    return render_template("student.html",info=info,routes=routes,stops=stops,notices=notices,buses=buses)

@app.route("/admin/bus",methods=["POST"])
@role_required("admin")
def save_bus():
    con=db(); bid=request.form.get("id")
    vals=(request.form["bus_number"].strip(),request.form.get("registration_number",""),request.form.get("capacity") or 40,request.form.get("driver_name",""),request.form.get("driver_phone",""))
    if bid:
        con.execute("UPDATE buses SET bus_number=?,registration_number=?,capacity=?,driver_name=?,driver_phone=? WHERE id=?",(*vals,bid))
    else:
        con.execute("INSERT INTO buses(bus_number,registration_number,capacity,driver_name,driver_phone) VALUES(?,?,?,?,?)",vals)
    con.commit(); con.close(); flash("Bus saved.","success"); return redirect(url_for("dashboard"))

@app.route("/admin/route",methods=["POST"])
@role_required("admin")
def save_route():
    con=db(); rid=request.form.get("id"); name=request.form["route_name"].strip()
    bus=request.form.get("bus_id") or None; desc=request.form.get("description","")
    if rid: con.execute("UPDATE routes SET route_name=?,bus_id=?,description=? WHERE id=?",(name,bus,desc,rid))
    else: con.execute("INSERT INTO routes(route_name,bus_id,description) VALUES(?,?,?)",(name,bus,desc))
    con.commit(); con.close(); flash("Route saved.","success"); return redirect(url_for("dashboard"))

@app.route("/admin/stop",methods=["POST"])
@role_required("admin")
def save_stop():
    con=db(); sid=request.form.get("id"); vals=(request.form["route_id"],request.form["stop_name"].strip(),request.form["latitude"],request.form["longitude"],request.form.get("arrival_time",""))
    if sid: con.execute("UPDATE stops SET route_id=?,stop_name=?,latitude=?,longitude=?,arrival_time=? WHERE id=?",(*vals,sid))
    else: con.execute("INSERT INTO stops(route_id,stop_name,latitude,longitude,arrival_time) VALUES(?,?,?,?,?)",vals)
    con.commit(); con.close(); flash("Stop saved.","success"); return redirect(url_for("dashboard"))

@app.route("/admin/delete/<kind>/<int:item_id>",methods=["POST"])
@role_required("admin")
def delete_item(kind,item_id):
    allowed={"bus":"buses","route":"routes","stop":"stops"}
    if kind not in allowed: return "Invalid item",400
    con=db(); con.execute(f"DELETE FROM {allowed[kind]} WHERE id=?",(item_id,)); con.commit(); con.close()
    flash(f"{kind.title()} deleted.","success"); return redirect(url_for("dashboard"))

@app.route("/admin/assign",methods=["POST"])
@role_required("admin")
def assign_student():
    con=db(); sid=request.form["student_id"]; rid=request.form.get("route_id") or None; stop=request.form.get("stop_id") or None
    con.execute("INSERT INTO assignments(student_id,route_id,stop_id) VALUES(?,?,?) ON CONFLICT(student_id) DO UPDATE SET route_id=excluded.route_id,stop_id=excluded.stop_id",(sid,rid,stop))
    con.commit(); con.close(); flash("Student transport assignment updated.","success"); return redirect(url_for("dashboard"))

@app.route("/admin/notification",methods=["POST"])
@role_required("admin")
def notification():
    con=db(); con.execute("INSERT INTO notifications(title,message) VALUES(?,?)",(request.form["title"],request.form["message"]))
    con.commit(); con.close(); flash("Announcement published.","success"); return redirect(url_for("dashboard"))

@app.route("/api/buses")
@login_required
def api_buses():
    con=db(); rows=con.execute("SELECT b.id,b.bus_number,b.latitude,b.longitude,b.last_seen,b.driver_name,r.route_name FROM buses b LEFT JOIN routes r ON r.bus_id=b.id").fetchall(); con.close()
    return jsonify([dict(x) for x in rows])

@app.route("/api/location",methods=["POST"])
@role_required("driver","admin")
def update_location():
    data=request.get_json(force=True); lat=data.get("latitude"); lon=data.get("longitude"); bus_id=data.get("bus_id")
    if lat is None or lon is None or not bus_id: return jsonify(error="Bus, latitude and longitude are required"),400
    try: lat=float(lat); lon=float(lon)
    except (TypeError,ValueError): return jsonify(error="Invalid coordinates"),400
    if not (-90<=lat<=90 and -180<=lon<=180): return jsonify(error="Coordinates out of range"),400
    con=db(); con.execute("UPDATE buses SET latitude=?,longitude=?,last_seen=? WHERE id=?",(lat,lon,datetime.utcnow().isoformat(),bus_id)); con.commit()
    changed=con.total_changes; con.close()
    return jsonify(success=bool(changed))

@app.route("/api/nearest")
@login_required
def nearest():
    try: lat=float(request.args["lat"]); lon=float(request.args["lon"])
    except (KeyError,ValueError): return jsonify(error="Location required"),400
    con=db(); rows=con.execute("""SELECT s.*,r.route_name,b.bus_number FROM stops s JOIN routes r ON r.id=s.route_id LEFT JOIN buses b ON b.id=r.bus_id""").fetchall(); con.close()
    import math
    result=[]
    for x in rows:
        d=6371*2*math.asin(math.sqrt(math.sin(math.radians(x["latitude"]-lat)/2)**2+math.cos(math.radians(lat))*math.cos(math.radians(x["latitude"]))*math.sin(math.radians(x["longitude"]-lon)/2)**2))
        item=dict(x); item["distance_km"]=round(d,2); result.append(item)
    result.sort(key=lambda x:x["distance_km"])
    return jsonify(result[:5])

# Initialize database when Gunicorn imports the app
init_db()
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
