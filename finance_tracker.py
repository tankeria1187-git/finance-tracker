import json
import datetime
import math
import os
import random

# Включаем поддержку ANSI-цветов в Windows
os.system("")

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

# ANSI-коды цветов
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
CYAN = "\033[96m"
BOLD = "\033[1m"
RESET = "\033[0m"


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


def format_date(date_str):
    """Преобразует '2026-11-27 16:15:00' в '27.11.2026 16:15'."""
    if not date_str:
        return "не указана"
    try:
        dt = datetime.datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")
        return dt.strftime("%d.%m.%Y %H:%M")
    except ValueError:
        return date_str


def _empty():
    return {k: list(v) for k, v in EMPTY_DATA.items()}


def _backup_corrupt():
    if not os.path.exists(DATA_FILE):
        return
    ts = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
    name = f"{DATA_FILE}.corrupt-{ts}"
    os.replace(DATA_FILE, name)
    print(f"{YELLOW}Сохранена битая копия данных: {name}{RESET}")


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

    print("\n" + CYAN + "=" * 50 + RESET)
    print(BOLD + CYAN + "=== СТАТИСТИКА ФИНАНСОВ ===" + RESET)
    print(CYAN + "=" * 50 + RESET)

    print(f"\n{BOLD}{GREEN}ОБЩИЙ ДОХОД: {format_money(income)} руб.{RESET}")
    for i, e in enumerate(data["income_details"], 1):
        print(f"  {i}. {GREEN}{format_money(e['amount'])} руб.{RESET} — {e['description'] or 'Без описания'} (дата: {format_date(e.get('date'))})")

    print(f"\n{BOLD}{RED}ОБЩИЕ РАСХОДЫ: {format_money(expense)} руб.{RESET}")
    for i, e in enumerate(data["expense_details"], 1):
        print(f"  {i}. {RED}{format_money(e['amount'])} руб.{RESET} — {e['description'] or 'Без описания'} (дата: {format_date(e.get('date'))})")

    if income > 0:
        expense_pct = expense * 100 // income
        savings_rate = balance * 100 // income if balance > 0 else 0
        print(f"\n{BOLD}ФИНАНСОВЫЕ ПОКАЗАТЕЛИ:{RESET}")
        print(f"Расходы составляют {YELLOW}{expense_pct}%{RESET} от доходов")
        if balance > 0:
            print(f"Норма сбережений: {GREEN}{savings_rate}%{RESET}")

    # Баланс — цвет зависит от знака
    if balance < 0:
        balance_color = RED
    elif income > 0 and balance < income // 10:
        balance_color = YELLOW
    else:
        balance_color = GREEN
    print(f"\n{BOLD}БАЛАНС: {balance_color}{format_money(balance)} руб.{RESET}")

    if balance < 0:
        print(f"\n{RED}{BOLD}ВНИМАНИЕ: У вас отрицательный баланс!{RESET}")
        print(f"{YELLOW}Рекомендация: {random.choice(WARNING_ADVICE)}{RESET}")
    elif income > 0 and balance < income // 10:
        print(f"\n{YELLOW}Совет: Ваш баланс довольно низкий{RESET}")
        print(f"{YELLOW}Рекомендация: {random.choice(WARNING_ADVICE)}{RESET}")
    else:
        print(f"\n{GREEN}Отлично! Ваш финансовый баланс в порядке!{RESET}")
        print(f"{CYAN}Совет на сегодня: {random.choice(TIP_ADVICE)}{RESET}")

    print(CYAN + "=" * 50 + RESET)


def _record(kind):
    label = "дохода" if kind == "income_details" else "расхода"
    while True:
        text = input(f"Введите сумму {label}: ")
        kopecks = parse_amount_kopecks(text)
        if kopecks is not None:
            break
        print(f"{RED}Ошибка: введите положительное число (запятая или точка допустимы). Попробуйте ещё раз.{RESET}")

    description = input(f"Описание {label}: ").strip()
    data = load_data()
    data = append_entry(data, kind, kopecks, description)
    save_data(data)
    total_income, total_expense = totals(data)
    verb = "Доход" if kind == "income_details" else "Расход"
    total = total_income if kind == "income_details" else total_expense
    color = GREEN if kind == "income_details" else RED
    print(f"{color}{verb} {format_money(kopecks)} руб. добавлен. Общий {'доход' if kind == 'income_details' else 'расход'}: {format_money(total)} руб.{RESET}")


def reset_all():
    confirm = input("Вы уверены, что хотите сбросить все данные? (да/нет): ").strip().lower()
    if confirm == "да":
        save_data(_empty())
        print(f"{GREEN}Все данные успешно сброшены{RESET}")
    else:
        print(f"{YELLOW}Сброс отменён{RESET}")


def finance_system():
    while True:
        print(f"\n{CYAN}{BOLD}=== УЧЁТ ФИНАНСОВ ==={RESET}")
        print(f"{GREEN}1.{RESET} Добавить доход")
        print(f"{RED}2.{RESET} Добавить расход")
        print(f"{CYAN}3.{RESET} Показать статистику")
        print(f"{YELLOW}4.{RESET} Сбросить данные")
        print(f"5. Выход")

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
            print(f"{CYAN}Выход из программы. До свидания!{RESET}")
            break
        else:
            print(f"{RED}Неверный выбор. Попробуйте снова.{RESET}")


if __name__ == "__main__":
    finance_system()
