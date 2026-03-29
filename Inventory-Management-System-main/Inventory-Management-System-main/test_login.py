import sqlite3

conn = sqlite3.connect('ims.db')
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

# Test the exact query used in login
email = 'admin@example.com'
password = 'admin123'

cursor.execute('SELECT * FROM employee WHERE email=? AND pass=?', (email, password))
user = cursor.fetchone()

if user:
    print('LOGIN SUCCESS!')
    print(f'User ID: {user["eid"]}')
    print(f'Name: {user["name"]}')
    print(f'User Type: {user["utype"]}')
else:
    print('LOGIN FAILED!')
    # Try to find user by email
    cursor.execute('SELECT * FROM employee WHERE email=?', (email,))
    user = cursor.fetchone()
    if user:
        print(f'User found: {user["name"]}')
        print(f'Password in DB: {user["pass"]}')
    else:
        print('No user found with that email')

conn.close()
