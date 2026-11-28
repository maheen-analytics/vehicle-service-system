import sqlite3  # built into Python; lets us create and use a small database file

DB_NAME = "vehicle_service.db"  # the name of the database file that will be created

def get_connection():
    return sqlite3.connect(DB_NAME)  # opens the database file (creates it if it doesn't exist)

def create_tables():
    conn = get_connection()  # open the database
    cur = conn.cursor()      # the "pen" we use to write commands into the database

    # Table 1: users (for login)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL
        )
    """)

    # Table 2: customers
    cur.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT,
            email TEXT
        )
    """)

    # Table 3: vehicles (each vehicle is linked to a customer)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS vehicles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            make TEXT NOT NULL,
            model TEXT NOT NULL,
            year INTEGER,
            plate_number TEXT UNIQUE NOT NULL,
            FOREIGN KEY (customer_id) REFERENCES customers(id)
        )
    """)

    # Table 4: services (each service is linked to a vehicle)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS services (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vehicle_id INTEGER NOT NULL,
            service_type TEXT NOT NULL,
            service_date TEXT NOT NULL,
            cost REAL NOT NULL,
            status TEXT DEFAULT 'Pending',
            next_service_date TEXT,
            FOREIGN KEY (vehicle_id) REFERENCES vehicles(id)
        )
    """)
        # Add a "username" column to customers (links a customer record to a login account)
    try:
        cur.execute("ALTER TABLE customers ADD COLUMN username TEXT")
    except sqlite3.OperationalError:
        pass  # the column already exists, so do nothing
    conn.commit()  # saves all the changes
    conn.close()   # closes the database

if __name__ == "__main__":
    create_tables()                # run the function above
    print("Database is ready!")    # message to confirm it worked