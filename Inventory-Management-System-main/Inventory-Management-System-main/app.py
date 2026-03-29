from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
import sqlite3
import os
import time
from functools import wraps

app = Flask(__name__)
app.secret_key = "secret_key_inventory_system"

DATABASE = 'ims.db'

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

# Login Required Decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login first', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Login Routes
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        try:
            conn = get_db_connection()
            user = conn.execute('SELECT * FROM employee WHERE email=? AND pass=?', (email, password)).fetchone()
            conn.close()
            
            if user:
                session['user_id'] = user['eid']
                session['username'] = user['name']
                session['usertype'] = user['utype']
                flash(f'Welcome {user["name"]}!', 'success')
                
                # Redirect based on user type
                if user['utype'] == 'Admin':
                    return redirect(url_for('admin_dashboard'))
                else:
                    return redirect(url_for('user_dashboard'))
            else:
                flash('Invalid email or password!', 'danger')
        except Exception as e:
            flash(f'Login Error: {str(e)}', 'danger')
    
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        gender = request.form.get('gender')
        contact = request.form.get('contact')
        dob = request.form.get('dob')
        doj = request.form.get('doj')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        address = request.form.get('address')
        
        # Validation
        if not all([name, email, contact, password, confirm_password]):
            flash('All fields are required!', 'danger')
            return render_template('signup.html')
        
        if password != confirm_password:
            flash('Passwords do not match!', 'danger')
            return render_template('signup.html')
        
        if len(password) < 6:
            flash('Password must be at least 6 characters!', 'danger')
            return render_template('signup.html')
        
        try:
            conn = get_db_connection()
            # Check if email already exists
            existing = conn.execute('SELECT * FROM employee WHERE email=?', (email,)).fetchone()
            if existing:
                flash('Email already registered!', 'danger')
                conn.close()
                return render_template('signup.html')
            
            # Insert new employee as regular user
            conn.execute('INSERT INTO employee (name, email, gender, contact, dob, doj, pass, utype, address, salary) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
                        (name, email, gender, contact, dob, doj if doj else None, password, 'Employee', address, '0'))
            conn.commit()
            conn.close()
            
            flash('Signup successful! Please login.', 'success')
            return redirect(url_for('login'))
        except Exception as e:
            flash(f'Error during signup: {str(e)}', 'danger')
            return render_template('signup.html')
    
    return render_template('signup.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out!', 'info')
    return redirect(url_for('login'))

@app.route('/')
@login_required
def dashboard():
    # Redirect to appropriate dashboard based on user type
    if session.get('usertype') == 'Admin':
        return redirect(url_for('admin_dashboard'))
    else:
        return redirect(url_for('user_dashboard'))

@app.route('/admin-dashboard')
@login_required
def admin_dashboard():
    if session.get('usertype') != 'Admin':
        flash('Access denied! Admin only.', 'danger')
        return redirect(url_for('user_dashboard'))
    
    try:
        conn = get_db_connection()
        
        # Get totals for admin dashboard
        products = conn.execute('SELECT COUNT(*) FROM product').fetchone()[0]
        categories = conn.execute('SELECT COUNT(*) FROM category').fetchone()[0]
        employees = conn.execute('SELECT COUNT(*) FROM employee').fetchone()[0]
        suppliers = conn.execute('SELECT COUNT(*) FROM supplier').fetchone()[0]
        
        # Get orders count
        orders = conn.execute('SELECT COUNT(*) FROM orders').fetchone()[0]
        
        # Get recent orders
        recent_orders = conn.execute('''
            SELECT o.*, e.name as employee_name, p.name as product_name 
            FROM orders o 
            JOIN employee e ON o.employee_id = e.eid 
            JOIN product p ON o.product_id = p.pid 
            ORDER BY o.order_date DESC LIMIT 5
        ''').fetchall()
        
        conn.close()
        
        stats = {
            'products': products,
            'categories': categories,
            'employees': employees,
            'suppliers': suppliers,
            'orders': orders
        }
        
        return render_template('admin_dashboard.html', stats=stats, recent_orders=[dict(o) for o in recent_orders])
    except Exception as e:
        flash(f'Error loading dashboard: {str(e)}', 'danger')
        return render_template('admin_dashboard.html', stats={}, recent_orders=[])

@app.route('/user-dashboard')
@login_required
def user_dashboard():
    if session.get('usertype') == 'Admin':
        return redirect(url_for('admin_dashboard'))
    
    try:
        conn = get_db_connection()
        
        # Get available products
        products = conn.execute("SELECT * FROM product WHERE status='Active'").fetchall()
        
        # Get user's orders
        user_orders = conn.execute('''
            SELECT o.*, p.name as product_name, p.price 
            FROM orders o 
            JOIN product p ON o.product_id = p.pid 
            WHERE o.employee_id = ?
            ORDER BY o.order_date DESC
        ''', (session['user_id'],)).fetchall()
        
        conn.close()
        
        return render_template('user_dashboard.html', 
                             products=[dict(p) for p in products],
                             orders=[dict(o) for o in user_orders])
    except Exception as e:
        flash(f'Error loading dashboard: {str(e)}', 'danger')
        return render_template('user_dashboard.html', products=[], orders=[])

# --- Employee Routes ---
@app.route('/employees', methods=['GET', 'POST'])
@login_required
def employees():
    if session.get('usertype') != 'Admin':
        flash('Access denied! Admin only.', 'danger')
        return redirect(url_for('user_dashboard'))
    conn = get_db_connection()
    if request.method == 'POST':
        try:
            action = request.form.get('action')
            eid = request.form.get('eid')
            name = request.form.get('name')
            email = request.form.get('email')
            gender = request.form.get('gender')
            contact = request.form.get('contact')
            dob = request.form.get('dob')
            doj = request.form.get('doj')
            password = request.form.get('pass')
            utype = request.form.get('utype')
            address = request.form.get('address')
            salary = request.form.get('salary')

            if action == 'add':
                # For add, don't include eid as it's auto-increment
                conn.execute('INSERT INTO employee (name, email, gender, contact, dob, doj, pass, utype, address, salary) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
                             (name, email, gender, contact, dob, doj, password, utype, address, salary))
                flash('Employee added successfully!', 'success')
            elif action == 'update':
                if not eid:
                    flash('Employee ID is required for update', 'danger')
                else:
                    conn.execute('UPDATE employee SET name=?, email=?, gender=?, contact=?, dob=?, doj=?, pass=?, utype=?, address=?, salary=? WHERE eid=?',
                                 (name, email, gender, contact, dob, doj, password, utype, address, salary, eid))
                    flash('Employee updated successfully!', 'success')
            elif action == 'delete':
                if not eid:
                    flash('Employee ID is required for delete', 'danger')
                else:
                    conn.execute('DELETE FROM employee WHERE eid=?', (eid,))
                    flash('Employee deleted successfully!', 'success')
            
            conn.commit()
            return redirect(url_for('employees'))
        except Exception as e:
            conn.rollback()
            flash(f'Error: {str(e)}', 'danger')
            return redirect(url_for('employees'))
        finally:
            conn.close()

    conn = get_db_connection()
    employees = conn.execute('SELECT * FROM employee').fetchall()
    conn.close()
    
    # Convert Row objects to dictionaries for JSON serialization
    employees_list = [dict(emp) for emp in employees]
    return render_template('employees.html', employees=employees_list)

# --- Supplier Routes ---
@app.route('/suppliers', methods=['GET', 'POST'])
@login_required
def suppliers():
    if session.get('usertype') != 'Admin':
        flash('Access denied! Admin only.', 'danger')
        return redirect(url_for('user_dashboard'))
    conn = get_db_connection()
    try:
        if request.method == 'POST':
            action = request.form.get('action')
            invoice = request.form.get('invoice')
            name = request.form.get('name')
            contact = request.form.get('contact')
            desc = request.form.get('desc')

            if action == 'add':
                conn.execute('INSERT INTO supplier (name, contact, desc) VALUES (?, ?, ?)',
                             (name, contact, desc))
                flash('Supplier added successfully!', 'success')
            elif action == 'update':
                if not invoice:
                    flash('Supplier ID is required for update', 'danger')
                else:
                    conn.execute('UPDATE supplier SET name=?, contact=?, desc=? WHERE invoice=?',
                                 (name, contact, desc, invoice))
                    flash('Supplier updated successfully!', 'success')
            elif action == 'delete':
                if not invoice:
                    flash('Supplier ID is required for delete', 'danger')
                else:
                    conn.execute('DELETE FROM supplier WHERE invoice=?', (invoice,))
                    flash('Supplier deleted successfully!', 'success')
            
            conn.commit()
            return redirect(url_for('suppliers'))
        
        suppliers = conn.execute('SELECT * FROM supplier').fetchall()
        return render_template('suppliers.html', suppliers=[dict(s) for s in suppliers])
    except Exception as e:
        conn.rollback()
        flash(f'Error: {str(e)}', 'danger')
        suppliers = conn.execute('SELECT * FROM supplier').fetchall()
        return render_template('suppliers.html', suppliers=[dict(s) for s in suppliers])
    finally:
        conn.close()

# --- Category Routes ---
@app.route('/categories', methods=['GET', 'POST'])
@login_required
def categories():
    if session.get('usertype') != 'Admin':
        flash('Access denied! Admin only.', 'danger')
        return redirect(url_for('user_dashboard'))
    conn = get_db_connection()
    try:
        if request.method == 'POST':
            action = request.form.get('action')
            cid = request.form.get('cid')
            name = request.form.get('name')

            if action == 'add':
                conn.execute('INSERT INTO category (name) VALUES (?)', (name,))
                flash('Category added successfully!', 'success')
            elif action == 'delete':
                if not cid:
                    flash('Category ID is required for delete', 'danger')
                else:
                    conn.execute('DELETE FROM category WHERE cid=?', (cid,))
                    flash('Category deleted successfully!', 'success')
            
            conn.commit()
            return redirect(url_for('categories'))
        
        categories = conn.execute('SELECT * FROM category').fetchall()
        return render_template('categories.html', categories=[dict(c) for c in categories])
    except Exception as e:
        conn.rollback()
        flash(f'Error: {str(e)}', 'danger')
        categories = conn.execute('SELECT * FROM category').fetchall()
        return render_template('categories.html', categories=[dict(c) for c in categories])
    finally:
        conn.close()

# --- Product Routes ---
@app.route('/products', methods=['GET', 'POST'])
@login_required
def products():
    if session.get('usertype') != 'Admin':
        flash('Access denied! Admin only.', 'danger')
        return redirect(url_for('user_dashboard'))
    conn = get_db_connection()
    try:
        if request.method == 'POST':
            action = request.form.get('action')
            pid = request.form.get('pid')
            category = request.form.get('category')
            supplier = request.form.get('supplier')
            name = request.form.get('name')
            price = request.form.get('price')
            qty = request.form.get('qty')
            status = request.form.get('status')

            if action == 'add':
                conn.execute('INSERT INTO product (Category, Supplier, name, price, qty, status) VALUES (?, ?, ?, ?, ?, ?)',
                             (category, supplier, name, price, qty, status))
                flash('Product added successfully!', 'success')
            elif action == 'update':
                if not pid:
                    flash('Product ID is required for update', 'danger')
                else:
                    conn.execute('UPDATE product SET Category=?, Supplier=?, name=?, price=?, qty=?, status=? WHERE pid=?',
                                 (category, supplier, name, price, qty, status, pid))
                    flash('Product updated successfully!', 'success')
            elif action == 'delete':
                if not pid:
                    flash('Product ID is required for delete', 'danger')
                else:
                    conn.execute('DELETE FROM product WHERE pid=?', (pid,))
                    flash('Product deleted successfully!', 'success')
            
            conn.commit()
            return redirect(url_for('products'))

        products = conn.execute('SELECT * FROM product').fetchall()
        categories = conn.execute('SELECT name FROM category').fetchall()
        suppliers = conn.execute('SELECT name FROM supplier').fetchall()
        return render_template('products.html', products=[dict(p) for p in products], categories=[dict(c) for c in categories], suppliers=[dict(s) for s in suppliers])
    except Exception as e:
        conn.rollback()
        flash(f'Error: {str(e)}', 'danger')
        products = conn.execute('SELECT * FROM product').fetchall()
        categories = conn.execute('SELECT name FROM category').fetchall()
        suppliers = conn.execute('SELECT name FROM supplier').fetchall()
        return render_template('products.html', products=[dict(p) for p in products], categories=[dict(c) for c in categories], suppliers=[dict(s) for s in suppliers])
    finally:
        conn.close()

# --- Billing Routes ---
@app.route('/billing', methods=['GET', 'POST'])
@login_required
def billing():
    if session.get('usertype') != 'Admin':
        flash('Access denied! Admin only.', 'danger')
        return redirect(url_for('user_dashboard'))
    conn = get_db_connection()
    try:
        if request.method == 'POST':
            # This will handle bill generation via AJAX or form
            data = request.get_json()
            if not data:
                return jsonify({'error': 'No data provided'}), 400
                
            customer_name = data.get('customer_name')
            customer_contact = data.get('customer_contact')
            cart = data.get('cart')
            bill_amount = data.get('bill_amount')
            discount = data.get('discount')
            net_pay = data.get('net_pay')
            
            # Generate Bill ID
            bill_id = str(int(time.time()))
            bill_filename = f"bill/{bill_id}.txt"
            
            # Save Bill to file
            try:
                with open(bill_filename, "w") as f:
                    f.write(f"Inventory Management System\n")
                    f.write(f"{'='*30}\n")
                    f.write(f"Bill No: {bill_id}\n")
                    f.write(f"Customer: {customer_name}\n")
                    f.write(f"Contact: {customer_contact}\n")
                    f.write(f"{'='*30}\n")
                    f.write(f"{'Product':<15}{'Price':<10}{'Qty':<5}\n")
                    for item in cart:
                        f.write(f"{item['name']:<15}{item['price']:<10}{item['qty']:<5}\n")
                        # Update stock in DB
                        conn.execute('UPDATE product SET qty = qty - ? WHERE pid = ?', (item['qty'], item['pid']))
                    f.write(f"{'='*30}\n")
                    f.write(f"Total: {bill_amount}\n")
                    f.write(f"Discount: {discount}\n")
                    f.write(f"Net Pay: {net_pay}\n")
                    f.write(f"{'='*30}\n")
                    f.write(f"Thank you for visiting!\n")
                
                conn.commit()
                return jsonify({'success': True, 'bill_id': bill_id, 'bill_content': open(bill_filename).read()})
            except Exception as e:
                conn.rollback()
                return jsonify({'error': f'Error generating bill: {str(e)}'}), 500

        products = conn.execute("SELECT pid, name, price, qty, status FROM product WHERE status='Active'").fetchall()
        return render_template('billing.html', products=[dict(p) for p in products])
    except Exception as e:
        flash(f'Error: {str(e)}', 'danger')
        products = conn.execute("SELECT pid, name, price, qty, status FROM product WHERE status='Active'").fetchall()
        return render_template('billing.html', products=[dict(p) for p in products])
    finally:
        conn.close()

@app.route('/sales')
@login_required
def sales():
    if session.get('usertype') != 'Admin':
        flash('Access denied! Admin only.', 'danger')
        return redirect(url_for('user_dashboard'))
    bill_list = []
    bill_path = "bill"
    if os.path.exists(bill_path):
        for file in os.listdir(bill_path):
            if file.endswith('.txt'):
                bill_list.append(file.replace('.txt', ''))
    return render_template('sales.html', bills=bill_list)

@app.route('/get_bill/<bill_id>')
@login_required
def get_bill(bill_id):
    bill_path = f"bill/{bill_id}.txt"
    if os.path.exists(bill_path):
        with open(bill_path, 'r') as f:
            return f.read()
    return "Bill not found", 404

@app.route('/orders', methods=['GET', 'POST'])
@login_required
def orders():
    if session.get('usertype') != 'Admin':
        flash('Access denied! Admin only.', 'danger')
        return redirect(url_for('user_dashboard'))
    
    conn = get_db_connection()
    try:
        if request.method == 'POST':
            action = request.form.get('action')
            oid = request.form.get('oid')
            status = request.form.get('status')
            
            if action == 'update_status':
                conn.execute('UPDATE orders SET status=? WHERE oid=?', (status, oid))
                conn.commit()
                flash('Order status updated successfully!', 'success')
                return redirect(url_for('orders'))
        
        # Get all orders
        all_orders = conn.execute('''
            SELECT o.*, e.name as employee_name, p.name as product_name, p.price 
            FROM orders o 
            JOIN employee e ON o.employee_id = e.eid 
            JOIN product p ON o.product_id = p.pid 
            ORDER BY o.order_date DESC
        ''').fetchall()
        
        return render_template('admin_orders.html', orders=[dict(o) for o in all_orders])
    except Exception as e:
        flash(f'Error: {str(e)}', 'danger')
        all_orders = []
        return render_template('admin_orders.html', orders=[])
    finally:
        conn.close()

@app.route('/place-order/<int:product_id>', methods=['POST'])
@login_required
def place_order(product_id):
    if session.get('usertype') == 'Admin':
        flash('Admins cannot place orders!', 'danger')
        return redirect(url_for('user_dashboard'))
    
    try:
        quantity = request.form.get('quantity', 1)
        quantity = int(quantity)
        
        if quantity <= 0:
            flash('Invalid quantity!', 'danger')
            return redirect(url_for('user_dashboard'))
        
        conn = get_db_connection()
        
        # Get product details
        product = conn.execute('SELECT * FROM product WHERE pid=?', (product_id,)).fetchone()
        
        if not product:
            flash('Product not found!', 'danger')
            conn.close()
            return redirect(url_for('user_dashboard'))
        
        # Check if enough quantity available
        available_qty = int(product['qty'])
        if quantity > available_qty:
            flash(f'Only {available_qty} items available!', 'danger')
            conn.close()
            return redirect(url_for('user_dashboard'))
        
        # Calculate total price
        total_price = float(product['price']) * quantity
        
        # Insert order
        conn.execute('INSERT INTO orders (employee_id, product_id, quantity, total_price, status) VALUES (?, ?, ?, ?, ?)',
                    (session['user_id'], product_id, quantity, total_price, 'Pending'))
        
        # Update product quantity
        conn.execute('UPDATE product SET qty = qty - ? WHERE pid = ?', (quantity, product_id))
        conn.commit()
        conn.close()
        
        flash('Order placed successfully! Awaiting admin approval.', 'success')
        return redirect(url_for('user_dashboard'))
    except Exception as e:
        flash(f'Error placing order: {str(e)}', 'danger')
        return redirect(url_for('user_dashboard'))

if __name__ == '__main__':
    # Ensure db exists
    if not os.path.exists(DATABASE):
        import create_db
        create_db.create_db()
    
    # Ensure bill directory exists
    if not os.path.exists("bill"):
        os.makedirs("bill")
        
    app.run(debug=True)
