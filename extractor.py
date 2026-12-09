import os
import requests  # библиотека для отправки HTTP-запросов в FastAPI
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

# 3. Создаем "чертеж" данных. 
# Теперь схема точно совпадает с тем, что ждет наш FastAPI из Дня 7!
class LeadInfo(BaseModel):
    name: str = Field(description="Имя клиента")
    phone: str = Field(description="Номер телефона клиента")
    status: str = Field(description="Статус: горячий, тёплый, холодный или срочный")
    notes: str = Field(description="Краткая суть запроса или комментарий")

# 4. Текст клиента (добавил слово "срочно", чтобы ИИ правильно определил статус)
client_message = """
Срочно нужен сайт, горит дедлайн завтра, мой телефон 89001234567, я Иван 
"""

# 5. Промпт под новую схему
system_prompt = """
Ты — ассистент по извлечению данных из текста для CRM.
Твоя задача — извлечь информацию и вернуть её СТРОГО в формате JSON со следующими полями:
- name: Имя клиента (строка)
- phone: Номер телефона (строка)
- status: СТРОГО одно из значений: "горячий", "тёплый", "холодный", "срочный"
- notes: Краткая суть запроса (строка)

ВАЖНО: Верни только сам JSON-объект. Никаких пояснений или markdown-обёрток (```json).
"""

print("🔄 Отправляем запрос к ИИ...")

# 6. Отправляем запрос
response = client.chat.completions.create(
    model=f"gpt://{os.getenv('YANDEX_FOLDER_ID')}/yandexgpt-lite/latest",
    messages=[
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": client_message}
    ],
    temperature=0.0 # Максимальная точность
)

# 7. Получаем и очищаем текст ответа
ai_response_text = response.choices[0].message.content
ai_response_text = ai_response_text.replace("```json", "").replace("```", "").strip()

print("\n--- Сырой ответ от ИИ (после очистки) ---")
print(ai_response_text)

# 8. ВАЛИДАЦИЯ
try:
    extracted_data = LeadInfo.model_validate_json(ai_response_text)
    
    print("\n--- ✅ Успешно извлечены и валидированы данные ---")
    print(f"Имя: {extracted_data.name}")
    print(f"Телефон: {extracted_data.phone}")
    print(f"Статус: {extracted_data.status}")
    print(f"Заметки: {extracted_data.notes}")

    if extracted_data.status == "срочный":
        
        print("🚨 ВНИМАНИЕ: СРОЧНЫЙ ЛИД! Требуется немедленный звонок!")
    
    # Отправляем в FastAPI вместо сохранения в JSON-файл
    api_url = "http://127.0.0.1:8000/leads"
    lead_dict = extracted_data.model_dump() # Превращаем в словарь для requests
    
    print(f"\n📤 Отправляем POST-запрос на {api_url}")
    api_response = requests.post(api_url, json=lead_dict)
    
    if api_response.status_code == 200:
        print("🎉 Лид успешно создан в CRM через FastAPI!")
        print("Ответ сервера:", api_response.json())
    else:
        print(f"❌ Ошибка API. Код: {api_response.status_code}")
        print("Детали:", api_response.text)
        
except Exception as e:
    print("\n--- ❌ Ошибка валидации ---")
    print("ИИ вернул данные в неправильном формате.")
    print(f"Ошибка: {e}")