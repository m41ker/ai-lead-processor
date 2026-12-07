import os
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from openai import OpenAI

# 1. Загружаем ключи из .env
load_dotenv()

# 2. Настраиваем клиент для YandexGPT
client = OpenAI(
    base_url="https://llm.api.cloud.yandex.net/v1",
    api_key=os.getenv("YANDEX_API_KEY")
)

# 3. Создаем "чертеж" (схему) данных
class LeadInfo(BaseModel):
    name: str = Field(description="Имя клиента")
    phone: str = Field(description="Номер телефона клиента")
    budget: int = Field(description="Бюджет или сумма сделки в рублях, если не указана - 0")
    product_interest: str = Field(description="Интересующий продукт или услуга")

# 4. Текст клиента
client_message = """
Добрый день! Меня зовут Алексей. 
Хочу внедрить у вас систему управления клиентами. 
Готов выделить на это около 75000 рублей. 
Мой телефон для связи: +7-999-111-22-33.
"""

# 5. УЛУЧШЕННЫЙ ПРОМПТ: четко говорим, что нужно ЗАПОЛНИТЬ поля, а не показывать схему
system_prompt = """
Ты — ассистент по извлечению данных из текста.
Твоя задача — извлечь информацию и вернуть её СТРОГО в формате JSON со следующими полями:
- name: Имя клиента (строка)
- phone: Номер телефона (строка)
- budget: Бюджет в рублях (число, если не указан - 0)
- product_interest: Интересующий продукт (строка)

ВАЖНО: Верни только сам JSON-объект с заполненными данными. Не добавляй никаких пояснений, текста или markdown-обёрток (никаких ```json).
"""

print("Отправляем запрос к ИИ...")

# 6. Отправляем запрос
response = client.chat.completions.create(
    model=f"gpt://{os.getenv('YANDEX_FOLDER_ID')}/yandexgpt-lite/latest",
    messages=[
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": client_message}
    ],
    temperature=0.0 # Максимальная точность
)

# 7. Получаем текст ответа
ai_response_text = response.choices[0].message.content

# 8. ОЧИСТКА: удаляем markdown-обёртки, если ИИ всё-таки их добавил
ai_response_text = ai_response_text.replace("```json", "").replace("```", "").strip()

print("\n--- Сырой ответ от ИИ (после очистки) ---")
print(ai_response_text)

# 9. ВАЛИДАЦИЯ: Превращаем текст от ИИ в строгий объект Pydantic
try:
    extracted_data = LeadInfo.model_validate_json(ai_response_text)
    
    print("\n--- ✅ Успешно извлеченные данные ---")
    print(f"Имя: {extracted_data.name}")
    print(f"Телефон: {extracted_data.phone}")
    print(f"Бюджет: {extracted_data.budget} руб.")
    print(f"Интерес: {extracted_data.product_interest}")
        # ... (предыдущий код с print успешно извлеченных данных) ...
    
    # 10. СОХРАНЕНИЕ: Имитируем сохранение лида в базу данных или CRM
    import json
    
    # model_dump() превращает объект Pydantic обратно в обычный словарь Python
    lead_dict = extracted_data.model_dump()
    
    # Сохраняем в файл leads.json (ensure_ascii=False сохраняет кириллицу читаемой)
    with open("leads.json", "a", encoding="utf-8") as file:
        json.dump(lead_dict, file, indent=2, ensure_ascii=False)
        file.write("\n") # Добавляем перенос строки для красоты
        
    print("\n💾 Данные успешно сохранены в файл leads.json!")
    
except Exception as e:
    print("\n--- ❌ Ошибка валидации ---")
    print("ИИ вернул данные в неправильном формате.")
    print(f"Ошибка: {e}")