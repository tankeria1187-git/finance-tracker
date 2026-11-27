import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import finance_tracker as ft

DATA = "finance_system_data.json"


# --- Фикстура для очистки файла до и после каждого теста ---
@pytest.fixture(autouse=True)
def clean_data_file():
    # Удаляем до теста
    if os.path.exists(DATA):
        os.remove(DATA)
    
    # Удаляем старые бэкапы, если есть
    for name in os.listdir(os.path.dirname(os.path.abspath(__file__)) + "/.."):
        if name.startswith(DATA + ".corrupt-") or name == DATA + ".tmp":
            os.remove(os.path.join(os.path.dirname(os.path.abspath(__file__)) + "/..", name))
    
    yield  # Здесь выполняется сам тест
    
    # Удаляем после теста
    if os.path.exists(DATA):
        os.remove(DATA)


# --- Тесты ---

def test_parse_amount_kopecks():
    assert ft.parse_amount_kopecks("150,50") == 15050
    assert ft.parse_amount_kopecks("  0,99 ") == 99
    assert ft.parse_amount_kopecks("0") is None
    assert ft.parse_amount_kopecks("-5") is None
    assert ft.parse_amount_kopecks("abc") is None
    assert ft.parse_amount_kopecks("") is None


def test_totals_derived_from_details():
    data = ft._empty()
    assert ft.totals(data) == (0, 0)
    data = ft.append_entry(data, "income_details", 15050, "Зарплата")
    data = ft.append_entry(data, "expense_details", 3333, "Продукты")
    assert ft.totals(data) == (15050, 3333)
    assert ft.format_money(15050) == "150.50"


def test_append_entry_does_not_mutate_input():
    data = ft._empty()
    data2 = ft.append_entry(data, "income_details", 100, "Тест")
    assert data["income_details"] == []
    assert len(data2["income_details"]) == 1


def test_normalize_old_format():
    old = {
        "total_income": 100.0,
        "income_details": [{"amount": 12.34, "description": "Тест", "date": "x"}],
        "expense_details": ["мусор", {"amount": True, "description": None}],
    }
    data = ft._normalize(old)
    assert ft.totals(data) == (1234, 0)
    assert data["expense_details"][0]["amount"] == 0


def test_corrupt_file_backed_up_and_empty_returned():
    with open(DATA, "w", encoding="utf-8") as f:
        f.write("это не json{{{")
    got = ft.load_data()
    assert got["income_details"] == []
    corrupts = [n for n in os.listdir(os.path.dirname(os.path.abspath(__file__)) + "/..")
                if n.startswith(DATA + ".corrupt-")]
    assert len(corrupts) == 1


def test_atomic_save_leaves_no_tmp(tmp_path):
    # Сохраняем старое значение и гарантируем возврат через try/finally
    old_data_file = ft.DATA_FILE
    try:
        ft.DATA_FILE = str(tmp_path / "data.json")
        data = ft.append_entry(ft._empty(), "expense_details", 500, "Кофе")
        ft.save_data(data)
        
        # Проверяем, что временный файл удалён
        assert not os.path.exists(ft.DATA_FILE + ".tmp")
        
        # Проверяем, что данные записались
        with open(ft.DATA_FILE, encoding="utf-8") as f:
            assert json.load(f)["expense_details"][0]["amount"] == 500
    finally:
        # ВАЖНО: возвращаем DATA_FILE в исходное состояние
        ft.DATA_FILE = old_data_file