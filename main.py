from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'bankomat_secret_key_2024'

# Ma'lumotlar bazasini yaratish
def init_db():
    conn = sqlite3.connect('bankomat.db')
    c = conn.cursor()
    
    # Foydalanuvchilar jadvali
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  username TEXT UNIQUE NOT NULL,
                  password TEXT NOT NULL,
                  phone TEXT NOT NULL,
                  card_number TEXT,
                  card_pin TEXT,
                  balance REAL DEFAULT 100000,
                  wifi_login TEXT,
                  wifi_balance REAL DEFAULT 10000)''')
    
    # Demo ma'lumotlarni qo'shish
    c.execute("SELECT * FROM users WHERE username='demo'")
    if not c.fetchone():
        c.execute("INSERT INTO users (username, password, phone, card_number, card_pin, balance, wifi_login, wifi_balance) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                  ('demo', generate_password_hash('1234'), '998901234567', '1234567812345678', '1234', 10000000, '1942207924', 100000))
    
    conn.commit()
    conn.close()

init_db()

# Bosh sahifa
@app.route('/')
def index():
    return render_template('index.html')

# Ro'yxatdan o'tish
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        phone = request.form['phone']
        card_number = request.form['card_number']
        card_pin = request.form['card_pin']
        wifi_login = request.form['wifi_login']
        
        conn = sqlite3.connect('bankomat.db')
        c = conn.cursor()
        
        try:
            c.execute("INSERT INTO users (username, password, phone, card_number, card_pin, wifi_login) VALUES (?, ?, ?, ?, ?, ?)",
                      (username, generate_password_hash(password), phone, card_number, card_pin, wifi_login))
            conn.commit()
            flash('Ro\'yxatdan muvaffaqiyatli o\'tdingiz! Iltimos, tizimga kiring.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Bu foydalanuvchi nomi allaqachon mavjud!', 'error')
        finally:
            conn.close()
    
    return render_template('register.html')

# Login
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = sqlite3.connect('bankomat.db')
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username=?", (username,))
        user = c.fetchone()
        conn.close()
        
        if user and check_password_hash(user[2], password):
            session['user_id'] = user[0]
            session['username'] = user[1]
            flash('Muvaffaqiyatli kirdingiz!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Login yoki parol noto\'g\'ri!', 'error')
    
    return render_template('login.html')

# Dashboard
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = sqlite3.connect('bankomat.db')
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE id=?", (session['user_id'],))
    user = c.fetchone()
    conn.close()
    
    return render_template('dashboard.html', user=user)

# Karta operatsiyalari
@app.route('/card_operations', methods=['GET', 'POST'])
def card_operations():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = sqlite3.connect('bankomat.db')
    c = conn.cursor()
    
    if request.method == 'POST':
        action = request.form['action']
        amount = float(request.form.get('amount', 0))
        card_number = request.form.get('card_number', '')
        card_pin = request.form.get('card_pin', '')
        
        c.execute("SELECT * FROM users WHERE id=?", (session['user_id'],))
        user = c.fetchone()
        
        # Karta va PIN tekshirish
        if card_number and card_pin and (card_number != user[4] or card_pin != user[5]):
            flash('Karta raqami yoki PIN noto\'g\'ri!', 'error')
            return redirect(url_for('card_operations'))
        
        if action == 'view_balance':
            flash(f'Sizning balansingiz: {user[6]:,} so\'m', 'info')
        
        elif action == 'deposit':
            new_balance = user[6] + amount
            c.execute("UPDATE users SET balance=? WHERE id=?", (new_balance, session['user_id']))
            conn.commit()
            flash(f'Hisobingizga {amount:,} so\'m qo\'shildi. Yangi balans: {new_balance:,} so\'m', 'success')
        
        elif action == 'withdraw':
            if amount > user[6]:
                flash('Hisobingizda yetarli mablag\' yo\'q!', 'error')
            else:
                new_balance = user[6] - amount
                c.execute("UPDATE users SET balance=? WHERE id=?", (new_balance, session['user_id']))
                conn.commit()
                flash(f'Hisobingizdan {amount:,} so\'m yechildi. Yangi balans: {new_balance:,} so\'m', 'success')
    
    c.execute("SELECT * FROM users WHERE id=?", (session['user_id'],))
    user = c.fetchone()
    conn.close()
    
    return render_template('card_operations.html', user=user)

# Telefon to'lovlari
@app.route('/phone_payment', methods=['GET', 'POST'])
def phone_payment():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = sqlite3.connect('bankomat.db')
    c = conn.cursor()
    
    if request.method == 'POST':
        action = request.form['action']
        amount = float(request.form.get('amount', 0))
        phone = request.form.get('phone', '')
        
        c.execute("SELECT * FROM users WHERE id=?", (session['user_id'],))
        user = c.fetchone()
        
        # Telefon raqamini tekshirish
        if phone and phone != user[3]:
            flash('Telefon raqami noto\'g\'ri!', 'error')
            return redirect(url_for('phone_payment'))
        
        if action == 'top_up':
            if amount > user[6]:
                flash('Hisobingizda yetarli mablag\' yo\'q!', 'error')
            else:
                new_balance = user[6] - amount
                c.execute("UPDATE users SET balance=? WHERE id=?", (new_balance, session['user_id']))
                conn.commit()
                flash(f'{phone} raqamiga {amount:,} so\'m tushirildi. Yangi balans: {new_balance:,} so\'m', 'success')
        
        elif action == 'card_payment':
            card_number = request.form.get('card_number', '')
            card_pin = request.form.get('card_pin', '')
            
            if card_number != user[4] or card_pin != user[5]:
                flash('Karta raqami yoki PIN noto\'g\'ri!', 'error')
            elif amount > user[6]:
                flash('Hisobingizda yetarli mablag\' yo\'q!', 'error')
            else:
                new_balance = user[6] - amount
                c.execute("UPDATE users SET balance=? WHERE id=?", (new_balance, session['user_id']))
                conn.commit()
                flash(f'Kartadan {amount:,} so\'m o\'tkazildi. Yangi balans: {new_balance:,} so\'m', 'success')
        
        elif action == 'cash_payment':
            if amount > user[6]:
                flash('Hisobingizda yetarli mablag\' yo\'q!', 'error')
            else:
                new_balance = user[6] - amount
                c.execute("UPDATE users SET balance=? WHERE id=?", (new_balance, session['user_id']))
                conn.commit()
                flash(f'Naqd to\'lov uchun {amount:,} so\'m berildi. Yangi balans: {new_balance:,} so\'m', 'success')
    
    c.execute("SELECT * FROM users WHERE id=?", (session['user_id'],))
    user = c.fetchone()
    conn.close()
    
    return render_template('phone_payment.html', user=user)

# WiFi to'lovlari
@app.route('/wifi_payment', methods=['GET', 'POST'])
def wifi_payment():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = sqlite3.connect('bankomat.db')
    c = conn.cursor()
    
    if request.method == 'POST':
        action = request.form['action']
        amount = float(request.form.get('amount', 0))
        wifi_login = request.form.get('wifi_login', '')
        
        c.execute("SELECT * FROM users WHERE id=?", (session['user_id'],))
        user = c.fetchone()
        
        # WiFi login tekshirish
        if wifi_login and wifi_login != user[7]:
            flash('WiFi login noto\'g\'ri!', 'error')
            return redirect(url_for('wifi_payment'))
        
        if action == 'top_up':
            if amount > user[6]:
                flash('Hisobingizda yetarli mablag\' yo\'q!', 'error')
            else:
                new_balance = user[6] - amount
                new_wifi_balance = user[8] + amount
                c.execute("UPDATE users SET balance=?, wifi_balance=? WHERE id=?", 
                         (new_balance, new_wifi_balance, session['user_id']))
                conn.commit()
                flash(f'WiFi hisobiga {amount:,} so\'m tushirildi. Yangi WiFi balans: {new_wifi_balance:,} so\'m', 'success')
        
        elif action == 'view_balance':
            flash(f'WiFi balansingiz: {user[8]:,} so\'m', 'info')
        
        elif action == 'cash_payment':
            new_wifi_balance = user[8] + amount
            c.execute("UPDATE users SET wifi_balance=? WHERE id=?", (new_wifi_balance, session['user_id']))
            conn.commit()
            flash(f'Naqd to\'lov qabul qilindi. Yangi WiFi balans: {new_wifi_balance:,} so\'m', 'success')
        
        elif action == 'card_payment':
            card_number = request.form.get('card_number', '')
            card_pin = request.form.get('card_pin', '')
            
            if card_number != user[4] or card_pin != user[5]:
                flash('Karta raqami yoki PIN noto\'g\'ri!', 'error')
            elif amount > user[6]:
                flash('Hisobingizda yetarli mablag\' yo\'q!', 'error')
            else:
                new_balance = user[6] - amount
                new_wifi_balance = user[8] + amount
                c.execute("UPDATE users SET balance=?, wifi_balance=? WHERE id=?", 
                         (new_balance, new_wifi_balance, session['user_id']))
                conn.commit()
                flash(f'Kartadan {amount:,} so\'m yechildi. Yangi WiFi balans: {new_wifi_balance:,} so\'m', 'success')
    
    c.execute("SELECT * FROM users WHERE id=?", (session['user_id'],))
    user = c.fetchone()
    conn.close()
    
    return render_template('wifi_payment.html', user=user)

# Chiqish
@app.route('/logout')
def logout():
    session.clear()
    flash('Siz tizimdan chiqdingiz!', 'info')
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)