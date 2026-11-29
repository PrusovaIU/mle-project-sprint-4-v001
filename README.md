# Сервис рекомендательной системы

Сервис онлайн-выдачи рекомендаций, который формирует персонализированный 
список треков, интеллектуально смешивая офлайн-профиль пользователя, его 
свежую историю прослушиваний (онлайн) и глобальную популярность треков. 

## Структура проекта

```text
├── app                                             
│   ├── api                                 # Эндпоинты и зависимости FastAPI
│   │   ├── deps
│   │   │   ├── __init__.py
│   │   │   └── usecases.py
│   │   ├── __init__.py
│   │   └── router.py
│   ├── app.py                              # Приложение FastAPI
│   ├── core                                # Конфигурация и настройки приложения
│   │   ├── config.py
│   │   ├── __init__.py
│   ├── __init__.py
│   ├── schemas                             # Pydantic-модели
│   │   ├── config                    # Модели для конфигурации
│   │   │   ├── artifacts.py
│   │   │   ├── __init__.py
│   │   │   └── s3.py
│   │   ├── __init__.py
│   │   └── recommendation.py         # Модели для валидации запросов
│   ├── services                            # Внешние сервисы
│   │   ├── __init__.py
│   │   └── s3_client.py              # Клиент для работы с S3
│   ├── usecases                            # Бизнес-логика
│   │   ├── __init__.py
│   │   └── recommendation.py
│   └── utils                               # Утилиты
│       ├── data_loader.py                  # Загрузчик данных
│       ├── __init__.py 
│       └── similar.py                      # Методы для поиска похожих треков
├── debug.py                                      # Скрипт запуска сервиса для дебага
├── docs                                          # Документация
│   ├── env-template                        # Шаблон конфигурации сервиса
│   ├── recommend_system
│   │   ├── request_with_history
│   │   │   ├── request.png
│   │   │   └── response.png
│   │   └── request_without_history
│   │       ├── request.png
│   │       └── response.png
│   ├── step2_s3.jpg
│   └── step3_s3.jpg
├── recommendations.ipynb                         # Ноутбук с обучением моделей рекомендательной системы
├── requirements.txt
├── tests                                         # Тесты
│   ├── conftest.py     
│   ├── __init__.py 
│   ├── test_coldstart.py                   # Тесты для пользователя без персональных рекомендаций               
│   ├── test_online_offline.py              # Тесты для пользователя с персональными рекомендациями и онлайн-историей
│   ├── test_personal.py                    # Тесты для пользователя с персональными рекомендациями, но без онлайн-истории
│   └── test_service.log                    # Логи тестов
```

## Инструкция по запуску

### 1. Требования

* Python 3.10+
* Доступ к S3-хранилищу (Yandex Cloud Object Storage или совместимому) с 
артефактами моделей.

### 2. Установка и настройка

1. Создайте и активируйте виртуальное окружение:

```shell
python -m venv venv
source venv/bin/activate
```

2. Установите зависимости

```shell
pip install -r requirements.txt
```

3. Настройте переменные окружения

Скопируйте шаблон и заполните реальными данными доступа к S3:

```shell
cp docs/env-template .env
```
