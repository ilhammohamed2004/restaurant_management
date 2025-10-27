from flask import Flask, render_template, request, redirect, url_for, flash, session
from datetime import datetime, timedelta
from flask_mail import Mail, Message
from functools import wraps
import mysql.connector
from mysql.connector import Error
from werkzeug.security import generate_password_hash
from werkzeug.security import check_password_hash
import re
from mysql.connector import IntegrityError
import qrcode
from flask import Flask, send_file
from io import BytesIO
from decimal import Decimal
from flask_mail import Mail, Message
import smtplib
from flask import render_template, request, redirect, url_for



app = Flask(__name__)
app.secret_key = 'Hilali11'

def get_connection():
    return mysql.connector.connect(host='127.0.0.1', port='3306', user='root', password='', database='HRMS2')

@app.route('/')
def home():
    location_id = request.args.get('location_id', '1')
    
    session['location_id'] = location_id
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM categories")
    categories = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('categories.html', categories=categories)

@app.route('/menu/<category_name>')
def show_menu(category_name):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Query to select items from a specific category
    query = """
        SELECT item_id, name, description, category_name, price, small_price, medium_price, large_price 
        FROM menu_items 
        WHERE category_name = %s
    """
    cursor.execute(query, (category_name,))
    menu_items = cursor.fetchall()
    
    cursor.close()
    conn.close()
    
    return render_template('menu.html', menu_items=menu_items, category_name=category_name)

@app.route('/categories')
def categories():
    location_id = request.args.get('location_id')
    if location_id:
        session['location_id'] = location_id
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM categories")
    categories = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('categories.html', categories=categories)

@app.route('/add_to_basket', methods=['POST'])
def add_to_basket():
    item = request.json
    if 'basket' not in session:
        session['basket'] = []

    item_size = item.get('size', 'default').lower()  # Transforming to lowercase and setting a default if not provided
    if item_size not in ['small', 'medium', 'large']:
        item_size = 'default'  # Replace 'default' with a valid ENUM value or handle the error

    item['size'] = item_size  # Ensure the item size in the session is correct

    # Update the item quantity if it exists
    existing_item = next((x for x in session['basket'] if x['item_id'] == item['item_id'] and x['size'] == item['size']), None)
    if existing_item:
        existing_item['quantity'] += item['quantity']
    else:
        session['basket'].append(item)

    session.modified = True
    return {'status': 'success', 'basket': session['basket']}

@app.route('/basket')
def basket():
    return render_template('basket.html')
@app.route('/update_basket', methods=['POST'])
def update_basket():
    basket = request.json.get('basket')
    if basket is not None:
        session['basket'] = basket
        return {'status': 'success'}
    return {'status': 'error'}

@app.route('/apply_discount', methods=['POST'])
def apply_discount():
    discount_code = request.form['discount_code']
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Check if the discount code exists and is active
    cursor.execute("SELECT * FROM discounts WHERE discount_code = %s AND status = 'active'", (discount_code,))
    discount = cursor.fetchone()

    if discount:
        # Assuming you have a session variable 'total' to apply the discount
        total = session.get('total', 0)
        discount_amount = total * (discount['discount_percent'] / 100)
        final_total = total - discount_amount

        session['discount_amount'] = discount_amount
        session['final_total'] = final_total
        flash('Discount applied successfully!')
    else:
        flash('Invalid or expired discount code!')

    cursor.close()
    conn.close()
    return redirect(url_for('basket'))

@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    if 'basket' not in session or not session['basket']:
        flash('Your basket is empty!', 'error')
        return redirect(url_for('basket'))

    customer_info = session.get('customer_info', {})
    customer_email = customer_info.get('email')
    subtotal = sum(Decimal(item['price']) * item['quantity'] for item in session['basket'])
    service_fee = subtotal * Decimal('0.10')  # Assuming a 10% service fee.
    grand_total = subtotal + service_fee
    discount_applied = False
    discount_amount = Decimal(0)

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    # Retrieve customer points
    customer_points = 0  # Default to 0 points
    if customer_email:
        cursor.execute("SELECT points FROM customers WHERE email = %s", (customer_email,))
        customer_record = cursor.fetchone()
        if customer_record:
            customer_points = customer_record['points']
            session['customer_points'] = customer_points
        else:
            # If customer doesn't exist, set points to 0
            session['customer_points'] = 0

    if request.method == 'POST':
        discount_code = request.form.get('discount_code', '').strip()
        if discount_code:
            cursor.execute("SELECT * FROM discounts WHERE BINARY discount_code = %s AND status = 'active' AND NOW() BETWEEN start_date AND end_date", (discount_code,))
            discount = cursor.fetchone()
            if discount:
                discount_percent = Decimal(discount['discount_percent'])
                discount_amount = subtotal * (discount_percent / Decimal(100))
                grand_total = subtotal - discount_amount + service_fee
                discount_applied = True
                flash('Discount applied successfully!', 'success')
            else:
                flash('Invalid or expired discount code!', 'error')

    # Check for a free order condition
    if customer_points >= 100 and grand_total < 10:
        session['order_is_free'] = True
        flash('You qualify for a free order based on your points!', 'success')
        return redirect(url_for('place_order'))  # Redirect directly to place_order for free orders
    
    session['order_is_free'] = False

    session['service_fee'] = float(service_fee)
    session['grand_total'] = float(grand_total)
    session['discount_amount'] = float(discount_amount)

    return render_template('checkout.html', basket=session['basket'], subtotal=subtotal, discount_applied=discount_applied, discount_amount=discount_amount, total_price=grand_total, service_fee=service_fee)

@app.route('/payment', methods=['GET', 'POST'])
def payment():
    if request.method == 'GET':
        # Store customer information in session
        session['customer_info'] = {
            'name': request.args.get('customer_name'),
            'email': request.args.get('customer_email')
        }
    if request.method == 'POST':
        # Assuming you have a form for payment details on the payment.html
        card_name = request.form.get('cardName')
        card_number = request.form.get('cardNumber')
        exp_month = request.form.get('expMonth')
        exp_year = request.form.get('expYear')
        cvv = request.form.get('cvv')
        if not all([card_name, card_number, exp_month, exp_year, cvv]):
            flash('All fields are required!', 'error')
            return render_template('payment.html')

        if len(card_number) != 16 or not card_number.isdigit():
            flash('Invalid card number. It should be 16 digits.', 'error')
            return render_template('payment.html')


        # Retrieve total price and customer information
        total_price = sum(item['price'] * item['quantity'] for item in session.get('basket', []))


        # Process the payment
        payment_status = process_payment(
            card_name=card_name,
            card_number=card_number,
            exp_month=exp_month,
            exp_year=exp_year,
            cvv=cvv,
            total_price=total_price,

        )
        total_price = session.get('grand_total', 0)
        if payment_status['success']:
            session.pop('basket', None)  # Clear the basket after successful payment
            # Redirect to order confirmation with a success message
            flash('Payment successful! Your order is confirmed.', 'success')
            return redirect(url_for('bill'))
        else:
            #total_price = session.get('grand_total', 0)
            # Stay on the payment page and flash the error message
            flash(payment_status['message'], 'error')
            print("Current session data:", session)

            return render_template('payment.html', total_price=total_price)

    # If it's a GET request, just display the payment form
    total_price = session.get('grand_total', 0)
    current_year = datetime.now().year
    years_range = range(current_year, current_year + 20)
    return render_template('payment.html', total_price=total_price, years_range=years_range, current_year=current_year)

def process_payment(card_name, card_number, exp_month, exp_year, cvv, total_price, customer_info):
    """
    Simulate the payment process.
    """
    try:
        # Simulated validation of card details (you can expand this with more detailed checks)
        if not (card_name and card_number and exp_month and exp_year and cvv):
            return {'success': False, 'message': 'Missing card details'}

        # Simulate card expiry check
        current_year = datetime.now().year
        current_month = datetime.now().month
        if int(exp_year) < current_year or (int(exp_year) == current_year and int(exp_month) < current_month):
            return {'success': False, 'message': 'Card has expired'}

        # Simulate CVV check (just checking if it's 3 or 4 digits)
        if not (cvv.isdigit() and len(cvv) in [3, 4]):
            return {'success': False, 'message': 'Invalid CVV'}

        # Assume the card details are valid and the transaction is successful
        print(f"Processing payment of ${total_price}...")
        # This is where integration with an actual payment processor would occur

        # Simulate a successful payment transaction
        return {'success': True, 'message': 'Payment processed successfully.'}

    except Exception as e:
        #Log the error, e.g., to a file or a logging service
        print(f"Payment processing error: {str(e)}")
        return {'success': False, 'message': 'An error occurred while processing the payment.'}

@app.route('/place_order', methods=['GET', 'POST'])
def place_order():
    location_id = session.get('location_id') or request.form.get('location_id')
    if not location_id:
        flash('Location ID is missing!', 'error')
        return redirect(url_for('error_page'))
    
    if 'basket' not in session or not session['basket']:
        flash('Your basket is empty!', 'error')
        return redirect(url_for('basket'))

    customer_info = session.get('customer_info', {})
    customer_name = customer_info.get('name')
    customer_email = customer_info.get('email')
    
    if not customer_name or not customer_email:
        flash('Customer information is missing!', 'error')
        return redirect(url_for('checkout'))

    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # Retrieve or insert the customer and update points
        cursor.execute("SELECT customer_id, points FROM customers WHERE email = %s", (customer_email,))
        customer_record = cursor.fetchone()

        if customer_record:
            customer_id, existing_points = customer_record
            order_is_free = session.get('order_is_free', False)
            if order_is_free:
                total_price = 0  # Set total price to 0 if the order is free
                new_points = 0  # Reset points if the order is free
                payment_status = 'Paid'  # Set payment status to Paid for free orders
                payment_method = 'Points Redemption'  # Set payment method for free orders
            else:
                total_price = session.get('grand_total')
                new_points = existing_points + 10  # Adjust per your points logic
                payment_status = 'Paid'  # Normally set payment status based on your application logic
                payment_method = 'Credit Card'  # Set payment method for paid orders
                
            cursor.execute("UPDATE customers SET points = %s WHERE customer_id = %s", (new_points, customer_id))
        else:
            # Insert new customer if not exists
            cursor.execute("INSERT INTO customers (customer_name, email, points) VALUES (%s, %s, %s)", (customer_name, customer_email, 10))
            conn.commit()  # Commit the insert operation
            
            # Retrieve the newly inserted customer_id
            cursor.execute("SELECT LAST_INSERT_ID()")
            customer_id = cursor.fetchone()[0]
            total_price = session.get('grand_total')
            payment_status = 'Paid'  # Normally set payment status based on your application logic
            payment_method = 'Credit Card'  # Set payment method for paid orders

        # Insert the order details
        current_time = datetime.now()
        cursor.execute("""
            INSERT INTO orders (customer_id, total_price, payment_status, payment_method, location_id, start_preparation_time, customer_name, customer_email)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (customer_id, total_price, payment_status, payment_method, location_id, current_time, customer_name, customer_email))
        
        order_id = cursor.lastrowid
        session['order_id'] = order_id

        # Inserting order details and updating inventory
        order_details = []
        for item in session['basket']:
            item_size = item.get('size', None)  # Ensure this is a valid value for your column
            detail_query = """
                INSERT INTO order_details (order_id, item_id, quantity, item_price, size)
                VALUES (%s, %s, %s, %s, %s)
            """
            try:
                cursor.execute(detail_query, (order_id, item['item_id'], item['quantity'], item['price'], item_size))
            except mysql.connector.Error as err:
                print(f"Error inserting order detail: {err}")
            order_details.append({
                'name': item['name'],
                'quantity': item['quantity'],
                'price': item['price'],
                'size': item_size,
                'subtotal': item['quantity'] * item['price']
            })

            # Update branch inventory based on the ordered items
            update_branch_inventory_on_order(item['item_id'], item['quantity'], item_size, location_id)

        conn.commit()
        flash('Order placed successfully!', 'success')

        # Set customer_info and order_details in the session
        session['customer_info'] = customer_info
        session['order_details'] = order_details
        
        # Clear the basket after placing the order
        session.pop('basket', None)
        
        # Redirect to the bill route
        return redirect(url_for('bill'))

    except mysql.connector.Error as err:
        print(f"Error: {err}")
        conn.rollback()
        flash('An error occurred. Please try again.', 'error')
        return redirect(url_for('basket'))

    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()

def get_menu_item_ingredients(menu_item_id, size):
    conn = get_connection()
    ingredients = []
    try:
        cursor = conn.cursor()
        size_column = '{}_quantity'.format(size)  
        cursor.execute("SELECT ingredient_id, {} FROM menu_item_ingredients WHERE item_id = %s".format(size_column), (menu_item_id,))
        ingredients = cursor.fetchall()
    except mysql.connector.Error as err:
        print("Error fetching ingredients for item {} and size {}: {}".format(menu_item_id, size, err))
    finally:
        cursor.close()
        conn.close()
    return ingredients

def update_branch_inventory_on_order(menu_item_id, quantity, item_size, location_id):
    print(f"Updating inventory for Menu Item ID: {menu_item_id}, Quantity: {quantity}, Size: {item_size}, Location ID: {location_id}")
    ingredients = get_menu_item_ingredients(menu_item_id, item_size)

    if not ingredients:
        print(f"No ingredients found for item ID {menu_item_id} and size {item_size}")

    for ingredient in ingredients:
        ingredient_id, quantity_needed = ingredient
        total_quantity_used = quantity_needed * quantity if quantity_needed else 0
        print(f"Ingredient ID: {ingredient_id}, Quantity Needed: {quantity_needed}, Total Quantity Used: {total_quantity_used}")
        reduce_branch_stock_level(ingredient_id, total_quantity_used, location_id)

def reduce_branch_stock_level(ingredient_id, quantity_used, location_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        
        # Update the stock level
        cursor.execute("""
            UPDATE branch_ingredients 
            SET quantity_in_stock = GREATEST(quantity_in_stock - %s, 0) 
            WHERE ingredient_id = %s AND location_id = %s
        """, (quantity_used, ingredient_id, location_id))
        conn.commit()

        # Fetch the ingredient name and location details
        cursor.execute("SELECT name FROM ingredients WHERE ingredient_id = %s", (ingredient_id,))
        ingredient_info = cursor.fetchone()
        ingredient_name = ingredient_info[0] if ingredient_info else "Unknown Ingredient"

        cursor.execute("SELECT address, city FROM locations WHERE location_id = %s", (location_id,))
        location_info = cursor.fetchone()
        address, city = location_info if location_info else ("Unknown Address", "Unknown City")

        # Check the new stock level against the reorder level
        cursor.execute("""
            SELECT quantity_in_stock, reorder_level
            FROM branch_ingredients
            WHERE ingredient_id = %s AND location_id = %s
        """, (ingredient_id, location_id))
        stock_info = cursor.fetchone()

        if stock_info and stock_info[0] <= stock_info[1]:
            # The stock is below or equal to the reorder level; trigger a notification
            print(f"Stock for ingredient {ingredient_name} (ID {ingredient_id}) at location {location_id} is low: {stock_info[0]} units remaining.")
            send_low_stock_email(ingredient_name, ingredient_id, location_id, address, city, stock_info[0])

    except mysql.connector.Error as err:
        print("Error updating stock:", err)
        conn.rollback()
    finally:
        cursor.close()
        conn.close()

def send_low_stock_email(ingredient_name, ingredient_id, location_id, address, city, stock_level):
    msg = Message("Low Stock Alert",
                  sender="abufheed1@gmail.com",
                  recipients=["abufheed1@gmail.com"])  # or any recipients you want
    msg.body = f"""
    Alert: The stock for {ingredient_name} (ID {ingredient_id}) at location {location_id} is low.
    Location Address: {address}, {city}
    Current stock level: {stock_level}
    Please consider restocking soon.
    """
    mail.send(msg)

@app.route('/bill')
def bill():
    print("Session Data:", session)  # Print out session data for debugging

    if 'customer_info' not in session or 'order_details' not in session:
        flash('Customer information or order details are missing!', 'error')
        return redirect(url_for('home'))

    customer_info = session.get('customer_info')
    order_details = session.get('order_details')
    subtotal = sum(item['price'] * item['quantity'] for item in order_details)
    service_fee = session.get('service_fee', 0)
    discount_amount = session.get('discount_amount', 0)
    grand_total = session.get('grand_total', 0)
    order_id = session.get('order_id')

    # Render the bill to a string to send via email
    rendered_bill = render_template(
        'email_bill.html',
        customer_info=customer_info,
        order_details=order_details,
        subtotal=subtotal,
        service_fee=service_fee,
        discount_amount=discount_amount,
        grand_total=grand_total,
        order_id=order_id
    )

    # Send the email
    send_email(customer_info['email'], "Your Bill", rendered_bill)

    return render_template(
        'bill.html',
        customer_info=customer_info,
        order_details=order_details,
        subtotal=subtotal,
        service_fee=service_fee,
        discount_amount=discount_amount,
        grand_total=grand_total,
        order_id=order_id
    )




app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'abufheed1@gmail.com'
app.config['MAIL_PASSWORD'] = 'pusw gejr cnbk xbph'
app.config['MAIL_DEFAULT_SENDER'] = 'abufheed1@gmail.com'
mail = Mail(app)


try:
    server = smtplib.SMTP('smtp.gmail.com', 587)
    server.starttls()
    server.login('abufheed1@gmail.com', 'pusw gejr cnbk xbph')
    print("Connected to SMTP server successfully.")
except Exception as e:
    print(f"Failed to connect to SMTP server: {e}")
def send_email(customer_email, subject, html_body):
    msg = Message(subject, recipients=[customer_email], html=html_body)
    mail.send(msg)

@app.route('/generate_qr/<int:location_id>')
def generate_qr(location_id):
    dashboard_url = f"http://localhost:9008/categories?location_id={location_id}"
    
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(dashboard_url)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")

    buf = BytesIO()
    img.save(buf)
    buf.seek(0)

    return send_file(buf, mimetype='image/png')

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

def send_feedback_confirmation_email(recipient_email):
    subject = 'Feedback Received'
    sender = app.config['MAIL_USERNAME']
    recipients = [recipient_email]
    body = "Thank you for your feedback! We appreciate the time you took to share your thoughts with us."
    
    # Create the message
    msg = Message(subject, sender=sender, recipients=recipients)
    msg.body = body
    
    # Send the email
    mail.send(msg)

@app.route('/feedback', methods=['GET', 'POST'])
def feedback():
    if request.method == 'POST':
        email = request.form['email']
        feedback_text = request.form['feedback']
        
        # Assuming get_db_connection is a function you've defined to get a database connection
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT customer_id FROM customers WHERE email = %s", (email,))
        customer_record = cursor.fetchone()
        
        if customer_record:
            customer_id = customer_record[0]
            cursor.execute("INSERT INTO feedback (feedback, email, customer_id) VALUES (%s, %s, %s)", 
                           (feedback_text, email, customer_id))
            conn.commit()
            
            # Send a confirmation email to the user
            send_feedback_confirmation_email(email)
            flash('Feedback submitted successfully. Thank you!', 'success')
        else:
            flash('Customer not found. Please use the email associated with your account.', 'error')

        cursor.close()
        conn.close()
        
        return redirect(url_for('feedback'))

    return render_template('feedback_form.html')

if __name__ == '__main__':
    app.run(debug = True, port=9003)