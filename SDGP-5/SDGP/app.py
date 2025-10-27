from flask import Flask, render_template, request, redirect, url_for, flash, session #version 2.2.3 required
from datetime import datetime, timedelta
from flask_mail import Mail, Message
from functools import wraps
import mysql.connector
from mysql.connector import Error
from werkzeug.security import generate_password_hash #version 2.2.3 required
from werkzeug.security import check_password_hash #version 2.2.3 required
import re
from mysql.connector import IntegrityError
import qrcode
from flask import Flask, send_file
from io import BytesIO
from flask import jsonify
from io import BytesIO
import base64
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
import calendar
from matplotlib.ticker import MaxNLocator
app = Flask(__name__)
app.secret_key = 'Hilali11'

def get_connection():
    return mysql.connector.connect(host='127.0.0.1', port='3306', user='root', password='', database='HRMS2')

@app.route('/')
def home():
    return render_template("login.html")


def insert_initial_users():
    users = [
        ('admin', 'a', 'Admin', None),
        ('manager', 'a', 'Restaurant Manager', 1),
        ('hrdirector', 'a', 'HR Director', 1),
        ('kitchenstaff', 'a', 'Kitchen Staff', 1)
    ]

    conn = get_connection()
    cursor = conn.cursor()

    for username, password, role, location_id in users:
        hashed_password = generate_password_hash(password)
        try:
            cursor.execute("INSERT INTO users (username, password, role, location_id) VALUES (%s, %s, %s, %s)", (username, hashed_password, role, location_id))
        except mysql.connector.IntegrityError:
            print(f"User {username} already exists.")
            continue  

    conn.commit()
    cursor.close()
    conn.close()


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        submitted_password = request.form['password']
        
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()

        if user and check_password_hash(user['password'], submitted_password):
            session['logged_in'] = True
            session['username'] = username
            session['role'] = user['role']
            session['user_id'] = user['user_id'] 
            return redirect(url_for('dashboard'))  
        else:
            flash('Invalid username or password', 'error')
    
    return render_template("Login.html")
@app.before_first_request
def initialize_database():
    insert_initial_users()
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session:
            flash("Please log in to access this page.", "error")
            return redirect(url_for('login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session:
            flash("Please log in to access this page.", "error")
            return redirect(url_for('login', next=request.url))
        if session.get('role') != 'Admin':
            flash("You do not have permission to view this page.", "error")
            return redirect(url_for('dashboard'))  
        return f(*args, **kwargs)
    return decorated_function
@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'success')
    return redirect(url_for('login'))

@app.route('/dashboard')
def dashboard():
    if not session.get('logged_in'):
        flash('Please log in to access the dashboard.', 'error')
        return redirect(url_for('login'))

    role = session.get('role')



    return render_template('dashboard.html', role=role)
@app.route('/reservation_management')
@login_required
def reservation_management():
    return render_template('reservation_management.html')

@app.route('/edit_reservation/<int:reservation_id>', methods=['GET', 'POST'])
@login_required
def edit_reservation(reservation_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT location_id, city, address FROM locations")
    locations = cursor.fetchall()

    cursor.execute("SELECT * FROM reservations WHERE reservation_id = %s", (reservation_id,))
    reservation = cursor.fetchone()

    if not reservation:
        flash('Reservation not found.', 'error')
        return redirect(url_for('manage_reservations'))

    if request.method == 'POST':
        try:
            reservation_date = request.form.get('date')
            start_time_input = request.form.get('start_time')
            end_time_input = request.form.get('end_time')
            status = request.form.get('status')
            location_id = request.form.get('location_id')

            # Combine and validate dates and times
            start_datetime = datetime.strptime(f"{reservation_date} {start_time_input}", '%Y-%m-%d %H:%M')
            end_datetime = datetime.strptime(f"{reservation_date} {end_time_input}", '%Y-%m-%d %H:%M')

            if end_datetime <= start_datetime:
                raise ValueError("End time must be after start time.")

            # Proceed with updating the reservation
            cursor.execute("UPDATE reservations SET reservation_start_time = %s, reservation_end_time = %s, status = %s, location_id = %s WHERE reservation_id = %s",
                           (start_datetime, end_datetime, status, location_id, reservation_id))
            conn.commit()
            flash('Reservation updated successfully.', 'success')
        except ValueError as e:
            flash(str(e), 'error')
        finally:
            cursor.close()
            conn.close()
            return redirect(url_for('manage_reservations'))

    else:
        # Pre-fill form with existing reservation details
        current_location_id = reservation[2]
        reservation_date = reservation[8].strftime('%Y-%m-%d') if reservation[8] else ''
        start_time = reservation[9].strftime('%H:%M') if reservation and len(reservation) > 9 and reservation[9] else ''
        end_time = reservation[10].strftime('%H:%M') if reservation and len(reservation) > 10 and reservation[10] else ''
        status = reservation[5]
        current_date = datetime.now().strftime('%Y-%m-%d')

        return render_template('edit_reservation.html',
                               reservation=reservation,
                               reservation_id=reservation_id,
                               reservation_date=reservation_date,
                               start_time=start_time,
                               end_time=end_time,
                               status=status,
                               current_date=current_date,
                               locations=locations,
                               current_location_id=current_location_id,
                               user_role=session.get('role'))

app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'abufheed1@gmail.com'
app.config['MAIL_PASSWORD'] = 'pusw gejr cnbk xbph'
app.config['MAIL_DEFAULT_SENDER'] = 'abufheed1@gmail.com'
mail = Mail(app)


mail = Mail(app)
@app.route('/cancel_reservation/<int:reservation_id>', methods=['POST'])
@login_required
def cancel_reservation(reservation_id):
    conn = get_connection()
    cursor = conn.cursor()
    

    # Fetch the reservation to get the customer's email
    cursor.execute("SELECT email, name FROM reservations WHERE reservation_id = %s", (reservation_id,))
    reservation = cursor.fetchone()

    if reservation:
        email, name = reservation
        # Update reservation status to "Cancelled"
        cursor.execute("UPDATE reservations SET status = 'Cancelled' WHERE reservation_id = %s", (reservation_id,))
        conn.commit()
        
        # Send cancellation email
        subject = "Reservation Cancelled"
        sender = app.config['MAIL_DEFAULT_SENDER']
        recipients = [email]
        body = f"Dear {name},\n\nYour reservation has been successfully cancelled.\n\nBest regards,"
        
        send_email(subject, sender, recipients, body)
        
        flash('Reservation cancelled and customer notified.', 'success')
    else:
        flash('Reservation not found.', 'error')

    cursor.close()
    conn.close()
    return redirect(url_for('manage_reservations'))

def send_email(subject, sender, recipients, body):
    msg = Message(subject, sender=sender, recipients=recipients)
    msg.body = body
    mail.send(msg)

@app.route('/manage_reservations')
@login_required
def manage_reservations():
    user_role = session.get('role')
    user_id = session.get('user_id')

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    if 'location_id' not in session:
        cursor.execute("SELECT location_id FROM users WHERE user_id = %s", (user_id,))
        user_location = cursor.fetchone()
        user_location_id = user_location['location_id'] if user_location else None
        session['location_id'] = user_location_id
    else:
        user_location_id = session.get('location_id')

    if user_role == 'Admin':
        query = """
            SELECT r.reservation_id, r.reservation_start_time, r.reservation_end_time, r.number_of_guests, r.status, r.table_number,
                   r.name, l.city AS location_city, l.address AS location_address
            FROM reservations r
            LEFT JOIN locations l ON r.location_id = l.location_id
            ORDER BY r.reservation_start_time DESC
        """
        cursor.execute(query)
    elif user_role == 'Kitchen Staff' and user_location_id:
        query = """
            SELECT r.reservation_id, r.reservation_start_time, r.reservation_end_time, r.number_of_guests, r.status, r.table_number,
                   r.name, l.city AS location_city, l.address AS location_address
            FROM reservations r
            LEFT JOIN locations l ON r.location_id = l.location_id
            WHERE r.location_id = %s
            ORDER BY r.reservation_start_time DESC
        """
        cursor.execute(query, (user_location_id,))

    reservations = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template('manage_reservations.html', reservations=reservations)




@app.route('/inventory_management')
@login_required
def inventory_management():
    session.pop('selected_location_id', None)

    return render_template('inventory_management.html')

@app.route('/ingredients', methods=['GET', 'POST'])
@login_required
def manage_ingredients():
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'add':
            name = request.form['name'].strip() 
            unit = request.form.get('unit', '').strip()  
            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM ingredients WHERE name = %s", (name,))
                if cursor.fetchone()[0] > 0:
                    flash(f"Ingredient '{name}' already exists.", "error")
                else:
                    cursor.execute("INSERT INTO ingredients (name, unit) VALUES (%s, %s)", (name, unit))
                    conn.commit()
                    flash("Ingredient added successfully", "success")
            except mysql.connector.Error as err:
                flash(f"Database error: {err}", "error")
            finally:
                if conn.is_connected():
                    cursor.close()
                    conn.close()


        elif action == 'update':
            ingredient_id = request.form.get('ingredient_id')
            name = request.form['name'].strip()  
            unit = request.form.get('unit', '').strip()  
            
            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM ingredients WHERE name = %s AND ingredient_id != %s", (name, ingredient_id))
                if cursor.fetchone()[0] > 0:
                    flash(f"An ingredient named '{name}' already exists.", "error")
                else:
                    cursor.execute("UPDATE ingredients SET name = %s, unit = %s WHERE ingredient_id = %s", (name, unit, ingredient_id))
                    conn.commit()
                    flash("Ingredient updated successfully", "success")
            except mysql.connector.Error as err:
                flash(f"Database error: {err}", "error")
            finally:
                if conn.is_connected():
                    cursor.close()
                    conn.close()

        elif action == 'delete':
            ingredient_id = request.form.get('ingredient_id')
            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("DELETE FROM ingredients WHERE ingredient_id = %s", (ingredient_id,))
                conn.commit()
                flash("Ingredient deleted successfully", "success")
            except mysql.connector.Error as err:
                flash(f"Database error: {err}", "error")
            finally:
                if conn.is_connected():
                    cursor.close()
                    conn.close()

        return redirect(url_for('manage_ingredients'))


    ingredients = []
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT ingredient_id, name, unit FROM ingredients ORDER BY name")
        ingredients = cursor.fetchall()
    except mysql.connector.Error as err:
        flash(f"Database error: {err}", "error")
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

    return render_template('manage_ingredients.html', ingredients=ingredients)

@app.route('/low_inventory_alerts', methods=['GET', 'POST'])
@login_required
def low_inventory_alerts():
    user_role = session.get('role')
    locations = []
    selected_location_id = None

    if user_role == 'Admin':
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT location_id, city, address FROM locations")
        locations = cursor.fetchall()
        cursor.close()
        conn.close()

    if request.method == 'POST':
        selected_location_id = request.form.get('location_id')
        session['selected_location_id'] = selected_location_id  

    else:
        selected_location_id = session.get('selected_location_id')

    low_inventory_items = []
    if selected_location_id:
        try:
            conn = get_connection()
            cursor = conn.cursor(dictionary=True)
            query = """
                SELECT i.ingredient_id, i.name, i.unit, bi.quantity_in_stock, bi.reorder_level, l.city, l.address 
                FROM branch_ingredients bi
                JOIN ingredients i ON bi.ingredient_id = i.ingredient_id
                JOIN locations l ON bi.location_id = l.location_id
                WHERE bi.quantity_in_stock <= bi.reorder_level AND bi.location_id = %s
            """
            cursor.execute(query, (selected_location_id,))
            low_inventory_items = cursor.fetchall()
        except mysql.connector.Error as err:
            flash(f"Database error: {err}", "error")
        finally:
            if conn.is_connected():
                cursor.close()
                conn.close()

    if low_inventory_items:
        subject = "Low Inventory Alert"
        sender = app.config['MAIL_DEFAULT_SENDER']
        recipients = ["abufheed1@gmail.com"]
        body_lines = ["The following ingredients are low in stock:"]
        for item in low_inventory_items:
            line = f"{item['name']} ({item['quantity_in_stock']} {item['unit']}) at {item['city']} - {item['address']}"
            body_lines.append(line)
        body = "\n".join(body_lines)
        
        msg = Message(subject, sender=sender, recipients=recipients, body=body)
        mail.send(msg)

    return render_template('low_inventory_alerts.html', low_inventory_items=low_inventory_items, locations=locations, selected_location_id=selected_location_id, user_role=user_role)


app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'abufheed1@gmail.com'
app.config['MAIL_PASSWORD'] = 'pusw gejr cnbk xbph'
app.config['MAIL_DEFAULT_SENDER'] = 'abufheed1@gmail.com'
mail = Mail(app)


@app.route('/order_ingredient/<int:ingredient_id>/<int:location_id>', methods=['GET', 'POST'])
@login_required
def order_ingredient(ingredient_id, location_id):
    if request.method == 'POST':
        ordered_quantity = request.form.get('ordered_quantity', type=float)
        if ordered_quantity <= 0:
            flash("Ordered quantity must be greater than 0.", "error")
            return redirect(url_for('order_ingredient', ingredient_id=ingredient_id, location_id=location_id))

        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE branch_ingredients 
                SET quantity_in_stock = quantity_in_stock + %s 
                WHERE ingredient_id = %s AND location_id = %s
            """, (ordered_quantity, ingredient_id, location_id))
            conn.commit()
            flash("Order placed successfully. Inventory updated.", "success")
        except mysql.connector.Error as err:
            flash(f"Database error: {err}", "error")
        finally:
            if conn.is_connected():
                cursor.close()
                conn.close()
        return redirect(url_for('low_inventory_alerts', location_id=location_id))

    ingredient_details = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT name, unit FROM ingredients
            WHERE ingredient_id = %s
        """, (ingredient_id,))
        ingredient_details = cursor.fetchone()
    except mysql.connector.Error as err:
        flash(f"Database error: {err}", "error")
        ingredient_details = None
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

    if ingredient_details:
        return render_template('order_ingredient.html', ingredient_id=ingredient_id, location_id=location_id, ingredient_details=ingredient_details)
    else:
        flash("Ingredient not found.", "error")
        return redirect(url_for('low_inventory_alerts', location_id=location_id))


@app.route('/inventory', methods=['GET', 'POST'])
@login_required
def inventory():
    user_role = session.get('role')
    user_id = session.get('user_id')  
    locations = []
    ingredients = []
    message = None
    selected_location_id = None
    
    if user_role == 'Admin':
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT location_id, city, address FROM locations")
        locations = cursor.fetchall()
        cursor.close()
        conn.close()
    
        if request.method == 'POST':
            selected_location_id = request.form.get('location_id')
        else:
            selected_location_id = session.get('selected_location_id')
    if user_role == 'Admin':
        if request.method == 'POST':
            selected_location_id = request.form.get('location_id')
        elif 'location_id' in request.args:
            selected_location_id = request.args.get('location_id')
        session['selected_location_id'] = selected_location_id 
    else:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT location_id FROM users WHERE user_id = %s", (user_id,))
        user_location = cursor.fetchone()
        cursor.close()
        conn.close()
        if user_location:
            selected_location_id = user_location['location_id']
        else:
            message = "No branch assigned to your account."

    if selected_location_id:
        try:
            conn = get_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("""
                SELECT i.ingredient_id, i.name, i.unit, bi.quantity_in_stock, bi.reorder_level 
                FROM ingredients i
                JOIN branch_ingredients bi ON i.ingredient_id = bi.ingredient_id
                WHERE bi.location_id = %s
            """, (selected_location_id,))
            ingredients = cursor.fetchall()
        except mysql.connector.Error as err:
            flash(f"Database error: {err}", "error")
        finally:
            if conn.is_connected():
                cursor.close()
                conn.close()
    elif not message:
        message = "Please select a branch to view its ingredients."

    return render_template('inventory.html', ingredients=ingredients, locations=locations, selected_location_id=selected_location_id, message=message, user_role=user_role)


@app.route('/update_stock/<int:ingredient_id>/<int:location_id>', methods=['GET', 'POST'])
@login_required
def update_stock(ingredient_id, location_id):
    if request.method == 'POST':
        new_stock = request.form.get('new_stock', type=float)

        if new_stock is not None and new_stock < 0:
            flash("Invalid stock level. Please enter a positive number.", "error")
            return redirect(url_for('update_stock', ingredient_id=ingredient_id, location_id=location_id))

        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE branch_ingredients 
                SET quantity_in_stock = %s 
                WHERE ingredient_id = %s AND location_id = %s
            """, (new_stock, ingredient_id, location_id))

            if cursor.rowcount == 0:
                flash("The ingredient or location does not exist.", "error")
            else:
                conn.commit()
                cursor.execute("""
                    SELECT i.name, i.unit, bi.quantity_in_stock, bi.reorder_level 
                    FROM ingredients i
                    JOIN branch_ingredients bi ON i.ingredient_id = bi.ingredient_id
                    WHERE i.ingredient_id = %s AND bi.location_id = %s
                """, (ingredient_id, location_id))
                item = cursor.fetchone()
                if item and item[2] <= item[3]:
                    send_low_inventory_email(item[0], item[2], item[1], location_id)

                flash("Stock updated successfully.", "success")
        except mysql.connector.Error as err:
            flash(f"Database error: {err}", "error")
        finally:
            if conn.is_connected():
                cursor.close()
                conn.close()
        return redirect(url_for('inventory', location_id=location_id))

    current_stock = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT i.name, bi.quantity_in_stock 
            FROM ingredients i
            JOIN branch_ingredients bi ON i.ingredient_id = bi.ingredient_id
            WHERE i.ingredient_id = %s AND bi.location_id = %s
        """, (ingredient_id, location_id))
        ingredient = cursor.fetchone()
        current_stock = ingredient[1] if ingredient else None
    except mysql.connector.Error as err:
        flash(f"Database error: {err}", "error")
        return redirect(url_for('inventory', location_id=location_id))
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

    return render_template('update_stock.html', ingredient_id=ingredient_id, location_id=location_id, current_stock=current_stock, ingredient_name=ingredient[0])

def send_low_inventory_email(item_name, quantity_in_stock, unit, location_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT city, address FROM locations WHERE location_id = %s", (location_id,))
    location = cursor.fetchone()
    conn.close()
    subject = "Low Inventory Alert"
    sender = app.config['MAIL_DEFAULT_SENDER']
    recipients = ["abufheed1@gmail.com"]  
    location_info = f"{location[0]}, {location[1]}" if location else "Unknown Location"
    body = f"Low inventory alert for {item_name}: stock is low at {quantity_in_stock} {unit} at {location_info}."
    msg = Message(subject, sender=sender, recipients=recipients, body=body)
    mail.send(msg)



@app.route('/add_user', methods=['GET', 'POST'])
@admin_required
@login_required
def add_user():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        role = request.form['role']
        location_id = request.form.get('location_id') if role == 'Kitchen Staff' else None

        password_errors = validate_password(password)
        if password_errors:
            error_message = "Password requirements not met: " + "; ".join(password_errors)
            flash(error_message, 'error')
            return redirect(url_for('add_user'))

        password_hash = generate_password_hash(password)
        
        try:
            conn = get_connection()
            cursor = conn.cursor()

            if role == 'Kitchen Staff' and location_id:
                cursor.execute("INSERT INTO users (username, password, role, location_id) VALUES (%s, %s, %s, %s)", (username, password_hash, role, location_id))
            else:
                cursor.execute("INSERT INTO users (username, password, role) VALUES (%s, %s, %s)", (username, password_hash, role))

            conn.commit()
            flash('User added successfully.', 'success')
        except IntegrityError as e:
            flash('Username already exists. Please choose a different username.', 'error')
        except mysql.connector.Error as e:
            flash(f'Failed to add user due to an error: {e}', 'error')
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

        return redirect(url_for('add_user'))

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT location_id, city, address FROM locations")
    locations = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template('add_user.html', locations=locations)

def validate_password(password):
    """Validate the password against specified rules."""
    errors = []
    if len(password) < 8:
        errors.append("Password must be at least 8 characters long.")
    if not re.search("[a-z]", password):
        errors.append("Password must contain at least one lowercase letter.")
    if not re.search("[A-Z]", password):
        errors.append("Password must contain at least one uppercase letter.")
    if not re.search("[0-9]", password):
        errors.append("Password must contain at least one digit.")
    if not re.search("[!@#$%^&*(),.?\":{}|<>]", password):
        errors.append("Password must contain at least one special character (!@#$%^&*(),.?\":{}|<>).")
    
    return errors
@app.route('/account_management')
@admin_required
@login_required
def account_management():
    if not session.get('logged_in'):
        flash('Please log in to access the account management.', 'error')
        return redirect(url_for('login'))
    return render_template('account_management.html')

@app.route('/manage_users')
@admin_required
@login_required
def manage_users():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    

    cursor.execute("SELECT * FROM users")
    users = cursor.fetchall()

    cursor.execute("SELECT location_id, city FROM locations")
    locations = cursor.fetchall()
    
    cursor.close()
    conn.close()
    
    return render_template('manage_users.html', users=users, locations=locations)

@app.route('/update_user/<int:user_id>', methods=['POST'])
@admin_required
@login_required
def update_user(user_id):
    username = request.form['username']
    new_password = request.form.get('new_password')
    role = request.form['role']
    location_id = request.form.get('location_id')

    if role == 'Kitchen Staff' and (not location_id or location_id == ''):
        flash('Please select a location for Kitchen Staff.', 'error')
        return redirect(url_for('manage_users'))

    password_errors = []
    if new_password:
        password_errors = validate_password(new_password)
        if password_errors:
            error_message = "Password update failed: " + "; ".join(password_errors)
            flash(error_message, 'error')
            return redirect(url_for('manage_users'))

    try:
        conn = get_connection()
        cursor = conn.cursor()

        query_parts = ["UPDATE users SET username = %s, role = %s"]
        query_params = [username, role]

        if role == 'Kitchen Staff' and location_id:
            query_parts.append(", location_id = %s")
            query_params.append(location_id)
        elif role != 'Kitchen Staff':
            query_parts.append(", location_id = NULL")

        if new_password and not password_errors:
            hashed_password = generate_password_hash(new_password)
            query_parts.append(", password = %s")
            query_params.append(hashed_password)

        query_parts.append("WHERE user_id = %s")
        query_params.append(user_id)

        final_query = " ".join(query_parts)
        cursor.execute(final_query, query_params)
        conn.commit()

        flash('User updated successfully.', 'success')
    except IntegrityError as e:
        flash('Username already exists. Please choose a different username.', 'error')
    except mysql.connector.Error as e:
        flash(f'Failed to update user due to an error: {e}', 'error')
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

    return redirect(url_for('manage_users'))

@app.route('/delete_user/<int:user_id>', methods=['POST'])
@admin_required
@login_required
def delete_user(user_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM users WHERE user_id = %s", (user_id,))

    conn.commit()
    cursor.close()
    conn.close()

    flash('User deleted successfully.', 'success')
    return redirect(url_for('manage_users'))


@app.route('/menu_management')
@login_required
def menu_management():
    if not session.get('logged_in'):
        flash('Please log in to access the menu management.', 'error')
        return redirect(url_for('login'))
    return render_template('menu_management.html')


@app.route('/manage_menu_items')
def manage_menu_items():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT item_id, name, description, category_name, 
               CASE WHEN category_name = 'Pizza' THEN NULL ELSE price END AS price, 
               small_price, medium_price, large_price 
        FROM menu_items
    """)
    menu_items = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('manage_menu_items.html', menu_items=menu_items)


@app.route('/add_menu_item', methods=['GET', 'POST'])
@login_required
def add_menu_item():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)

    cursor.execute("SELECT id, name FROM categories")
    categories = cursor.fetchall()

    if request.method == 'POST':
        try:
            name = request.form['name'].strip()
            description = request.form['description'].strip()
            category_id = request.form.get('category_name', type=int)

            if not name:
                flash("Name is required.", 'error')
                return render_template('add_menu_item.html', categories=categories)

            cursor.execute("SELECT item_id FROM menu_items WHERE name = %s", (name,))
            if cursor.fetchone():
                flash('An item with this name already exists.', 'error')
                return render_template('add_menu_item.html', categories=categories)

            cursor.execute("SELECT name FROM categories WHERE id = %s", (category_id,))
            category = cursor.fetchone()
            if not category:
                flash('Selected category does not exist.', 'error')
                return render_template('add_menu_item.html', categories=categories)

            category_name = category['name']
            price_details = get_price_details(request, category_name)

            if not validate_price_details(price_details, category_name):
                return render_template('add_menu_item.html', categories=categories)

            cursor.execute("""
                INSERT INTO menu_items (name, description, category_name, price, small_price, medium_price, large_price)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (name, description, category_name, *price_details))

            conn.commit()
            flash('Menu item added successfully.', 'success')
            return redirect(url_for('manage_menu_items'))

        except Exception as e:
            conn.rollback()
            flash(f'An unexpected error occurred: {str(e)}', 'error')
        finally:
            cursor.close()
            conn.close()

    return render_template('add_menu_item.html', categories=categories)

def validate_price_details(price_details, category_name):
    price, small_price, medium_price, large_price = price_details

    # Check for non-negative values and required prices
    if category_name == 'Pizza':
        if any(p is None for p in [small_price, medium_price, large_price]) or any(p < 0 for p in [small_price, medium_price, large_price]):
            flash('All pizza size prices must be provided and must be non-negative.', 'error')
            return False
        # Ensure larger sizes are priced higher (if applicable)
        if not small_price <= medium_price <= large_price:
            flash('Larger pizza sizes should have higher prices.', 'error')
            return False
    else:
        if price is None or price < 0:
            flash('Price must be provided and must be non-negative.', 'error')
            return False

    # Validate price precision and range
    all_prices = [price for price in [price, small_price, medium_price, large_price] if price is not None]
    for p in all_prices:
        if not validate_price_precision_and_range(p):
            return False

    return True

def validate_price_precision_and_range(price):
    # Example: Validate price has at most 2 decimal places and is between $0.01 and $1000
    if (price * 100) % 1 != 0:
        flash('Price must not have more than two decimal places.', 'error')
        return False
    if not 0.01 <= price <= 1000:
        flash('Price must be between £0.01 and £1000.', 'error')
        return False
    return True



def get_price_details(request, category_name):
    if category_name == 'Pizza':
        small_price = request.form.get('small_price', type=float)
        medium_price = request.form.get('medium_price', type=float)
        large_price = request.form.get('large_price', type=float)
        return None, small_price, medium_price, large_price
    else:
        price = request.form.get('price', type=float)
        return price, None, None, None




@app.route('/edit_menu_item/<int:item_id>', methods=['GET', 'POST'])
def edit_menu_item(item_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT id, name FROM categories")
    categories = cursor.fetchall()

    if request.method == 'POST':
        name = request.form['name'].strip()
        description = request.form['description'].strip()
        category_id = request.form['category_name']

        # Validate unique name (excluding the current item)
        cursor.execute("SELECT item_id FROM menu_items WHERE name = %s AND item_id != %s", (name, item_id))
        if cursor.fetchone():
            flash('Another item with the same name already exists.', 'error')
            return render_template('edit_menu_item.html', item=request.form, categories=categories)

        cursor.execute("SELECT name FROM categories WHERE id = %s", (category_id,))
        category = cursor.fetchone()
        category_name = category['name'] if category else None

        # Initializing price variables
        price = small_price = medium_price = large_price = None

        if category_name == 'Pizza':
            small_price = request.form.get('small_price', type=float)
            medium_price = request.form.get('medium_price', type=float)
            large_price = request.form.get('large_price', type=float)

            if not all([small_price, medium_price, large_price]):
                flash('All pizza size prices are required.', 'error')
                return render_template('edit_menu_item.html', item=request.form, categories=categories)
            if any(p <= 0 for p in [small_price, medium_price, large_price] if p is not None):
                flash('Pizza size prices must be non-negative and greater than zero.', 'error')
                return render_template('edit_menu_item.html', item=request.form, categories=categories)
        else:
            price = request.form.get('price', type=float)
            if price is None:
                flash('Price is required.', 'error')
                return render_template('edit_menu_item.html', item=request.form, categories=categories)
            if price <= 0:
                flash('Price must be non-negative and greater than zero.', 'error')
                return render_template('edit_menu_item.html', item=request.form, categories=categories)

        cursor.execute("""
            UPDATE menu_items 
            SET name = %s, description = %s, price = %s, 
                small_price = %s, medium_price = %s, large_price = %s, category_name = %s 
            WHERE item_id = %s
            """, (name, description, price, small_price, medium_price, large_price, category_name, item_id))
        conn.commit()
        flash('Menu item updated successfully.', 'success')
        return redirect(url_for('manage_menu_items'))

    else:
        cursor.execute("SELECT * FROM menu_items WHERE item_id = %s", (item_id,))
        item = cursor.fetchone()
        if not item:
            flash('Menu item not found.', 'error')
            return redirect(url_for('manage_menu_items'))

        return render_template('edit_menu_item.html', item=item, categories=categories)






@app.route('/delete_menu_item/<int:item_id>', methods=['POST'])
def delete_menu_item(item_id):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        # Delete related records from menu_item_ingredients first
        cursor.execute("DELETE FROM menu_item_ingredients WHERE item_id = %s", (item_id,))

        # Now, delete the item from menu_items
        cursor.execute("DELETE FROM menu_items WHERE item_id = %s", (item_id,))

        conn.commit()
        flash('Menu item deleted successfully.', 'success')
    except mysql.connector.Error as err:
        conn.rollback()
        flash(f'An error occurred: {err}', 'error')
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('manage_menu_items'))  # Redirect to the appropriate page


@app.route('/manage_categories')
def manage_categories():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM categories")
    categories = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('manage_categories.html', categories=categories)

@app.route('/add_category', methods=['GET', 'POST'])
def add_category():
    if request.method == 'POST':
        category_name = request.form['name'].strip()

        if not category_name:
            flash('Category name is required.', 'error')
            return render_template('add_category.html')

        if category_name.isdigit():
            flash('Category name cannot be just numbers.', 'error')
            return render_template('add_category.html')

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT name FROM categories WHERE name = %s", (category_name,))
        if cursor.fetchone():
            flash('This category already exists.', 'error')
            cursor.close()
            conn.close()
            return render_template('add_category.html')

        try:
            cursor.execute("INSERT INTO categories (name) VALUES (%s)", (category_name,))
            conn.commit()
            flash('Category added successfully.', 'success')
        except Exception as e:
            conn.rollback()
            flash(f'An error occurred while adding the category: {e}', 'error')
        finally:
            cursor.close()
            conn.close()

        return redirect(url_for('manage_categories'))

    return render_template('add_category.html')

@app.route('/edit_category/<int:category_id>', methods=['GET', 'POST'])
def edit_category(category_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        new_name = request.form['name'].strip()


        if not new_name:
            flash('Category name is required.', 'error')
            return render_template('edit_category.html', category={'id': category_id, 'name': new_name})
        if new_name.isdigit():
            flash('Category name cannot be only numbers.', 'error')
            return render_template('edit_category.html', category={'id': category_id, 'name': new_name})


        cursor.execute("SELECT id FROM categories WHERE name = %s AND id != %s", (new_name, category_id))
        if cursor.fetchone():
            flash('Another category with the same name already exists.', 'error')
            return render_template('edit_category.html', category={'id': category_id, 'name': new_name})

        try:
            cursor.execute("UPDATE categories SET name = %s WHERE id = %s", (new_name, category_id))
            conn.commit()
            flash('Category updated successfully.', 'success')
        except Exception as e:
            conn.rollback()
            error_msg = str(e).lower()
            # Check if the error message is related to a foreign key constraint
            if 'foreign key constraint fails' in error_msg:
                flash('This category cannot be updated because it is in use.', 'error')
            else:
                flash(f'An error occurred while updating the category: {e}', 'error')
        finally:
            cursor.close()
            conn.close()
        
        return redirect(url_for('manage_categories'))

    else:
        cursor.execute("SELECT * FROM categories WHERE id = %s", (category_id,))
        category = cursor.fetchone()
        cursor.close()
        conn.close()

        if not category:
            flash('Category not found.', 'error')
            return redirect(url_for('manage_categories'))

        return render_template('edit_category.html', category=category)

@app.route('/delete_category/<int:category_id>', methods=['POST'])
def delete_category(category_id):
    conn = get_connection()
    cursor = conn.cursor()


    cursor.execute("SELECT COUNT(*) FROM menu_items WHERE category_name = %s", (category_id,))
    count = cursor.fetchone()[0]
    if count > 0:
        flash('Cannot delete category because it is used by menu items.', 'error')
        return redirect(url_for('manage_categories'))

    cursor.execute("DELETE FROM categories WHERE id = %s", (category_id,))
    conn.commit()
    cursor.close()
    conn.close()
    flash('Category deleted successfully.', 'success')
    return redirect(url_for('manage_categories'))

@app.route('/manage_menu_item_ingredients', methods=['GET', 'POST'])
def manage_menu_item_ingredients():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT ingredient_id, name, unit FROM ingredients")
    ingredients = cursor.fetchall()

    cursor.execute("SELECT * FROM menu_items")
    menu_items = cursor.fetchall()

    if request.method == 'POST':
        item_id = request.form.get('item_id')
        ingredient_id = request.form.get('ingredient_id')
        small_quantity = request.form.get('small_quantity', type=float)
        medium_quantity = request.form.get('medium_quantity', type=float)
        large_quantity = request.form.get('large_quantity', type=float)

        if not item_id or not ingredient_id:
            flash('You must select both a menu item and an ingredient.', 'error')
        elif any(q is not None and q <= 0 for q in [small_quantity, medium_quantity, large_quantity]):
            flash('Quantities must be greater than zero.', 'error')
        else:
            try:
                cursor.execute("""
                    INSERT INTO menu_item_ingredients (item_id, ingredient_id, small_quantity, medium_quantity, large_quantity)
                    VALUES (%s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE 
                    small_quantity = VALUES(small_quantity), 
                    medium_quantity = VALUES(medium_quantity), 
                    large_quantity = VALUES(large_quantity)
                """, (item_id, ingredient_id, small_quantity, medium_quantity, large_quantity))
                conn.commit()
                flash('Ingredient mapping updated successfully.', 'success')
            except mysql.connector.Error as err:
                flash(f'An error occurred: {err}', 'error')

    cursor.close()
    conn.close()

    return render_template('manage_menu_item_ingredients.html', menu_items=menu_items, ingredients=ingredients)



@app.route('/save_menu_item_ingredients', methods=['POST'])
def save_menu_item_ingredients():
    menu_item_id = request.form['menu_item']
    ingredient_id = request.form['ingredient']
    quantity_needed = request.form['quantity_needed']

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO menu_item_ingredients (item_id, ingredient_id, quantity_needed) VALUES (%s, %s, %s)", 
                       (menu_item_id, ingredient_id, quantity_needed))
        conn.commit()
        flash('Mapping saved successfully.', 'success')
    except mysql.connector.Error as err:
        flash(f'An error occurred: {err}', 'error')
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('manage_menu_item_ingredients'))



@app.route('/view_discounts')
@admin_required
@login_required
def view_discounts():
    if session.get('role') != 'Admin':
        return redirect(url_for('login'))

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM discounts")
    discounts = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template("view_discounts.html", discounts=discounts)

@app.route('/add_discount', methods=['GET', 'POST'])
def add_discount():
    if session.get('role') != 'Admin':
        return redirect(url_for('login'))

    if request.method == 'POST':
        discount_code = request.form['discount_code'].strip()
        description = request.form['description'].strip()
        discount_percent = request.form.get('discount_percent', type=float)
        start_date = request.form['start_date']
        end_date = request.form['end_date']

        # Basic validation checks
        if not discount_code or not description or discount_percent is None:
            flash('All fields are required.', 'error')
            return render_template("add_discount.html")
        
        if not 0 < discount_percent <= 100:
            flash('Discount percent must be greater than 0 and less than or equal to 100.', 'error')
            return render_template("add_discount.html")
        
        try:
            start_date_obj = datetime.strptime(start_date, '%Y-%m-%dT%H:%M')
            end_date_obj = datetime.strptime(end_date, '%Y-%m-%dT%H:%M')
            if start_date_obj >= end_date_obj:
                flash('End date must be after start date.', 'error')
                return render_template("add_discount.html")
        except ValueError:
            flash('Invalid date format.', 'error')
            return render_template("add_discount.html")

        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("INSERT INTO discounts (discount_code, description, discount_percent, start_date, end_date) VALUES (%s, %s, %s, %s, %s)", (discount_code, description, discount_percent, start_date, end_date))
            conn.commit()
        except Exception as e:
            flash(f'An error occurred while adding the discount: {e}', 'error')
        finally:
            cursor.close()
            conn.close()

        flash('Discount added successfully!', 'success')
        return redirect(url_for('view_discounts'))

    return render_template("add_discount.html")

@app.route('/update_discount/<int:discount_id>', methods=['GET', 'POST'])
def update_discount(discount_id):
    if session.get('role') != 'Admin':
        return redirect(url_for('login'))

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        discount_code = request.form['discount_code'].strip()
        description = request.form['description'].strip()
        discount_percent = request.form.get('discount_percent', type=float)
        start_date = request.form.get('start_date')
        end_date = request.form.get('end_date')

        error = None
        if not discount_code or not description or discount_percent is None:
            error = 'All fields are required.'
        elif discount_percent <= 0 or discount_percent > 100:
            error = 'Discount percent must be greater than 0 and less than or equal to 100.'
        elif start_date >= end_date:
            error = 'End date must be after start date.'

        if error is not None:
            flash(error, 'error')
        else:
            try:
                cursor.execute("UPDATE discounts SET discount_code=%s, description=%s, discount_percent=%s, start_date=%s, end_date=%s WHERE discount_id=%s", 
                               (discount_code, description, discount_percent, start_date, end_date, discount_id))
                conn.commit()
                flash('Discount updated successfully!', 'success')
                return redirect(url_for('view_discounts'))
            except Exception as e:
                conn.rollback()
                flash(f'An error occurred while updating the discount: {e}', 'error')

    cursor.execute("SELECT * FROM discounts WHERE discount_id = %s", (discount_id,))
    discount = cursor.fetchone()
    cursor.close()
    conn.close()

    return render_template("update_discount.html", discount=discount)

@app.template_filter('to_datetime_local')
def to_datetime_local(dt):
    """Convert a datetime object to a string in YYYY-MM-DDTHH:MM format."""
    return dt.strftime('%Y-%m-%dT%H:%M') if dt else ''

@app.route('/delete_discount/<int:discount_id>', methods=['GET', 'POST'])
def delete_discount(discount_id):
    if session.get('role') != 'Admin':
        return redirect(url_for('login'))

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM discounts WHERE discount_id = %s", (discount_id,))
    conn.commit()
    cursor.close()
    conn.close()

    flash('Discount deleted successfully!', 'success')
    return redirect(url_for('view_discounts'))

@app.route('/orders_management')
@login_required
def orders_management():
    if not session.get('logged_in'):
        flash('Please log in to access the menu management.', 'error')
        return redirect(url_for('login'))
    return render_template('orders_management.html')

@app.route('/view_orders')
def view_orders():
    if session.get('role') != 'Admin':  # Ensuring only admin can view orders
        return redirect(url_for('login'))

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    # Fetching orders
    cursor.execute("""
        SELECT o.order_id, o.customer_name, o.customer_email, o.order_date, 
               o.status, o.total_price, o.payment_status, o.payment_method, 
               l.city, l.address AS location_address,
               GROUP_CONCAT(m.name, ':', d.quantity, ':', d.item_price, ':', d.size ORDER BY d.detail_id SEPARATOR '; ') AS order_details
        FROM orders o
        LEFT JOIN order_details d ON o.order_id = d.order_id
        LEFT JOIN menu_items m ON d.item_id = m.item_id
        LEFT JOIN locations l ON o.location_id = l.location_id
        GROUP BY o.order_id
        ORDER BY o.order_date DESC
    """)
    orders = cursor.fetchall()

    # Fetching distinct city and address combinations for the filter
    cursor.execute("SELECT DISTINCT city, address FROM locations ORDER BY city, address")
    locations = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('view_orders.html', orders=orders, locations=locations)


@app.route('/manage_orders/<int:order_id>')
def manage_orders(order_id):
    if 'role' not in session or session['role'] != 'Admin':
        flash("You do not have permission to view this page.", "error")
        return redirect(url_for('login'))

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:
                # Fetch all categories
        cursor.execute("SELECT name FROM categories")
        all_categories = [row['name'] for row in cursor.fetchall()]
        # Fetch the main order details
        cursor.execute("SELECT * FROM orders WHERE order_id = %s", (order_id,))
        order = cursor.fetchone()

        if not order:
            flash('Order not found!', 'error')
            return redirect(url_for('view_orders'))

        # Fetch the items in the order
        cursor.execute("""
            SELECT od.detail_id, od.order_id, od.quantity, od.item_price, od.size, mi.name, mi.item_id
            FROM order_details od
            JOIN menu_items mi ON od.item_id = mi.item_id
            WHERE od.order_id = %s
        """, (order_id,))
        order_items = cursor.fetchall()

        # Fetch all menu items, including size prices for pizzas
        cursor.execute("""
            SELECT mi.*, c.name AS category_name 
            FROM menu_items mi
            JOIN categories c ON mi.category_name = c.name
        """)
        all_menu_items = cursor.fetchall()
        if order:
            order['start_preparation_time'] = order['start_preparation_time'].strftime('%Y-%m-%dT%H:%M') if order['start_preparation_time'] else ''
            order['end_preparation_time'] = order['end_preparation_time'].strftime('%Y-%m-%dT%H:%M') if order['end_preparation_time'] else ''
            order['estimated_completion_time'] = order['estimated_completion_time'].strftime('%Y-%m-%dT%H:%M') if order['estimated_completion_time'] else ''
    except Exception as e:
        flash(str(e), 'error')
    finally:
        cursor.close()
        conn.close()

    return render_template('manage_orders.html', order=order, order_items=order_items, all_menu_items=all_menu_items, all_categories=all_categories)



@app.route('/update_status/<int:order_id>', methods=['POST'])
def update_status(order_id):
    if 'role' not in session or session['role'] != 'Admin':
        flash("You don't have permission to update the order status.", "error")
        return redirect(url_for('login'))

    new_status = request.form.get('status')
    if not new_status:
        flash("Invalid order status.", "error")
        return redirect(url_for('manage_orders', order_id=order_id))

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE orders SET status = %s WHERE order_id = %s", (new_status, order_id))
        conn.commit()
        flash('Order status updated successfully!', 'success')
    except Exception as e:
        conn.rollback()
        flash(str(e), 'error')
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('manage_orders', order_id=order_id))

@app.route('/edit_item/<int:detail_id>', methods=['POST'])
def edit_item(detail_id):
    print("edit_item route triggered for detail_id:", detail_id)
    if 'role' not in session or session['role'] != 'Admin':
        flash("You don't have permission to edit order items.", "error")
        return redirect(url_for('login'))

    new_quantity = request.form.get('quantity', type=int)
    print("New quantity received:", new_quantity)

    if new_quantity is None or new_quantity < 1:
        flash("Invalid quantity.", "error")
        return redirect(request.referrer)

    conn = get_connection()
    cursor = conn.cursor(dictionary=True) 
    try:
        cursor.execute("UPDATE order_details SET quantity = %s WHERE detail_id = %s", (new_quantity, detail_id))
        print("Rows affected:", cursor.rowcount)

        if cursor.rowcount > 0:
            cursor.execute("SELECT order_id FROM order_details WHERE detail_id = %s", (detail_id,))
            order_id = cursor.fetchone()['order_id']
            cursor.execute("SELECT SUM(quantity * item_price) AS total FROM order_details WHERE order_id = %s", (order_id,))
            new_total = cursor.fetchone()['total'] or 0
            cursor.execute("UPDATE orders SET total_price = %s WHERE order_id = %s", (new_total, order_id))
            conn.commit()
            flash('Item quantity updated and total price recalculated successfully!', 'success')
        else:
            flash('No item was updated, please check the details!', 'warning')

    except Exception as e:
        conn.rollback()
        flash(str(e), 'error')
    finally:
        cursor.close()
        conn.close()

    return redirect(request.referrer)



@app.route('/add_item_to_order/<int:order_id>', methods=['POST'])
def add_item_to_order(order_id):
    if 'role' not in session or session['role'] != 'Admin':
        flash("You don't have permission to add items.", "error")
        return redirect(url_for('login'))

    item_id = request.form.get('item_id', type=int)
    size = request.form.get('size', type=str)
    quantity = request.form.get('quantity', type=int)

    # Validate the input data
    if not item_id or quantity is None or quantity < 1:
        flash("Invalid item details. Ensure the item ID is selected and quantity is at least 1.", "error")
        return redirect(url_for('manage_orders', order_id=order_id))

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        # Check if the item exists in the menu
        cursor.execute("SELECT * FROM menu_items WHERE item_id = %s", (item_id,))
        item = cursor.fetchone()
        if not item:
            flash("Item not found.", "error")
            return redirect(url_for('manage_orders', order_id=order_id))

        # Get the price based on the size if applicable
        price = item.get(f'{size}_price') if size in ['small', 'medium', 'large'] else item['price']

        if price is None:
            flash("Item price not found.", "error")
            return redirect(url_for('manage_orders', order_id=order_id))

        # Insert or update the item in the order
        cursor.execute("SELECT * FROM order_details WHERE order_id = %s AND item_id = %s AND size = %s", (order_id, item_id, size))
        existing_item = cursor.fetchone()

        if existing_item:
            new_quantity = existing_item['quantity'] + quantity
            cursor.execute("UPDATE order_details SET quantity = %s WHERE detail_id = %s", (new_quantity, existing_item['detail_id']))
        else:
            cursor.execute("INSERT INTO order_details (order_id, item_id, quantity, item_price, size) VALUES (%s, %s, %s, %s, %s)", 
                           (order_id, item_id, quantity, price, size))

        # Update the total price in the orders table
        cursor.execute("SELECT SUM(quantity * item_price) AS total FROM order_details WHERE order_id = %s", (order_id,))
        new_total = cursor.fetchone()['total'] or 0
        cursor.execute("UPDATE orders SET total_price = %s WHERE order_id = %s", (new_total, order_id))

        conn.commit()
        flash('Item added successfully!', 'success')
    except Exception as e:
        conn.rollback()
        flash("An error occurred while adding the item: " + str(e), 'error')
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('manage_orders', order_id=order_id))






@app.route('/delete_item/<int:detail_id>', methods=['POST'])
def delete_item(detail_id):
    if 'role' not in session or session['role'] != 'Admin':
        flash("You don't have permission to delete order items.", "error")
        return redirect(url_for('login'))

    conn = get_connection()
    cursor = conn.cursor(dictionary=True) 
    try:
        cursor.execute("SELECT order_id FROM order_details WHERE detail_id = %s", (detail_id,))
        order_id = cursor.fetchone()['order_id']

        cursor.execute("DELETE FROM order_details WHERE detail_id = %s", (detail_id,))

        # Recalculate the total price after deleting the item
        cursor.execute("SELECT SUM(quantity * item_price) AS total FROM order_details WHERE order_id = %s", (order_id,))
        new_total = cursor.fetchone()['total'] or 0

        cursor.execute("UPDATE orders SET total_price = %s WHERE order_id = %s", (new_total, order_id))

        conn.commit()
        flash('Item deleted and total price recalculated successfully!', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Error deleting item: {e}', 'error')
    finally:
        cursor.close()
        conn.close()

    return redirect(request.referrer)


@app.route('/update_customer_info/<int:order_id>', methods=['POST'])
def update_customer_info(order_id):
    if 'role' not in session or session['role'] != 'Admin':
        flash("You don't have permission to edit customer info.", "error")
        return redirect(url_for('login'))

    customer_name = request.form.get('customer_name')
    customer_email = request.form.get('customer_email')

    if not customer_name or not customer_email:
        flash("Customer name and email cannot be empty.", "error")
        return redirect(url_for('manage_orders', order_id=order_id))

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE orders 
            SET customer_name = %s, customer_email = %s 
            WHERE order_id = %s
        """, (customer_name, customer_email, order_id))
        conn.commit()
        flash('Customer information updated successfully!', 'success')
    except Exception as e:
        conn.rollback()
        flash(str(e), 'error')
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('manage_orders', order_id=order_id))

@app.route('/update_payment_info/<int:order_id>', methods=['POST'])
def update_payment_info(order_id):
    if 'role' not in session or session['role'] != 'Admin':
        flash("You don't have permission to edit payment info.", "error")
        return redirect(url_for('login'))

    payment_status = request.form.get('payment_status')
    payment_method = request.form.get('payment_method')

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE orders 
            SET payment_status = %s, payment_method = %s 
            WHERE order_id = %s
        """, (payment_status, payment_method, order_id))
        conn.commit()
        flash('Payment information updated successfully!', 'success')
    except Exception as e:
        conn.rollback()
        flash(str(e), 'error')
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('manage_orders', order_id=order_id))

@app.route('/update_start_preparation_time/<int:order_id>', methods=['POST'])
def update_start_preparation_time(order_id):
    if 'role' not in session or session['role'] != 'Admin':
        flash("You don't have permission to update the start preparation time.", "error")
        return redirect(url_for('manage_orders', order_id=order_id))

    start_preparation_time = request.form.get('start_preparation_time')

    if not start_preparation_time:
        flash("Invalid start preparation time provided.", "error")
        return redirect(url_for('manage_orders', order_id=order_id))

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE orders 
            SET start_preparation_time = %s 
            WHERE order_id = %s
        """, (start_preparation_time, order_id))
        conn.commit()
        flash('Start preparation time updated successfully!', 'success')
    except Exception as e:
        conn.rollback()
        flash(str(e), 'error')
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('manage_orders', order_id=order_id))
@app.route('/update_end_preparation_time/<int:order_id>', methods=['POST'])
def update_end_preparation_time(order_id):
    if 'role' not in session or session['role'] != 'Admin':
        flash("You don't have permission to update the end preparation time.", "error")
        return redirect(url_for('manage_orders', order_id=order_id))

    end_preparation_time = request.form.get('end_preparation_time')

    if not end_preparation_time:
        flash("Invalid end preparation time provided.", "error")
        return redirect(url_for('manage_orders', order_id=order_id))

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE orders 
            SET end_preparation_time = %s 
            WHERE order_id = %s
        """, (end_preparation_time, order_id))
        conn.commit()
        flash('End preparation time updated successfully!', 'success')
    except Exception as e:
        conn.rollback()
        flash(str(e), 'error')
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('manage_orders', order_id=order_id))
@app.route('/update_estimated_completion_time/<int:order_id>', methods=['POST'])
def update_estimated_completion_time(order_id):
    if 'role' not in session or session['role'] != 'Admin':
        flash("You don't have permission to update the estimated completion time.", "error")
        return redirect(url_for('manage_orders', order_id=order_id))

    estimated_completion_time = request.form.get('estimated_completion_time')

    if not estimated_completion_time:
        flash("Invalid estimated completion time provided.", "error")
        return redirect(url_for('manage_orders', order_id=order_id))

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE orders 
            SET estimated_completion_time = %s 
            WHERE order_id = %s
        """, (estimated_completion_time, order_id))
        conn.commit()
        flash('Estimated completion time updated successfully!', 'success')
    except Exception as e:
        conn.rollback()
        flash(str(e), 'error')
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('manage_orders', order_id=order_id))


@app.route('/update_order/<int:order_id>', methods=['POST'])
def update_order(order_id):
    if request.method == 'POST':
        status = request.form['status']
        payment_status = request.form['payment_status']

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE orders SET status = %s, payment_status = %s WHERE order_id = %s", (status, payment_status, order_id))
        conn.commit()
        cursor.close()
        conn.close()

        flash('Order updated successfully!', 'success')
        return redirect(url_for('manage_orders'))


@app.route('/kitchen')
@login_required
def kitchen_dashboard():
    if session.get('role') != 'Kitchen Staff':
        return "Access Denied", 403

    user_id = session.get('user_id')
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)


    cursor.execute("SELECT location_id FROM users WHERE user_id = %s", (user_id,))
    user_location = cursor.fetchone()

    if not user_location or not user_location['location_id']:
        flash('Location not set for this user', 'error')
        return redirect(url_for('dashboard'))

    cursor.execute("""
        SELECT *, estimated_completion_time FROM orders 
        WHERE status IN ('Placed', 'Preparing') AND location_id = %s
        ORDER BY order_date ASC
    """, (user_location['location_id'],))
    orders = cursor.fetchall()

    for order in orders:
        cursor.execute("""
            SELECT od.quantity, mi.name, od.size, od.item_price
            FROM order_details od
            JOIN menu_items mi ON od.item_id = mi.item_id
            WHERE od.order_id = %s
        """, (order['order_id'],))
        order['details'] = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('kitchen_dashboard.html', orders=orders)





@app.context_processor
def context_processor():
    def get_order_details(order_id):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT od.quantity, mi.name, od.size, od.item_price
            FROM order_details od
            JOIN menu_items mi ON od.item_id = mi.item_id
            WHERE od.order_id = %s
        """, (order_id,))
        items = cursor.fetchall()
        cursor.close()
        conn.close()
        return items

    return dict(get_order_details=get_order_details)




@app.route('/update_order_status/<int:order_id>/<new_status>')
def update_order_status(order_id, new_status):
    if session.get('role') != 'Kitchen Staff':
        return "Access Denied", 403

    valid_statuses = ['Preparing', 'Completed', 'Pending', 'Cancelled']
    if new_status not in valid_statuses:
        flash('Invalid status update attempted.', 'error')
        return redirect(url_for('kitchen_dashboard'))

    conn = get_connection()
    cursor = conn.cursor()
    current_time = datetime.now()

    if new_status == 'Preparing':
        average_preparation_time = calculate_average_preparation_time() or 30  # Default to 30 minutes if no average is available
        estimated_completion_time = current_time + timedelta(minutes=average_preparation_time)
        cursor.execute("""
            UPDATE orders 
            SET status = %s, start_preparation_time = %s, estimated_completion_time = %s 
            WHERE order_id = %s
        """, (new_status, current_time, estimated_completion_time, order_id))
    elif new_status == 'Completed':
        cursor.execute("""
            UPDATE orders 
            SET status = %s, end_preparation_time = %s 
            WHERE order_id = %s
        """, (new_status, current_time, order_id))
    elif new_status in ['Pending', 'Cancelled']:
        cursor.execute("""
            UPDATE orders 
            SET status = %s 
            WHERE order_id = %s
        """, (new_status, order_id))

    conn.commit()
    cursor.close()
    conn.close()

    flash(f'Order status updated to {new_status}.', 'success')
    return redirect(url_for('kitchen_dashboard'))




@app.route('/fetch_orders')
def fetch_orders():
    if session.get('role') != 'Kitchen Staff':
        return jsonify({'error': 'Access Denied'}), 403

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM orders WHERE status IN ('Placed', 'Preparing') ORDER BY order_date ASC")
    orders = cursor.fetchall()
    cursor.close()
    conn.close()

    # Assuming you need to attach order details to each order
    for order in orders:
        order['details'] = get_order_details(order['order_id'])

    return jsonify({'orders': orders})

def get_order_details(order_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT od.quantity, mi.name AS item_name, od.size, od.item_price
        FROM order_details od
        JOIN menu_items mi ON od.item_id = mi.item_id
        WHERE od.order_id = %s
    """, (order_id,))
    items = cursor.fetchall()
    cursor.close()
    conn.close()
    return items

@app.route('/update_estimated_time/<int:order_id>', methods=['POST'])
def update_estimated_time(order_id):
    if session.get('role') != 'Kitchen Staff':
        return "Access Denied", 403

    estimated_time = request.form.get('estimated_time')  # Assuming the time is submitted via a form
    if not estimated_time:
        flash('Estimated time is missing!', 'error')
        return redirect(url_for('kitchen_dashboard'))

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE orders SET estimated_completion_time = %s WHERE order_id = %s", (estimated_time, order_id))
        conn.commit()
        flash('Estimated completion time updated successfully!', 'success')
    except Exception as e:
        conn.rollback()
        flash('An error occurred: ' + str(e), 'error')
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('kitchen_dashboard'))

def calculate_average_preparation_time():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT TIMESTAMPDIFF(MINUTE, start_preparation_time, end_preparation_time) AS preparation_time
            FROM orders
            WHERE status = 'Completed'
            AND end_preparation_time IS NOT NULL
            AND start_preparation_time IS NOT NULL
            AND end_preparation_time >= CURDATE() - INTERVAL 7 DAY
        """)
        recent_times = cursor.fetchall()

        times = [time['preparation_time'] for time in recent_times if time['preparation_time'] is not None]

        if times:
            average_time = np.mean(times)
            return average_time
        else:
            return None
    except Exception as e:
        print("An error occurred:", e)  # Debugging line
        return None
    finally:
        cursor.close()
        conn.close()

    
@app.route('/choose_report')
def choose_report():
    if 'username' in session:
        return render_template('choose_report.html')
    else:
        return redirect(url_for('login'))

@app.route('/report_form')
def report_form():
    if 'username' in session and session.get('role') == 'Admin':
        return render_template('report_form.html')
    else:
        flash("You do not have permission to access this page.", "danger")
        return redirect(url_for('dashboard'))

@app.route('/generate_reports', methods=['GET', 'POST'])
def generate_reports():
    if 'username' not in session or session.get('role') != 'Admin':
        flash("You do not have permission to perform this action.", "danger")
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        start_date = request.form['start_date']
        end_date = request.form['end_date']
        location_id = request.form['location_id']

        db_connection = get_connection()
        cursor = db_connection.cursor(dictionary=True)
        query = """
        SELECT
    DATE_FORMAT(reservation_start_time, '%Y-%m-01') AS month,
    COUNT(*) AS total_reservations,
    SUM(CASE WHEN status = 'Cancelled' AND location_id = %s THEN 1 ELSE 0 END) AS cancelled_reservations
FROM
    reservations
WHERE
    reservation_start_time BETWEEN %s AND %s AND location_id = %s
GROUP BY
    month
ORDER BY
    month;

        """
        cursor.execute(query, (location_id, start_date, end_date, location_id))
        result = cursor.fetchall()
        cursor.close()
        db_connection.close()

        if not result:
            flash('No data available for the selected time span and location.')
            return redirect(url_for('report_form'))

        df = pd.DataFrame(result)
        df['month'] = pd.to_datetime(df['month']).dt.month.apply(lambda x: calendar.month_name[x])

        # Plotting
        fig, ax = plt.subplots(2, 1, figsize=(10, 12))

        # Total Reservations
        ax[0].bar(df['month'], df['total_reservations'], color='skyblue')
        ax[0].set_title('Total Reservations by Month')
        ax[0].set_xlabel('Month')
        ax[0].set_ylabel('Number of Reservations')
        ax[0].set_ylim(0, 100)  # Adjust y-axis limits
        ax[0].yaxis.set_major_locator(MaxNLocator(integer=True))  # Ensure integer ticks on y-axis

        # Cancelled Reservations
        ax[1].bar(df['month'], df['cancelled_reservations'], color='salmon')
        ax[1].set_title('Cancelled Reservations by Month')
        ax[1].set_xlabel('Month')
        ax[1].set_ylabel('Number of Cancellations')
        ax[1].set_ylim(0, 100)  # Adjust y-axis limits
        ax[1].yaxis.set_major_locator(MaxNLocator(integer=True))  # Ensure integer ticks on y-axis

        plt.tight_layout()

        img = BytesIO()
        plt.savefig(img, format='png', bbox_inches='tight')
        img.seek(0)
        plot_url = base64.b64encode(img.getvalue()).decode('utf8')

        return render_template('report_view.html', plot_url=plot_url)
    else:
        return redirect(url_for('report_form'))


@app.route('/order_report_form')
def order_report_form():
    if 'username' in session and session.get('role') == 'Admin':
        return render_template('order_report_form.html')
    else:
        flash("You do not have permission to access this page.", "danger")
        return redirect(url_for('dashboard'))

@app.route('/order_generate_reports', methods=['GET', 'POST'])
def order_generate_reports():
    if 'username' not in session or session.get('role') != 'Admin':
        flash("You do not have permission to perform this action.", "danger")
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        start_date = request.form['start_date']
        end_date = request.form['end_date']
        location_id = request.form['location_id']

        db_connection = get_connection()
        cursor = db_connection.cursor(dictionary=True)
        query = """
        SELECT
    DATE_FORMAT(order_date, '%Y-%m-01') AS month,
    AVG(TIMESTAMPDIFF(MINUTE, start_preparation_time, end_preparation_time)) AS average_completion_time
FROM
    orders
WHERE
    order_date BETWEEN %s AND %s
    AND location_id = %s
    AND start_preparation_time IS NOT NULL
    AND end_preparation_time IS NOT NULL
GROUP BY
    month
ORDER BY
    month;
        """
        cursor.execute(query, (start_date, end_date, location_id))
        result = cursor.fetchall()
        cursor.close()
        db_connection.close()

        if not result:
            flash('No data available for the selected time span and location.', 'info')
            return redirect(url_for('order_report_form'))

        df = pd.DataFrame(result)
        df['month'] = pd.to_datetime(df['month']).dt.month.apply(lambda x: calendar.month_name[x])

        # Plotting
        fig, ax = plt.subplots(figsize=(10, 6))

        ax.bar(df['month'], df['average_completion_time'], color='lightgreen')
        ax.set_title('Average Order Completion Time by Month')
        ax.set_xlabel('Month')
        ax.set_ylabel('Average Completion Time (minutes)')
        ax.set_ylim(0, df['average_completion_time'].max() + 10)  # Adjust y-axis limits
        ax.yaxis.set_major_locator(MaxNLocator(integer=True))  # Ensure integer ticks on y-axis

        plt.tight_layout()

        img = BytesIO()
        plt.savefig(img, format='png', bbox_inches='tight')
        img.seek(0)
        plot_url = base64.b64encode(img.getvalue()).decode('utf8')

        return render_template('order_report_view.html', plot_url=plot_url)
    else:
        return redirect(url_for('order_report_form'))
    
@app.route('/make_reservation', methods=['GET', 'POST'])
def make_reservation():
    if request.method == 'POST':
        date = request.form.get('date')
        start_time = request.form.get('start_time')
        end_time = request.form.get('end_time')
        number_guests = request.form.get('number_guests', type=int)
        email = request.form.get('email')
        location_id = request.form.get('location_id')
        name = request.form.get('name')

        if not (date and start_time and end_time and number_guests and email and location_id and name):
            flash('Please fill in all fields.', 'error')
            return redirect(url_for('make_reservation'))

        start_datetime = datetime.strptime(f'{date} {start_time}', '%Y-%m-%d %H:%M')
        end_datetime = datetime.strptime(f'{date} {end_time}', '%Y-%m-%d %H:%M')

        if start_datetime < datetime.now():
            flash('Cannot make reservations in the past.', 'error')
            return redirect(url_for('make_reservation'))

        if start_datetime >= end_datetime:
            flash('End time must be after start time.', 'error')
            return redirect(url_for('make_reservation'))

        try:
            conn = get_connection()
            cursor = conn.cursor()

            # Retrieve available table numbers for the specified location and time slot
            cursor.execute("""
                SELECT DISTINCT table_number FROM reservations
                WHERE location_id = %s 
                AND ((reservation_start_time <= %s AND reservation_end_time >= %s)
                OR (reservation_start_time <= %s AND reservation_end_time >= %s))
            """, (location_id, start_datetime, start_datetime, end_datetime, end_datetime))
            reserved_tables = [row[0] for row in cursor.fetchall()]

            available_table_numbers = [i for i in range(1, 11) if i not in reserved_tables]

            if not available_table_numbers:
                flash('All tables are fully booked for this time slot.', 'error')
                return redirect(url_for('make_reservation'))

            table_number = available_table_numbers[0]  # Choose the first available table

            cursor.execute("""
                INSERT INTO reservations (name, email, location_id, reservation_start_time, reservation_end_time, number_of_guests, table_number)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (name, email, location_id, start_datetime, end_datetime, number_guests, table_number))
            conn.commit()

            reservation_id = cursor.lastrowid
            flash('Reservation successful!', 'success')

            return redirect(url_for('reservation_details', reservation_id=reservation_id))
        except mysql.connector.Error as err:
            flash(f'Database error: {err}', 'error')
        finally:
            if conn.is_connected():
                cursor.close()
                conn.close()

    current_date = datetime.now().strftime('%Y-%m-%d')
    current_hour = datetime.now().hour
    current_minute = datetime.now().minute

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT location_id, city FROM locations")
    locations = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template('make_reservation.html', current_date=current_date, current_hour=current_hour, current_minute=current_minute, locations=locations)
@app.route('/reservation_details/<int:reservation_id>')
@admin_required
@login_required
def reservation_details(reservation_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT r.reservation_id, r.reservation_start_time, r.reservation_end_time, r.number_of_guests, r.status, r.table_number,
               r.name, l.city, l.address
        FROM reservations r
        LEFT JOIN locations l ON r.location_id = l.location_id
        WHERE r.reservation_id = %s
    """, (reservation_id,))
    reservation = cursor.fetchone()
    cursor.close()
    conn.close()

    if reservation:
        reservation_details = {
            'reservation_id': reservation[0],
            'reservation_start_time': reservation[1].strftime('%Y-%m-%d %H:%M') if reservation[1] else 'N/A',
            'reservation_end_time': reservation[2].strftime('%Y-%m-%d %H:%M') if reservation[2] else 'N/A',
            'number_of_guests': reservation[3],
            'status': reservation[4],
            'table_number': reservation[5],
            'name': reservation[6],
            'location': f"{reservation[7]}, {reservation[8]}" if reservation[7] and reservation[8] else "N/A"
        }
        return render_template('reservation_details.html', reservation=reservation_details)
    else:
        flash('Reservation not found.')
        return redirect(url_for('make_reservation'))
if __name__ == '__main__':
    app.run(debug = True, port=9006)
