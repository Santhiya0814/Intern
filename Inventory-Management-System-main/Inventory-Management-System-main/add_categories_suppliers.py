import sqlite3

conn = sqlite3.connect('ims.db')
cur = conn.cursor()

# Sample categories
categories = [
    'Electronics',
    'Furniture',
    'Accessories',
    'Office Supplies',
    'Software',
]

# Sample suppliers
suppliers = [
    ('TechCorp', '9876543210', 'Leading technology supplier'),
    ('FurnitureCo', '9876543211', 'Premium furniture supplier'),
    ('OfficeMax', '9876543212', 'Office supplies distributor'),
    ('GlobalTrade', '9876543213', 'International supplier'),
    ('LocalVendor', '9876543214', 'Local business partner'),
]

try:
    # Add categories
    cur.execute('SELECT COUNT(*) FROM category')
    cat_count = cur.fetchone()[0]
    
    if cat_count == 0:
        for category in categories:
            cur.execute('INSERT INTO category (name) VALUES (?)', (category,))
        conn.commit()
        print(f"Successfully added {len(categories)} categories!")
    else:
        print(f"Categories already exist ({cat_count} found). Skipping.")
    
    # Add suppliers
    cur.execute('SELECT COUNT(*) FROM supplier')
    sup_count = cur.fetchone()[0]
    
    if sup_count == 0:
        for supplier in suppliers:
            cur.execute('INSERT INTO supplier (name, contact, desc) VALUES (?, ?, ?)', supplier)
        conn.commit()
        print(f"Successfully added {len(suppliers)} suppliers!")
    else:
        print(f"Suppliers already exist ({sup_count} found). Skipping.")
        
except Exception as e:
    print(f"Error: {str(e)}")
finally:
    conn.close()
