import os
from dotenv import load_dotenv
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import CharacterTextSplitter
from yandex_gpt import YandexGPT # Мы используем нашу обертку из Дня 1

# 1. Загрузка переменных окружения
load_dotenv()
FOLDER_ID = os.getenv("YANDEX_FOLDER_ID")
API_KEY = os.getenv("YANDEX_API_KEY")

# 2. Загружаем наш большой файл
loader = TextLoader("products.txt", encoding="utf-8")
documents = loader.load()

# 3. Разбиваем текст на чанки (кусочки)
# chunk_size=200 - размер одного куска в символах
# chunk_overlap=20 - сколько символов перекрывается между кусками (чтобы не терять смысл на стыках)
text_splitter = CharacterTextSplitter(chunk_size=200, chunk_overlap=20)
chunks = text_splitter.split_documents(documents)

print(f"Документ разбит на {len(chunks)} частей.")

# 4. Функция простого поиска по ключевым словам
def find_relevant_chunks(query, chunks):
    """Ищет чанки, в которых встречаются слова из вопроса"""
    query_words = set(query.lower().split())
    relevant = []
    
    for chunk in chunks:
        chunk_text = chunk.page_content.lower()
        # Если хотя бы одно слово из вопроса есть в чанке, считаем его полезным
        if any(word in chunk_text for word in query_words):
            relevant.append(chunk.page_content)
            
    return relevant

# 5. Основная логика бота
def ask_about_products(question):
    print("\n🔍 Ищу информацию...")
    
    # Находим нужные части текста
    context_parts = find_relevant_chunks(question, chunks)
    
    if not context_parts:
        return "Извините, я не нашел информации по вашему запросу в базе продуктов."
    
    # Собираем найденные части в один текст для нейросети
    context = "\n\n".join(context_parts)
    
    # Формируем промпт
    prompt = f"""
    Ты эксперт по продуктам компании. Ответь на вопрос пользователя, используя ТОЛЬКО следующую информацию:
    
    Информация о продуктах:
    {context}
    
    Вопрос пользователя: {question}
    
    Если в информации нет ответа, так и скажи.
    """
    
    # Отправляем в YandexGPT
    llm = YandexGPT(folder_id=FOLDER_ID, api_key=API_KEY)
    response = llm.generate(prompt)
    
    return response

# 6. Запуск в цикле
if __name__ == "__main__":
    print("🤖 Бот-эксперт по продуктам запущен!")
    print("Напиши 'выход' или 'quit', чтобы закончить.\n")
    
    while True:
        user_question = input("Задайте вопрос о продуктах: ")
        
        # Проверяем команду выхода
        if user_question.lower() in ["выход", "quit", "exit"]:
            print("👋 До свидания!")
            break
        
        # Если вопрос пустой — пропускаем
        if not user_question.strip():
            continue
        
        answer = ask_about_products(user_question)
        print(f"\n🤖 Ответ: {answer}\n")