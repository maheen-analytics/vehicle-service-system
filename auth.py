import sqlite3   # needed to catch the "username already exists" error
import hashlib   # built into Python; used to scramble passwords
from database import get_connection  # reuse the database opener from database.py

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()  # turns "abc123" into a long scrambled code

def create_user(username, password, role):
    conn = get_connection()   # open the database
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",  # add a new row to the users table
            (username, hash_password(password), role)  # the scrambled password is saved, not the real one
        )
        conn.commit()   # save
        return True     # success
    except sqlite3.IntegrityError:
        return False    # this username is already taken
    finally:
        conn.close()    # always close the database at the end

def check_login(username, password):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT role FROM users WHERE username = ? AND password = ?",  # look for a matching user
        (username, hash_password(password))  # scramble what they typed and compare with the saved one
    )
    result = cur.fetchone()   # get the first match (or None if nothing found)
    conn.close()
    if result:
        return result[0]   # return their role: "Admin" or "Customer"
    return None            # wrong username or password

def create_default_admin():
    create_user("admin", "admin123", "Admin")   # makes the admin account; if it already exists, create_user just says "taken" and nothing changes