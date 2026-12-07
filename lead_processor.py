import csv
import os
from datetime import datetime

def process_lead(name, phone, budget_str, interest, source):
    """
    Функция принимает данные лида, определяет его статус и сохраняет в CSV.
    """
    
    # 1. Очистка данных: превращаем "75000 руб." в число 75000 для сравнения
    # filter(str.isdigit, budget_str) оставляет только цифры, join собирает их обратно в строку
    budget_clean = int("".join(filter(str.isdigit, budget_str)))
    
    # 2. Бизнес-логика: определяем "температуру" лида по бюджету и срочности
    interest_lower = interest.lower()  # Приводим к нижнему регистру один раз

    if "срочно" in interest_lower:
        status = "🚨 Срочный"  # Приоритет: если срочно — всегда горячий
    elif budget_clean >= 50000:
        status = "🔥 Горячий"
    elif budget_clean >= 20000:
        status = "⚡ Теплый"
    else:
        status = "❄️ Холодный"
        
    # 3. Формируем аккуратный словарь с данными (включая текущую дату и время)
    lead_data = {
        "Дата": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "Имя": name,
        "Телефон": phone,
        "Бюджет": budget_str,
        "Интерес": interest,
        "Источник лида": source,
        "Статус": status
    }
    
    # 4. Сохраняем в CSV-файл
    filename = "crm_leads.csv"
    # Проверяем, существует ли файл, чтобы знать, нужно ли писать заголовки
    file_exists = os.path.isfile(filename)
    
    # Открываем файл в режиме 'a' (дозапись) с правильной кодировкой для Windows
    with open(filename, mode='a', encoding='utf-8-sig', newline='') as f:
        # Создаем инструмент для записи словарей
        writer = csv.DictWriter(f, fieldnames=lead_data.keys())
        
        # Если файл новый, записываем первую строку с названиями колонок
        if not file_exists:
            writer.writeheader()
            
        # Записываем саму строку с данными лида
        writer.writerow(lead_data)
        
    print(f"✅ Лид '{name}' успешно сохранен в {filename}")
    print(f"   Присвоен статус: {status}")

# ==========================================
# ТЕСТОВЫЙ ЗАПУСК
# Используем те данные, которые мы успешно извлекли в День 4!
# ==========================================

def read_hot_leads():
    """
    Читает CSV-файл и выводит имена приоритетных лидов (горячих и срочных).
    """
    filename = "crm_leads.csv"
    
    if not os.path.isfile(filename):
        print(f"❌ Файл {filename} не найден. Сначала создайте лиды!")
        return
    
    print(f"🔍 Ищем приоритетных лидов в {filename}...\n")
    hot_count = 0
    urgent_count = 0
    
    with open(filename, mode='r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        
        for row in reader:
            status = row["Статус"]
            
            # Проверяем оба приоритетных статуса
            if status == "🔥 Горячий":
                print(f"🔥 {row['Имя']} | Бюджет: {row['Бюджет']} | Источник: {row['Источник лида']}")
                hot_count += 1
            elif status == "🚨 Срочный":
                print(f"🚨 {row['Имя']} | Бюджет: {row['Бюджет']} | Источник: {row['Источник лида']} (СРОЧНО!)")
                urgent_count += 1
    
    # Итоговая статистика
    print(f"\n📊 Статистика:")
    print(f"   🔥 Горячих лидов: {hot_count}")
    print(f"   🚨 Срочных лидов: {urgent_count}")
    print(f"   📞 Всего к обзвону: {hot_count + urgent_count}")
    
    if hot_count + urgent_count == 0:
        print("   Пока нет приоритетных клиентов. Нужно поработать над заявками!")
if __name__ == "__main__":
    print("🚀 Запуск обработки лида...\n")
    
    process_lead(
        name="Алексей",
        phone="+7-999-111-22-33",
        budget_str="75000 руб.",
        interest="система управления клиентами" "срочно",
        source="Telegram"
    )
    
    # Можешь раскомментировать строки ниже, чтобы проверить, как работает логика для других бюджетов:
    process_lead("Мария", "+7-900-000-00-00", "15000 рублей", "простой чат-бот", "Сайт")
    process_lead("Иван", "+7-911-555-44-33", "150000 руб.", "полная автоматизация отдела продаж", "Звонок")
    
    # Теперь читаем и показываем только горячих
    print("\n" + "="*50)
    read_hot_leads()