import os
import logging
import requests
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from openai import OpenAI

# 1. Настройка логирования (заменяет print)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("pipeline.log", encoding="utf-8"), # Пишем в файл
        logging.StreamHandler() # И дублируем в консоль
    ]
)

load_dotenv()

client = OpenAI(
    base_url="https://llm.api.cloud.yandex.net/v1",
    api_key=os.getenv("YANDEX_API_KEY")
)

class LeadInfo(BaseModel):
    name: str = Field(description="Имя клиента")
    phone: str = Field(description="Номер телефона клиента")
    status: str = Field(description="Статус: горячий, тёплый, холодный или срочный")
    notes: str = Field(description="Краткая суть запроса или комментарий")

def process_lead(client_message: str):
    logging.info("Начало обработки нового лида.")
    
    system_prompt = """
    Ты — ассистент по извлечению данных из текста для CRM.
    Верни СТРОГО JSON с полями: name, phone, status (горячий/тёплый/холодный/срочный), notes.
    Без markdown-обёрток.
    """
    
    try:
        # 2. Обращение к ИИ с обработкой сетевых ошибок
        logging.info("Отправка запроса к YandexGPT...")
        response = client.chat.completions.create(
            model=f"gpt://{os.getenv('YANDEX_FOLDER_ID')}/yandexgpt-lite/latest",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": client_message}
            ],
            temperature=0.0
        )
        
        ai_text = response.choices[0].message.content.replace("```json", "").replace("```", "").strip()
        logging.debug(f"Сырой ответ ИИ: {ai_text}")
        
        # 3. Валидация
        extracted_data = LeadInfo.model_validate_json(ai_text)
        logging.info(f"Данные успешно валидированы: {extracted_data.name}, {extracted_data.status}")
        
        if extracted_data.status == "срочный":
            logging.warning("🚨 ВНИМАНИЕ: СРОЧНЫЙ ЛИД! Требуется немедленный звонок!")
        
        # 4. Отправка в FastAPI с обработкой ошибок
        api_url = "http://127.0.0.1:8000/leads"
        logging.info(f"Отправка POST-запроса на {api_url}")
        
        api_response = requests.post(api_url, json=extracted_data.model_dump(), timeout=5)
        api_response.raise_for_status() # Вызовет ошибку, если статус не 2xx
        
        logging.info("✅ Лид успешно создан в CRM через FastAPI!")
        
    except requests.exceptions.RequestException as e:
        # Ловим ошибки сети (нет интернета, сервер упал, таймаут)
        logging.error(f"❌ Ошибка сети при запросе: {e}")
    except Exception as e:
        # Ловим все остальные ошибки (например, валидация Pydantic не прошла)
        logging.error(f"❌ Критическая ошибка в пайплайне: {e}")

# Запуск
if __name__ == "__main__":
    test_message = "Срочно нужен сайт, горит дедлайн завтра, мой телефон 89001234567, я Иван"
    process_lead(test_message)