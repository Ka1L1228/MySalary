import os
import json
import calendar
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)
DATA_FILE = "salary_data.json"

# --- ИМЯ МАСТЕРА ---
MASTER_NAME = ""  # Здесь можешь поменять на "Ислам", если делаешь для напарника

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def get_day_earnings(day_data):
    day_sum = 0
    for car in day_data.get("cars", []):
        for work in car.get("works", []):
            # Если работа в паре - 25%, иначе 50%
            coef = 0.25 if work.get("is_shared", False) else 0.5
            day_sum += work["price"] * coef
    return day_sum

def get_month_stats(data, year, month):
    month_total = 0
    workdays_count = 0
    
    for date_str, day_data in data.items():
        y, m, d = map(int, date_str.split('-'))
        if y == year and m == month:
            month_total += get_day_earnings(day_data)
            if day_data.get("is_workday", False):
                workdays_count += 1
                
    return month_total, workdays_count

@app.route('/')
def index():
    now = datetime.now()
    year = request.args.get('year', now.year, type=int)
    month = request.args.get('month', now.month, type=int)
    today_str = now.strftime('%Y-%m-%d')

    data = load_data()
    month_total, workdays_count = get_month_stats(data, year, month)

    cal = calendar.monthcalendar(year, month)
    weeks = []
    for week in cal:
        week_days = []
        for day in week:
            if day == 0:
                week_days.append(None)
            else:
                date_str = f"{year}-{month:02d}-{day:02d}"
                day_data = data.get(date_str, {})
                is_workday = day_data.get("is_workday", False)
                day_earnings = get_day_earnings(day_data)
                
                week_days.append({
                    "day": day, 
                    "date_str": date_str, 
                    "is_workday": is_workday,
                    "earnings": day_earnings
                })
        weeks.append(week_days)

    return render_template('index.html', year=year, month=month, weeks=weeks, 
                           month_total=month_total, workdays_count=workdays_count, 
                           today_str=today_str, master_name=MASTER_NAME,
                           month_name=["", "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь", "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"][month])

@app.route('/day/<date_str>', methods=['GET', 'POST'])
def day_view(date_str):
    data = load_data()
    day_data = data.get(date_str, {"is_workday": False, "cars": []})
    
    if request.method == 'POST':
        if 'toggle_workday' in request.form:
            day_data["is_workday"] = not day_data.get("is_workday", False)
            data[date_str] = day_data
            save_data(data)
            return redirect(url_for('day_view', date_str=date_str))
        
        plate = request.form.get('plate', '').strip()
        brand = request.form.get('brand', '').strip()
        model = request.form.get('model', '').strip()
        
        day_data["cars"].append({
            "plate": plate, "brand": brand, "model": model, "works": []
        })
        data[date_str] = day_data
        save_data(data)
        return redirect(url_for('day_view', date_str=date_str))

    return render_template('day.html', date=date_str, day=day_data)

@app.route('/day/<date_str>/car/<int:car_index>/add_work', methods=['POST'])
def add_work(date_str, car_index):
    data = load_data()
    if date_str in data and car_index < len(data[date_str]["cars"]):
        work_name = request.form.get('work_name')
        work_price = request.form.get('work_price')
        is_shared = 'is_shared' in request.form
        
        if work_name and work_price:
            try:
                price = float(work_price)
                data[date_str]["cars"][car_index]["works"].append({
                    "name": work_name, "price": price, "is_shared": is_shared
                })
                save_data(data)
            except ValueError:
                pass
    return redirect(url_for('day_view', date_str=date_str))

@app.route('/day/<date_str>/car/<int:car_index>/delete', methods=['POST'])
def delete_car(date_str, car_index):
    data = load_data()
    if date_str in data and car_index < len(data[date_str]["cars"]):
        data[date_str]["cars"].pop(car_index)
        save_data(data)
    return redirect(url_for('day_view', date_str=date_str))

@app.route('/day/<date_str>/car/<int:car_index>/work/<int:work_index>/delete', methods=['POST'])
def delete_work(date_str, car_index, work_index):
    data = load_data()
    if date_str in data and car_index < len(data[date_str]["cars"]):
        if work_index < len(data[date_str]["cars"][car_index]["works"]):
            data[date_str]["cars"][car_index]["works"].pop(work_index)
            save_data(data)
    return redirect(url_for('day_view', date_str=date_str))

@app.route('/day/<date_str>/car/<int:car_index>/work/<int:work_index>/edit', methods=['GET', 'POST'])
def edit_work(date_str, car_index, work_index):
    data = load_data()
    if request.method == 'POST':
        new_name = request.form.get('work_name')
        new_price = request.form.get('work_price')
        is_shared = 'is_shared' in request.form
        if new_name and new_price:
            try:
                data[date_str]["cars"][car_index]["works"][work_index]["name"] = new_name
                data[date_str]["cars"][car_index]["works"][work_index]["price"] = float(new_price)
                data[date_str]["cars"][car_index]["works"][work_index]["is_shared"] = is_shared
                save_data(data)
                return redirect(url_for('day_view', date_str=date_str))
            except ValueError:
                pass
    
    work = data[date_str]["cars"][car_index]["works"][work_index]
    return render_template('edit_work.html', date=date_str, car_index=car_index, work_index=work_index, work=work)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))