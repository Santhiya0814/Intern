import sqlite3

conn = sqlite3.connect('ims.db')
cur = conn.cursor()

# Sample products
products = [
    ('Electronics', 'TechCorp', 'Laptop', '899.99', '15', 'Active'),
    ('Electronics', 'TechCorp', 'Smartphone', '599.99', '25', 'Active'),
    ('Electronics', 'TechCorp', 'Tablet', '399.99', '20', 'Active'),
    ('Furniture', 'FurnitureCo', 'Office Chair', '249.99', '10', 'Active'),
    ('Furniture', 'FurnitureCo', 'Desk', '199.99', '8', 'Active'),
    ('Furniture', 'FurnitureCo', 'Bookshelf', '79.99', '15', 'Active'),
    ('Accessories', 'TechCorp', 'Wireless Mouse', '29.99', '50', 'Active'),
    ('Accessories', 'TechCorp', 'USB-C Cable', '19.99', '100', 'Active'),
    ('Accessories', 'TechCorp', 'Monitor Stand', '49.99', '20', 'Active'),
    ('Office Supplies', 'OfficeMax', 'Notebook', '9.99', '100', 'Active'),
]

try:
    # Check if products already exist
    cur.execute('SELECT COUNT(*) FROM product')
    count = cur.fetchone()[0]
    
    if count == 0:
        for product in products:
            cur.execute('INSERT INTO product (Category, Supplier, name, price, qty, status) VALUES (?, ?, ?, ?, ?, ?)', product)
        
        conn.commit()
        print(f"Successfully added {len(products)} products!")
        
        # Display added products
        cur.execute('SELECT * FROM product')
        rows = cur.fetchall()
        print("\nProducts in database:")
        for row in rows:
            print(f"  - {row[3]} ({row[1]}) - ${row[4]} (Qty: {row[5]})")
    else:
        print(f"Database already has {count} products. Skipping insert.")
        
except Exception as e:
    print(f"Error: {str(e)}")
finally:
    conn.close()
