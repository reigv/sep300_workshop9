from flask import (
    Flask,            # the app class -> app = Flask(__name__)
    request,          # incoming browser data: request.form, request.args, request.get_json()
    jsonify,          # turns a dict into a JSON response (for API routes)
    render_template,  # loads an HTML file from templates/ and fills in variables
    redirect,         # sends the user to another URL
    url_for,          # builds a URL from a function name -> url_for('home') gives '/'
    session,          # per-user dict kept between requests, e.g. login (needs app.secret_key)
)
# parentheses let the import wrap over multiple lines

from functools import wraps
import os

app = Flask(__name__)

# Flask need a secret key to sign session cookies
# users cant edit their own session
app.secret_key = os.environ.get(
    "FLASK_SECRET_KEY",
    "classroom-demo-secret-change-me"
)

# faculty credentials
# dict: key= username, value= password
faculty_credentials = {'marcel': 'qwerty'}

student_credentials = {'alice': 'qwerty', 'bob': 'qwerty'}

student_information = [
    {"id": 101, "name": "Alice", "gpa": 3.8},
    {"id": 102, "name": "Bob", "gpa": 3.6}

]

# decorator : blocks a route unless someone is already logged in (fculty || student)
def login_required(func):  # func = the function being protected
    @wraps(func)            # copy the function name onto wrapper
                            # Flask uses teh function namse as endpoint
    def wrapper(*args, **kwargs):   # *args/**kwargs = pass through any route params
        # redirect if both key missing
        if 'faculty' not in session and 'student' not in session:
            return redirect(url_for('login'))
        return func(*args, **kwargs) # logged in --> run the real route

    return wrapper   # swap the original route with wrapped version

# faculty access  only  -- decorator : only faculty can use this  route, student blocked
def faculty_required(func):  # func protected 
    @wraps(func)            # keep the func real name
    def wrapper(*args, **kwargs):
        if 'student' in session: return 'Access denied', 403
        if 'faculty' in session: return redirect(url_for('login'))

        return func(*args, **kwargs)

    return wrapper

@app.route('/login', methods = ['GET', 'POST'])
def login(): 
    if request.method == 'POST':
        username = request.form.get('username', '')
        password = request.form.get('password', '')

        if faculty_credentials.get(username) == password:
            session.clear() # clear out session dict
            session['faculty'] = username
            return redirect(url_for('student_page'))

        if student_credentials.get(username) == password:
            session.clear()
            session['student'] = username
            return redirect(url_for('student_page'))
            
        return render_template('login.html', error= 'Invalid username || password')
    if request.method == 'GET':
        if 'faculty' in session or 'student' in session:
            return redirect(url_for('students_page'))

    return render_template("login.html")

@app.get('/')
@login_required
def index():
    return redirect(url_for('student_page'))

@app.get('/student/view')
@login_required
def student_page():

    #faculty view
    if 'faculty' in session:
        return render_template('student.html', students=)
