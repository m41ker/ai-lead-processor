import os
import yaml
import logging
import requests
from typing import Any, Dict
from dotenv import load_dotenv
from pydantic import BaseModel, Field, create_model
from openai import OpenAI

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("pipeline.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)

load_dotenv()

client = OpenAI(
    base_url="https://llm.api.cloud.yandex.net/v1",
    api_key=os.getenv("YANDEX_API_KEY")
)


class UniversalPipeline:
    def __init__(self, config_path: str):
        with open(config_path, "r", encoding="utf-8") as f:
            self.config = yaml.safe_load(f)
        
        self.business_name = self.config["business_name"]
        logging.info(f"🏢 Инициализация пайплайна для: {self.business_name}")
        
        self.LeadModel = self._create_dynamic_model()
    
    def _create_dynamic_model(self):
        """Магия: создаем Pydantic-схему на лету. Теперь принимаем ЛЮБОЙ тип данных."""
        fields = {}
        for field_name, description in self.config["schema"].items():
            # ИЗМЕНЕНИЕ: используем Any вместо str, чтобы ИИ мог вернуть число, булево значение или строку
            fields[field_name] = (Any, Field(description=description))
        
        # Убираем пробелы и дефисы из имени класса, чтобы оно было валидным для Python
        safe_name = self.business_name.replace(" ", "").replace("-", "")
        return create_model(f"{safe_name}Model", **fields)
    
    def process(self, raw_text: str) -> Dict[str, Any]:
        """Главный метод: принимает текст → возвращает структуру."""
        logging.info(f"🔄 Обработка сообщения для {self.business_name}")
        
        try:
            # 1. Запрос к ИИ
            response = client.chat.completions.create(
                model=f"gpt://{os.getenv('YANDEX_FOLDER_ID')}/yandexgpt-lite/latest",
                messages=[
                    {"role": "system", "content": self.config["system_prompt"]},
                    {"role": "user", "content": raw_text}
                ],
                temperature=0.0
            )
            
            ai_text = response.choices[0].message.content
            ai_text = ai_text.replace("```json", "").replace("```", "").strip()
            logging.debug(f"Сырой ответ ИИ: {ai_text}")
            
            # 2. Валидация через динамическую модель
            validated = self.LeadModel.model_validate_json(ai_text)
            result = validated.model_dump()
            
            logging.info(f"✅ Данные извлечены: {list(result.keys())}")
            
            # 3. Применяем бизнес-правила
            result = self._apply_business_rules(result)
            
            # 4. Отправка в FastAPI
            self._send_to_crm(result)
            
            return result
            
        except Exception as e:
            logging.error(f"❌ Ошибка в пайплайне: {e}")
            return {}
    
    def _apply_business_rules(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Применяем правила из конфига."""
        rules = self.config.get("rules", {})
        
        # Проверка на срочность по ключевым словам
        # (здесь упрощенно — в реальности правила могут быть сложнее)
        
        return data
    
    def _send_to_crm(self, data: Dict[str, Any]):
        """Отправка в FastAPI."""
        api_url = "http://127.0.0.1:8000/leads"
        try:
            response = requests.post(api_url, json=data, timeout=5)
            response.raise_for_status()
            logging.info("✅ Данные отправлены в CRM")
        except requests.exceptions.RequestException as e:
            logging.error(f"❌ Ошибка отправки в CRM: {e}")


# Удобная функция для запуска
def run_pipeline(case_name: str, text: str):
    """Запускает пайплайн для указанного кейса."""
    config_path = f"cases/{case_name}/config.yaml"
    pipeline = UniversalPipeline(config_path)
    return pipeline.process(text)