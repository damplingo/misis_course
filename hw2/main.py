# === ВАРИАНТ ===
# ДЗ2 · вариант для: damplingo
# Журнал трат из общего чата — как есть. Каждая трата делится поровну
# между её участниками. Компания («все») — все люди из ALIASES.
LOG = """
гриша: фрукты 4773, на Петра, Ваню
иван: сувениры 1 754.00, на Ивана, катю и петю
Ваня заплатил 9 310 за бензин, на всех
katya — 641.72 р, кафе, все кроме Петра
Иван — 874.52 ₽, квест, все кроме Григория
Катя: шашлык 2881.55р, на Ваню, Гришу
Ваня заплатил 940.50 руб за жильё, на всех
григорий — 1330.00, мороженое, все кроме Гриши
Катя: уголь и розжиг 5715р, на Петю, Григория, Катю, Ваню
Григорий заплатил 6 910 ₽ за экскурсию, на всех
Гриша — 1 330 руб, мороженое, все кроме Гриши
Григорий — 1 730, караоке, все кроме Кати
katya — 3614р, канатная дорога, все кроме Гриши
"""

# Как человека могут написать в журнале (ключ — в нижнем регистре)
# → кто это на самом деле.
ALIASES = {
    "григорий": "Григорий", "гриша": "Григорий", "григория": "Григорий",
    "гришу": "Григорий", "гриши": "Григорий", "grisha": "Григорий",
    "екатерина": "Екатерина", "катя": "Екатерина", "екатерину": "Екатерина",
    "катю": "Екатерина", "екатерины": "Екатерина", "кати": "Екатерина",
    "katya": "Екатерина",
    "иван": "Иван", "ваня": "Иван", "ивана": "Иван", "ваню": "Иван",
    "вани": "Иван", "vanya": "Иван",
    "пётр": "Пётр", "петр": "Пётр", "петя": "Пётр", "петра": "Пётр",
    "петю": "Пётр", "пети": "Пётр", "petya": "Пётр",
}
# === КОНЕЦ ВАРИАНТА ===

import re
from decimal import Decimal

all_people = set(ALIASES.values())
balances = {person: 0 for person in all_people} # баланс каждого участника поездки
payers = set() 
in_every_expense = all_people.copy()
transactions = {}

operations = LOG.split('\n')
for op in operations:
    isPayer = True #первый человек с именем в строке платит
    allFlag = False #строка со "всеми, на всех"
    match = re.search( r"\d+(?: \d{3})*(?:\.\d+)?", op) #до сплита по регулярке находим трату. Я не выдеражала по другому это детектить
    if match:
        amount_text = match.group()  
        kopecks = int(Decimal(amount_text.replace(" ", "")) * 100)
    else:
        continue
    words = [word.lower().strip(",.!?:;—") for word in op.split()]
    current_payer = ""
    operation_participants = set()
    for i, w in enumerate(words):
        if (isPayer and w in ALIASES):
            current_payer = ALIASES[w]
            isPayer = False
        elif (w in ALIASES):
            if (allFlag): 
                operation_participants.discard(ALIASES[w])
            else:
                operation_participants.add(ALIASES[w])
        else:
            pair = words[i:i + 2]
            if pair == ["все", "кроме"]:
                allFlag = True
                operation_participants = all_people.copy()
            elif pair == ["на", "всех"] or w == "все":
                operation_participants = all_people.copy()
                break
    if not current_payer or not operation_participants:
        continue
    payers.add(current_payer)
    in_every_expense &= operation_participants
    balances[current_payer] += kopecks
    share, extra = divmod(kopecks, len(operation_participants))

    for index, person in enumerate(sorted(operation_participants)):
        balances[person] -= share
        if index < extra:
            balances[person] -= 1

remaining = balances.copy()
debtors = [name for name in sorted(remaining) if remaining[name] < 0]
creditors = [name for name in sorted(remaining) if remaining[name] > 0]
i = j = 0
while i < len(debtors) and j < len(creditors):
    sender = debtors[i]
    recipient = creditors[j]
    amount = min(-remaining[sender], remaining[recipient])

    transactions[(sender, recipient)] = amount
    remaining[sender] += amount
    remaining[recipient] -= amount

    if remaining[sender] == 0:
        i += 1
    if remaining[recipient] == 0:
        j += 1


def format_money(kopecks):
    sign = "-" if kopecks < 0 else ""
    rubles, cents = divmod(abs(kopecks), 100)
    grouped_rubles = f"{rubles:,}".replace(",", " ")
    return f"{sign}{grouped_rubles},{cents:02d} ₽"


print("Итоговые балансы (+ получить, − доплатить):")
name_width = max((len(name) for name in balances), default=0)
for name, balance in sorted(balances.items()):
    sign = "+" if balance > 0 else ""
    print(f"  {name:<{name_width}}  {sign}{format_money(balance)}")

print(f"\nПереводы ({len(transactions)}):")
if transactions:
    for (sender, recipient), amount in transactions.items():
        print(f"  {sender} → {recipient}: {format_money(amount)}")
else:
    print("  Переводы не нужны.")

never_paid = ", ".join(sorted(all_people - payers))
always_participated = ", ".join(sorted(in_every_expense))
print(f"\nНи разу не платили: {never_paid or 'никто'}")
print(f"Участвовали во всех тратах: {always_participated or 'никто'}")

print("\nПроверка расчёта:")
transfer_limit = max(0, len(all_people) - 1)
transfer_count = len(transactions)
if transfer_count <= transfer_limit:
    print(f"  OK: переводов {transfer_count}, допустимо не больше {transfer_limit}.")
else:
    print(f"  ОШИБКА: переводов {transfer_count}, допустимо не больше {transfer_limit}.")

balance_total = sum(balances.values())
if balance_total == 0:
    print(f"  OK: сумма балансов до переводов — {format_money(balance_total)}.")
else:
    print(f"  ОШИБКА: сумма балансов до переводов — {format_money(balance_total)} вместо нуля.")

checked_balances = balances.copy()
for (sender, recipient), amount in transactions.items():
    checked_balances[sender] += amount
    checked_balances[recipient] -= amount

if all(balance == 0 for balance in checked_balances.values()):
    print("  OK: после указанных переводов баланс каждого участника равен нулю.")
else:
    print("  ОШИБКА: после указанных переводов остались ненулевые балансы:")
    for name, balance in sorted(checked_balances.items()):
        if balance != 0:
            print(f"    {name}: {format_money(balance)}")
