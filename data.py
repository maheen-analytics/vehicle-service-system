import sqlite3                              # needed to catch the "plate already exists" error
import pandas as pd                         # turns database rows into neat tables (came with Streamlit)
from database import get_connection         # reuse the database opener

# ---------- CUSTOMERS ----------

def add_customer(name, phone, email, username=None):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO customers (name, phone, email, username) VALUES (?, ?, ?, ?)",  # username links to the login account
        (name, phone, email, username)
    )
    conn.commit()
    conn.close()

def get_customers():
    conn = get_connection()
    df = pd.read_sql_query("SELECT id, name, phone, email, username FROM customers", conn)
    conn.close()
    return df

def delete_customer(customer_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM vehicles WHERE customer_id = ?", (customer_id,))  # does this customer own any vehicles?
    if cur.fetchone()[0] > 0:
        conn.close()
        return False                         # refuse to delete, because vehicles still belong to them
    cur.execute("DELETE FROM customers WHERE id = ?", (customer_id,))  # safe to delete
    conn.commit()
    conn.close()
    return True

# ---------- VEHICLES ----------

def add_vehicle(customer_id, make, model, year, plate_number):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO vehicles (customer_id, make, model, year, plate_number) VALUES (?, ?, ?, ?, ?)",
            (customer_id, make, model, year, plate_number)
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False                         # this plate number is already in the database
    finally:
        conn.close()

def get_vehicles():
    conn = get_connection()
    df = pd.read_sql_query(
        """SELECT v.id, c.name AS owner, v.make, v.model, v.year, v.plate_number
           FROM vehicles v
           JOIN customers c ON v.customer_id = c.id""",   # JOIN pulls the owner's name from the customers table
        conn
    )
    conn.close()
    return df

def delete_vehicle(vehicle_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM services WHERE vehicle_id = ?", (vehicle_id,))  # does this vehicle have service records?
    if cur.fetchone()[0] > 0:
        conn.close()
        return False                         # refuse to delete, because its service history would be lost
    cur.execute("DELETE FROM vehicles WHERE id = ?", (vehicle_id,))
    conn.commit()
    conn.close()
    return True

# ---------- SERVICES ----------

def add_service(vehicle_id, service_type, service_date, cost, status, next_service_date):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO services (vehicle_id, service_type, service_date, cost, status, next_service_date)
           VALUES (?, ?, ?, ?, ?, ?)""",   # add a new service row
        (vehicle_id, service_type, str(service_date), cost, status, str(next_service_date))  # dates are saved as text
    )
    conn.commit()    # save
    conn.close()

def get_services():
    conn = get_connection()
    df = pd.read_sql_query(
        """SELECT s.id, c.name AS owner, v.plate_number, v.make, v.model,
                  s.service_type, s.service_date, s.cost, s.status, s.next_service_date
           FROM services s
           JOIN vehicles v ON s.vehicle_id = v.id
           JOIN customers c ON v.customer_id = c.id
           ORDER BY s.service_date DESC""",   # newest services first
        conn
    )
    conn.close()
    return df

def update_service_status(service_id, new_status):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("UPDATE services SET status = ? WHERE id = ?", (new_status, service_id))  # change the status of one service
    conn.commit()
    conn.close()

# ---------- CUSTOMER ACCOUNTS ----------

def get_unlinked_users():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT username FROM users
           WHERE role = 'Customer'
           AND username NOT IN (SELECT username FROM customers WHERE username IS NOT NULL)"""  # customer logins not yet linked to a record
    )
    names = [row[0] for row in cur.fetchall()]   # turn the rows into a simple list
    conn.close()
    return names

def link_customer(customer_id, username):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("UPDATE customers SET username = ? WHERE id = ?", (username, customer_id))  # connect the record to the login account
    conn.commit()
    conn.close()

def get_my_vehicles(username):
    conn = get_connection()
    df = pd.read_sql_query(
        """SELECT v.make, v.model, v.year, v.plate_number
           FROM vehicles v
           JOIN customers c ON v.customer_id = c.id
           WHERE c.username = ?""",   # only this person's vehicles
        conn, params=(username,)
    )
    conn.close()
    return df

def get_my_services(username):
    conn = get_connection()
    df = pd.read_sql_query(
        """SELECT s.id, c.name AS owner, v.plate_number, v.make, v.model, s.service_type,
                  s.service_date, s.cost, s.status, s.next_service_date
           FROM services s
           JOIN vehicles v ON s.vehicle_id = v.id
           JOIN customers c ON v.customer_id = c.id
           WHERE c.username = ?
           ORDER BY s.service_date DESC""",   # only this person's services, newest first
        conn, params=(username,)
    )
    conn.close()
    return df