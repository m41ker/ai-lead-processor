from core.pipeline import run_pipeline

# Сообщение от поставщика завода арматуры
supplier_message = """
Добрый день! Это ООО 'МеталлТорг'. 
Предлагаем поставку арматуры А500С по ГОСТ 34028-2016.
Объем: 60 тонн. Цена: 55000 руб/тонна.
Контакт: Сергей, +7-916-123-45-67.
Нужно отгрузить срочно, до конца недели!
"""

result = run_pipeline("armatura_factory", supplier_message)
print("\n📋 Итоговый результат:")
for key, value in result.items():
    print(f"  {key}: {value}")