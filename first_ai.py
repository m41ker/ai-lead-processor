import os
from dotenv import load_dotenv
from openai import OpenAI

# Загружаем ключи из .env
load_dotenv()
api_key = os.getenv("YANDEX_API_KEY")
folder_id = os.getenv("YANDEX_FOLDER_ID")

# Настраиваем клиент для YandexGPT
client = OpenAI(
    base_url="https://llm.api.cloud.yandex.net/v1",
    api_key=api_key
)

# Читаем базу знаний из файла
with open("product_info.txt", "r", encoding="utf-8") as file:
    product_text = file.read()

# Системный промпт - строгая инструкция для ИИ
system_prompt = f"""Ты - строгий эксперт по продукту.
Твоя задача - отвечать на вопросы пользователя, используя ТОЛЬКО информацию из следующего текста:

{product_text}

СТРОГИЕ ПРАВИЛА (нарушать запрещено):
1. Если в тексте есть прямой ответ на вопрос, дай его кратко и по делу.
2. Если в тексте НЕТ прямого ответа на вопрос, ты ОБЯЗАН ответить ТОЛЬКО этой фразой, слово в слово:
"К сожалению, в моей базе знаний нет этой информации."
3. ЗАПРЕЩЕНО писать фразы вроде "в тексте не указано", "я не могу знать", "однако".
4. ЗАПРЕЩЕНО делать предположения или использовать свои общие знания о кофемашинах.
"""

print("=" * 50)
print("Бот-эксперт по продукту SmartBrew Pro запущен!")
print("Задавайте вопросы или напишите 'выход' для завершения")
print("=" * 50)

# Бесконечный цикл общения
while True:
    user_question = input("\nВаш вопрос: ")

    # Проверка на выход
    if user_question.lower() in ["выход", "exit", "quit", "стоп"]:
        print("До свидания!")
        break

    # Отправляем запрос к YandexGPT
    response = client.chat.completions.create(
        model=f"gpt://{folder_id}/yandexgpt-lite/latest",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_question}
        ],
        temperature=0.1
    )

    # Выводим ответ
    print("\nОтвет бота:", response.choices[0].message.content)