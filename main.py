import os
from flask import Flask, redirect, url_for, session, request, render_template, flash
from werkzeug.utils import secure_filename
from db_scripts import *

app = Flask(__name__)
app.config['SECRET_KEY'] = SECRET_KEY
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(__file__), 'static', 'uploads')
app.config['ALLOWED_EXTENSIONS'] = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)


def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']


def save_image(file):
    """Зберегти завантажений файл, повернути ім'я файлу або None."""
    if file and file.filename and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        return filename
    return None


# ── Головна ───────────────────────────────────────────────────────────────────

@app.route('/')
@app.route('/index')
def index():
    campaigns = get_all_campaigns()
    return render_template('index.html',
                           campaigns=campaigns,
                           user_id=session.get('user_id'),
                           login=session.get('user_login'))


# ── Сторінка збору ────────────────────────────────────────────────────────────

@app.route('/campaign/<int:campaign_id>')
def campaign(campaign_id):
    c = get_campaign(campaign_id)
    if not c:
        flash('Збір не знайдено.', 'error')
        return redirect(url_for('index'))

    donations = get_donations(campaign_id)
    percent = min(int(c['current_amount'] / c['target_amount'] * 100), 100) \
              if c['target_amount'] > 0 else 0

    return render_template('campaign.html',
                           campaign=c,
                           donations=donations,
                           percent=percent,
                           user_id=session.get('user_id'),
                           login=session.get('user_login'))


# ── Донат ─────────────────────────────────────────────────────────────────────

@app.route('/campaign/<int:campaign_id>/donate', methods=['POST'])
def donate(campaign_id):
    donor_name = request.form.get('donor_name', '').strip() or 'Анонім'
    comment    = request.form.get('comment', '').strip()
    try:
        amount = float(request.form.get('amount', 0))
        if amount <= 0:
            raise ValueError
    except ValueError:
        flash('Введіть коректну суму.', 'error')
        return redirect(url_for('campaign', campaign_id=campaign_id))

    add_donation(campaign_id, donor_name, amount, comment)
    flash(f'Дякуємо, {donor_name}! Переказ відмічено 💙', 'success')
    return redirect(url_for('campaign', campaign_id=campaign_id))


# ── Мій збір (створити / редагувати) ─────────────────────────────────────────

@app.route('/my-campaign', methods=['GET', 'POST'])
def my_campaign():
    if not session.get('user_id'):
        flash('Спочатку увійдіть в акаунт.', 'error')
        return redirect(url_for('login'))

    user_id  = session['user_id']
    campaign = get_campaign_by_user(user_id)

    if request.method == 'POST':
        title         = request.form.get('title', '').strip()
        description   = request.form.get('description', '').strip()
        story         = request.form.get('story', '').strip()
        card_number   = request.form.get('card_number', '').strip()
        card_holder   = request.form.get('card_holder', '').strip()
        bank_name     = request.form.get('bank_name', '').strip()

        try:
            target_amount = float(request.form.get('target_amount', 0))
            if target_amount <= 0:
                raise ValueError
        except ValueError:
            flash('Введіть коректну цільову суму.', 'error')
            return render_template('my_campaign.html',
                                   campaign=campaign,
                                   user_id=user_id,
                                   login=session.get('user_login'))

        image_filename = save_image(request.files.get('image'))

        if campaign:
            # Редагування існуючого
            update_campaign(campaign['campaign_id'], title, description, story,
                            target_amount, image_filename,
                            card_number, card_holder, bank_name)
            flash('Збір оновлено! ✅', 'success')
        else:
            # Створення нового
            create_campaign(user_id, title, description, story,
                            target_amount, image_filename,
                            card_number, card_holder, bank_name)
            flash('Збір опубліковано! 🎉', 'success')

        return redirect(url_for('my_campaign'))

    return render_template('my_campaign.html',
                           campaign=campaign,
                           user_id=user_id,
                           login=session.get('user_login'))


# ── Реєстрація ────────────────────────────────────────────────────────────────

@app.route('/register', methods=['GET', 'POST'])
def register():
    if session.get('user_id'):
        return redirect(url_for('index'))

    error = None
    if request.method == 'POST':
        name     = request.form.get('name', '').strip()
        login    = request.form.get('login', '').strip()
        password = request.form.get('password', '').strip()
        confirm  = request.form.get('confirm', '').strip()

        if not name or not login or not password:
            error = 'Будь ласка, заповніть усі поля.'
        elif len(password) < 6:
            error = 'Пароль має містити щонайменше 6 символів.'
        elif password != confirm:
            error = 'Паролі не збігаються.'
        else:
            if register_user(name, login, password):
                flash('Реєстрація успішна! Тепер увійдіть.', 'success')
                return redirect(url_for('login'))
            else:
                error = f'Логін «{login}» вже зайнятий. Оберіть інший.'

    return render_template('register.html', error=error,
                           user_id=session.get('user_id'),
                           login=session.get('user_login'))


# ── Вхід ──────────────────────────────────────────────────────────────────────

@app.route('/login', methods=['GET', 'POST'])
def login():
    if session.get('user_id'):
        return redirect(url_for('index'))

    error = None
    if request.method == 'POST':
        login_val = request.form.get('login', '').strip()
        password  = request.form.get('password', '').strip()
        user = check_credentials(login_val, password)
        if user:
            session['user_id']    = user['user_id']
            session['user_login'] = user['login']
            session['user_name']  = user['name']
            flash(f"Ласкаво просимо, {user['name']}! 👋", 'success')
            return redirect(url_for('index'))
        else:
            error = 'Невірний логін або пароль.'

    return render_template('login.html', error=error,
                           user_id=session.get('user_id'),
                           login=session.get('user_login'))


# ── Вихід ─────────────────────────────────────────────────────────────────────

@app.route('/logout')
def logout():
    session.clear()
    flash('Ви вийшли з акаунту.', 'info')
    return redirect(url_for('index'))


if __name__ == '__main__':
    create_tables()
    app.run(debug=True)
