# === ВАРИАНТ ===
# ДЗ1 · вариант для: damplingo
# Календарь вашей планеты. Годы считаются с нулевого.
#
# Високосность: год високосный, если делится на LEAP_A, кроме тех,
# что делятся на LEAP_B, но делящиеся на LEAP_C — снова високосные.
LEAP_A = 5
LEAP_B = 105
LEAP_C = 210

# Месяцы по порядку: (название, дней в обычный год, дней в високосный год).
# Пользователь вводит номер месяца, первый месяц — номер 1.
MONTHS = [
    ("ЗУТИДАРЬ", 32, 32),
    ("Патень", 25, 25),
    ("Кулена", 23, 23),
    ("Долгоденель", 25, 27),
    ("Тожена", 28, 28),
    ("сидожоль", 22, 22),
    ("Сеналь", 29, 29),
    ("Вололь", 27, 29),
    (" Шударь  ", 26, 26),
]

# Дни недели по порядку. Сколько названий — столько дней в неделе.
WEEKDAYS = [
    "Гукидник", "Женка", "Жореца", "Погуца", "Нетень", "Жонка",
]

# Каким днём недели было 1-е число первого месяца года 0:
# индекс в списке WEEKDAYS (считая с нуля).
FIRST_WEEKDAY = 3

# Проверьте себя:
#   год 4095 — не високосный, в нём 237 дней;
#   год 4200 — високосный, в нём 241 день;
#   1-е число месяца №7 в 2054 году — Нетень.
# === КОНЕЦ ВАРИАНТА === 

# Функция проверки високосности года
def leap_year(year):
    if (year%LEAP_C == 0):
        return True
    if (year%LEAP_B == 0) :
        return False
    if (year%LEAP_A == 0):
        return True
    else:
        return False
    
# Функция, которая находит индекс дня недели для 1-го числа месяца month года year

def first_month_day(year, month):
    week_size = len(WEEKDAYS)
    # FIRST_WEEKDAY задан для начала года 0, поэтому учитываем и этот год.
    days_before = 0
    for i in range(year):
        is_leap = leap_year(i)
        for j in range (len(MONTHS)):
            if (is_leap):
                days_before += MONTHS[j][2]
            else:
                days_before += MONTHS[j][1]

    is_leap = leap_year(year)
    for j in range(month-1):
        if (is_leap):
            days_before += MONTHS[j][2]
        else:
            days_before += MONTHS[j][1]
    first_month_weekday = (FIRST_WEEKDAY + days_before) % week_size
    return first_month_weekday

# печать календаря    
def print_calendar(year, month):
    first_column = first_month_day(year, month)
    week_size = len(WEEKDAYS)
    days_in_month = MONTHS[month-1][1]

    weekday_names = [name.replace(" ", "") for name in WEEKDAYS]
    name_width = max(len(name) for name in weekday_names)
    number_width = len(str(days_in_month))
    width = max(name_width, number_width)

    if (leap_year(year)):
        days_in_month = MONTHS[month-1][2]
    month_name = MONTHS[month-1][0].replace(" ", "")
    header = f"{month_name} {year}"
    calendar_width = week_size * width + (week_size - 1)
    print(f"{header:^{calendar_width}}")

    week_header = " ".join(f"{day:>{width}}" for day in weekday_names)
    print (week_header)
    
    cells = [""] * first_column + list(range(1, days_in_month + 1)) # соединяем 2 списка
    for start in range(0, len(cells), week_size):
        week = cells[start : start + week_size]
        print(" ".join(f"{day:>{width}}" for day in week))

while True:
    input_data = input("Введите год или год и номер месяца через пробел: ").split()
    if len(input_data) not in (1, 2):
        print("Введите год или год и номер месяца.")
        continue

    year_text = input_data[0]
    if not year_text.isdecimal() or int(year_text) < 1:
        print("Год должен быть натуральным числом.")
        continue
    year = int(year_text)

    if len(input_data) == 2:
        month_text = input_data[1]
        if not month_text.isdecimal() or not 1 <= int(month_text) <= len(MONTHS):
            print(f"Введите номер месяца от 1 до {len(MONTHS)}.")
            continue
        print_calendar(year, int(month_text))
    else:
        is_leap = leap_year(year)
        days_column = 2 if is_leap else 1
        days_in_year = sum(month[days_column] for month in MONTHS)
        year_type = "високосный" if is_leap else "невисокосный"
        print(f"{year} — {year_type} год.")
        print(f"Дней в году: {days_in_year}.")
    break


