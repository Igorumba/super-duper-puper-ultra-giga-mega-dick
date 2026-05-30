from flask import Flask, redirect, url_for, session, request, render_template
from db_scripts import *


app = Flask(__name__)


@app.route('/')
@app.route('/index')
def index():
    user = get_user()

    return render_template('index.html', user=user)


@app.route('/about')
def about():
    user = get_user()

    return render_template('about.html', user=user)


app.config['SECRET_KEY'] = SECRET_KEY

if __name__ == '__main__':
    app.run(debug=True)