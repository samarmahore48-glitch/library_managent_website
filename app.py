from flask import Flask, render_template, request, redirect, session, url_for, flash
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
from config import Config
from models import db, User, Book, Transaction

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)

ADMIN_PASS = "admin"
#ADMIN PASS

def get_fine(due_date):
    if datetime.utcnow() > due_date:
        return (datetime.utcnow() - due_date).days * 10
    return 0

@app.route('/')
def home():
    if 'user' in session: return redirect(url_for('inventory'))
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        u, p = request.form['u'], generate_password_hash(request.form['p'])
        if User.query.filter_by(username=u).first():
            flash("Username already exists!", "danger")
            return redirect(url_for('register'))
        db.session.add(User(username=u, password=p, role='student'))
        db.session.commit()
        flash("Registration Successful! Please login.", "success")
        return redirect(url_for('home'))
    return render_template('register.html')

@app.route('/login', methods=['POST'])
def login():
    user = User.query.filter_by(username=request.form['u']).first()
    secret = request.form.get('s')
    if user and check_password_hash(user.password, request.form['p']):
        role = 'admin' if secret == ADMIN_PASS else user.role
        session['user'] = {'id': user.id, 'name': user.username, 'role': role}
        return redirect(url_for('inventory'))
    flash("Invalid credentials!", "danger")
    return redirect(url_for('home'))

@app.route('/dashboard')
def dashboard():
    u = session.get('user', {})
    if u.get('role') != 'admin': return redirect(url_for('inventory'))
    b_count = db.session.query(db.func.sum(Book.total_stock)).scalar() or 0
    active_tx = Transaction.query.filter_by(return_date=None).all()
    fine = sum([get_fine(t.due_date) for t in active_tx])
    cats = db.session.query(Book.category, db.func.count(Book.id)).group_by(Book.category).all()
    return render_template('dashboard.html', b=b_count, a=len(active_tx), f=fine, l=[c[0] for c in cats], v=[c[1] for c in cats])

@app.route('/inventory', methods=['GET', 'POST'])
def inventory():
    if 'user' not in session: return redirect(url_for('home'))
    u = session['user']
    if request.method == 'POST' and u.get('role') == 'admin':
        new_b = Book(title=request.form['t'], author=request.form['a'], category=request.form['c'], 
                     isbn=request.form['i'], quantity=int(request.form['q']), total_stock=int(request.form['q']))
        db.session.add(new_b); db.session.commit()
        flash("Book Added!", "success")
    my_books = Transaction.query.filter_by(student_name=u['name'], return_date=None).all() if u.get('role') == 'student' else []
    return render_template('inventory.html', books=Book.query.all(), my_books=my_books)

@app.route('/issue', methods=['POST'])
def issue():
    if session.get('user', {}).get('role') != 'admin': return "Unauthorized", 403
    b = Book.query.get(request.form['bid'])
    if b and b.quantity > 0:
        b.quantity -= 1
        tx = Transaction(book_id=b.id, student_name=request.form['s_name'], due_date=datetime.utcnow() + timedelta(days=14))
        db.session.add(tx); db.session.commit()
        flash("Issued Successfully!", "success")
    return redirect(url_for('inventory'))

@app.route('/history')
def history():
    if not session.get('user'): return redirect(url_for('home'))
    u = session['user']
    if u.get('role') == 'admin':
        txs = Transaction.query.order_by(Transaction.id.desc()).all()
    else:
        txs = Transaction.query.filter_by(student_name=u['name']).order_by(Transaction.id.desc()).all()
    for t in txs: t.live_fine = get_fine(t.due_date) if not t.return_date else t.fine_amt
    return render_template('history.html', txs=txs)

@app.route('/return/<int:tid>')
def return_book(tid):
    if session.get('user', {}).get('role') != 'admin': return "Unauthorized", 403
    tx = Transaction.query.get(tid)
    if tx and not tx.return_date:
        b = Book.query.get(tx.book_id)
        if b: b.quantity += 1
        tx.return_date = datetime.utcnow()
        tx.fine_amt = get_fine(tx.due_date)
        db.session.commit()
        flash("Book Returned!", "success")
    return redirect(url_for('history'))

@app.route('/logout')
def logout():
    session.clear(); return redirect(url_for('home'))

if __name__ == '__main__':
    app.run(debug=True)
