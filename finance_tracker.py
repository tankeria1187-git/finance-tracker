import json
import datetime
import math
import os
import random

DATA_FILE = "finance_system_data.json"

EMPTY_DATA = {"income_details": [], "expense_details": []}

WARNING_ADVICE = [
    "Сократите расходы на развлечения и подписки",
    "Составьте план погашения долга по категориям",
    "Создайте резервный фонд на 3-6 месяцев расходов",
    "Остановите автоплатежи, которыми не пользуетесь",
    "Ведите детальный учёт мелких расходов неделю подряд",
]

TIP_ADVICE = [
    "Автоматизируйте накопления — автоперевод в день зарплаты",
    "Рассмотрите инвестиции после резервного фонда",
    "Раз в квартал пересматривайте повторяющиеся расходы",
    "Поставьте лимит на одну категорию и держите его месяц",
    "Составьте долгосрочный финансовый план на год",
]


def parse_amount_kopecks(text):
    """Строка ввода -> целые копейки (>= 1). '150,50' и '150.5' -> 15050."""
    cleaned = text.strip().replace(",", ".")
    try:
        value = float(cleaned)
    except ValueError:
        return None
    if value <= 0 or not math.isfinite(value):
        return None
    return int(value * 100 + 0.5)


def format_money(kopecks):
    return f"{kopecks / 100:.2f}"


def _empty():
    return {k: list(v) for k, v in EMPTY_DATA.items()}


def _backup_corrupt():
    if not os.path.exists(DATA_FILE):
        return
    ts = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
    name = f"{DATA_FILE}.corrupt-{ts}"
    os.replace(DATA_FILE, name)
    print(f"Сохранена битая копия данных: {name}")


def load_data():
    """Читает файл; при отсутствии — пустые данные; при битом JSON — копию и пустые данные."""
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            raw = json.load(f)
    except FileNotFoundError:
        return _empty()
    except (json.JSONDecodeError, IOError):
        _backup_corrupt()
        return _empty()
    return _normalize(raw)


def _normalize(raw):
    if not isinstance(raw, dict):
        return _empty()
    data = _empty()
    for kind in data:
        entries = raw.get(kind)
        if not isinstance(entries, list):
            continue
        for e in entries:
            if not isinstance(e, dict):
                continue
            amount = e.get("amount")
            if isinstance(amount, bool):
                kop = 0
            elif isinstance(amount, int):
                kop = amount
            elif isinstance(amount, float):
                kop = int(round(amount * 100))
            else:
                kop = 0
            data[kind].append({
                "amount": kop,
                "description": e.get("description") or "",
                "date": e.get("date") or "",
            })
    return data


def save_data(data):
    tmp = DATA_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, DATA_FILE)


def totals(data):
    income = sum(e["amount"] for e in data["income_details"])
    expense = sum(e["amount"] for e in data["expense_details"])
    return income, expense


def append_entry(data, kind, kopecks, description, timestamp=None):
    if kind not in ("income_details", "expense_details"):
        raise ValueError("kind must be income_details or expense_details")
    entry = {
        "amount": kopecks,
        "description": description.strip() or "Без описания",
        "date": timestamp or datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    new = {k: list(v) for k, v in data.items()}
    new[kind].append(entry)
    return new


def show_statistics():
    data = load_data()
    income, expense = totals(data)
    balance = income - expense

    print("\n" + "=" * 50)
    print("=== СТАТИСТИКА ФИНАНСОВ ===")
    print("=" * 50)
    print(f"ОБЩИЙ ДОХОД: {format_money(income)} руб.")

    for i, e in enumerate(data["income_details"], 1):
        print(f"  {i}. {format_money(e['amount'])} руб. — {e['description'] or 'Без описания'} (дата: {e.get('date') or 'не указана'})")

    print(f"\nОБЩИЕ РАСХОДЫ: {format_money(expense)} руб.")

    for i, e in enumerate(data["expense_details"], 1):
        print(f"  {i}. {format_money(e['amount'])} руб. — {e['description'] or 'Без описания'} (дата: {e.get('date') or 'не указана'})")

    if income > 0:
        expense_pct = expense * 100 // income
        savings_rate = balance * 100 // income if balance > 0 else 0
        print(f"\nФИНАНСОВЫЕ ПОКАЗАТЕЛИ:")
        print(f"Расходы составляют {expense_pct}% от доходов")
        if balance > 0:
            print(f"Норма сбережений: {savings_rate}%")

    print(f"\nБАЛАНС: {format_money(balance)} руб.")

    if balance < 0:
        print(f"\nВНИМАНИЕ: У вас отрицательный баланс!")
        print(f"Рекомендация: {random.choice(WARNING_ADVICE)}")
    elif income > 0 and balance < income // 10:
        print(f"\nСовет: Ваш баланс довольно низкий")
        print(f"Рекомендация: {random.choice(WARNING_ADVICE)}")
    else:
        print(f"\nОтлично! Ваш финансовый баланс в порядке!")
        print(f"Совет на сегодня: {random.choice(TIP_ADVICE)}")

    print("=" * 50)


def _record(kind):
    label = "дохода" if kind == "income_details" else "расхода"
    while True:
        text = input(f"Введите сумму {label}: ")
        kopecks = parse_amount_kopecks(text)
        if kopecks is not None:
            break
        print("Ошибка: введите положительное число (запятая или точка допустимы). Попробуйте ещё раз.")

    description = input(f"Описание {label}: ").strip()
    data = load_data()
    data = append_entry(data, kind, kopecks, description)
    save_data(data)
    total_income, total_expense = totals(data)
    verb = "Доход" if kind == "income_details" else "Расход"
    total = total_income if kind == "income_details" else total_expense
    print(f"{verb} {format_money(kopecks)} руб. добавлен. Общий {'доход' if kind == 'income_details' else 'расход'}: {format_money(total)} руб.")


def reset_all():
    confirm = input("Вы уверены, что хотите сбросить все данные? (да/нет): ").strip().lower()
    if confirm == "да":
        save_data(_empty())
        print("Все данные успешно сброшены")
    else:
        print("Сброс отменён")


def finance_system():
    while True:
        print("\n=== УЧЁТ ФИНАНСОВ ===")
        print("1. Добавить доход")
        print("2. Добавить расход")
        print("3. Показать статистику")
        print("4. Сбросить данные")
        print("5. Выход")

        choice = input("Выберите действие (1-5): ").strip()

        if choice == "1":
            _record("income_details")
        elif choice == "2":
            _record("expense_details")
        elif choice == "3":
            show_statistics()
        elif choice == "4":
            reset_all()
        elif choice == "5":
            print("Выход из программы. До свидания!")
            break
        else:
            print("Неверный выбор. Попробуйте снова.")


if __name__ == "__main__":
    finance_system()
