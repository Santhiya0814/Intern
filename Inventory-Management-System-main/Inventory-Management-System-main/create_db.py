import sqlite3

def create_db():
    con=sqlite3.connect(database=r'ims.db')
    cur=con.cursor()
    cur.execute("CREATE TABLE IF NOT EXISTS employee(eid INTEGER PRIMARY KEY AUTOINCREMENT,name text,email text,gender text,contact text,dob text,doj text,pass text,utype text,address text,salary text)")
    con.commit()
    cur.execute("CREATE TABLE IF NOT EXISTS supplier(invoice INTEGER PRIMARY KEY AUTOINCREMENT,name text,contact text,desc text)")
    con.commit()
    cur.execute("CREATE TABLE IF NOT EXISTS category(cid INTEGER PRIMARY KEY AUTOINCREMENT,name text)")
    con.commit()
    cur.execute("CREATE TABLE IF NOT EXISTS product(pid INTEGER PRIMARY KEY AUTOINCREMENT,Category text, Supplier text,name text,price text,qty text,status text)")
    con.commit()
    cur.execute("CREATE TABLE IF NOT EXISTS orders(oid INTEGER PRIMARY KEY AUTOINCREMENT,employee_id INTEGER,product_id INTEGER,quantity INTEGER,total_price REAL,order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,status text DEFAULT 'Pending',FOREIGN KEY(employee_id) REFERENCES employee(eid),FOREIGN KEY(product_id) REFERENCES product(pid))")
    con.commit()
    
    # Create default admin user if it doesn't exist
    try:
        cur.execute("SELECT * FROM employee WHERE email=?", ('admin@example.com',))
        if cur.fetchone() is None:
            cur.execute("INSERT INTO employee (name, email, gender, contact, dob, doj, pass, utype, address, salary) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                       ('Admin', 'admin@example.com', 'Male', '0000000000', '2000-01-01', '2024-01-01', 'admin123', 'Admin', 'System', '50000'))
            con.commit()
            print("Default admin user created successfully!")
            print("Email: admin@example.com")
            print("Password: admin123")
    except Exception as e:
        print(f"Error creating default admin user: {str(e)}")
    
    con.close()


if __name__ == "__main__":
    create_db()