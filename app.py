from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'clave_secreta'  

# conecxion a la DB
def get_db():
    conn = sqlite3.connect('blog.db')
    conn.row_factory = sqlite3.Row
    return conn

# Creacin de las tablas 
def init_db():
    with get_db() as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                user_id INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
    print("Base de datos inicializada.")

init_db()


def login_required(f):
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    wrapper.__name__ = f.__name__
    return wrapper

# miostraraa todos los posts
@app.route('/')
def index():
    with get_db() as conn:
        posts = conn.execute('''
            SELECT posts.*, users.username 
            FROM posts 
            JOIN users ON posts.user_id = users.id 
            ORDER BY posts.created_at DESC
        ''').fetchall()
    return render_template('index.html', posts=posts)


# refistro de nuevs usuarios
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        if not username or not password:
            flash('usuario y contraseña son obligatorios!!!!')
            return redirect(url_for('register'))
        password_hash = generate_password_hash(password)
        created_at = datetime.now().isoformat()
        try:
            with get_db() as conn:
                conn.execute('INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)',
                             (username, password_hash, created_at))
            flash('registrado con exito!! ahiora inicia sesión')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('este usuario ya existe')
    return render_template('register.html')

# inicio de secion
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method=='POST':
        username=request.form['username']
        password=request.form['password']
        with get_db() as conn:
            user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect(url_for('dashboard'))
        flash('Datos incorrectos')
    return render_template('login.html')

# cerrar secion
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

# publicaciones del usuario 
@app.route('/dashboard')
@login_required
def dashboard():
    user_id=session['user_id']
    with get_db() as conn:
        posts=conn.execute('SELECT * FROM posts WHERE user_id = ? ORDER BY created_at DESC', (user_id,)).fetchall()
    return render_template('dashboard.html', posts=posts)

# crear  nuevo post
@app.route('/create_post', methods=['GET', 'POST'])
@login_required
def create_post():
    if request.method == 'POST':
        title= request.form['title']
        content=request.form['content']
        user_id= session['user_id']
        created_at= datetime.now().isoformat()
        with get_db() as conn:
            conn.execute('INSERT INTO posts (title, content, user_id, created_at) VALUES (?, ?, ?, ?)',
                         (title, content, user_id, created_at))
        flash('Post creado.')
        return redirect(url_for('dashboard'))
    return render_template('create_post.html')

# edita ls post
@app.route('/edit_post/<int:post_id>', methods=['GET', 'POST'])
@login_required
def edit_post(post_id):
    user_id= session['user_id']
    with get_db() as conn:
        post = conn.execute('SELECT * FROM posts WHERE id = ? AND user_id = ?', (post_id, user_id)).fetchone()
    if not post:
        flash('Post no encontrado.')
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        title = request.form['title']
        content = request.form['content']
        with get_db() as conn:
            conn.execute('UPDATE posts SET title = ?, content = ? WHERE id = ? AND user_id = ?',
                         (title, content, post_id, user_id))
        flash('Post actualizado.')
        return redirect(url_for('dashboard'))
    return render_template('edit_post.html', post=post)

# Elimiara los   postt
@app.route('/delete_post/<int:post_id>', methods=['POST'])
@login_required
def delete_post(post_id):
    user_id = session['user_id']
    with get_db() as conn:
        conn.execute('DELETE FROM posts WHERE id = ? AND user_id = ?', (post_id, user_id))
    flash('Post eliminado.')
    return redirect(url_for('dashboard'))

if __name__ == '__main__':
    app.run(debug=True)