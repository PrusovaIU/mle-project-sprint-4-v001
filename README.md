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
### 3. Запуск сервиса

```shell
uvicorn app.app:app --host 0.0.0.0 --port 8080 --reload
```

**Swagger-документация будет доступна по адресу: http://127.0.0.1:8080/docs**

При первом запуске сервис автоматически загрузит файлы .parquet (ALS, 
offline_ranked, similar, top_popular) из S3 в локальную 
директорию artifacts/ (настраивается в .env).

## Стратегия смешивания рекомендаций

Сервис использует многоканальный подход к формированию итогового списка. Для 
каждого трека-кандидата рассчитывается final_score по следующей логике:

### 1. Источники сигналов (нормализуются методом Min-Max в диапазон [0, 1]):

* **ALS**: Персональные рекомендации из матричной факторизации (офлайн).
* **Offline Ranked**: Предварительно рассчитанные офлайн-ранжированные 
рекомендации для пользователя.
* **Item-to-Item**: Онлайн-сигнал. Строится по последним N трекам из истории 
запроса. Для каждого похожего трека берётся максимальная оценка схожести, 
чтобы избежать "раздувания" веса из-за повторов.
* **Popular**: Глобальная популярность трека. Используется как небольшой буст 
и как fallback.

### 2. Формула итогового скора

* **Офлайн-сигнал**: offline_s = 0.5 * als_s + 0.5 * ranked_s
* **Базовое смешивание**: base = alpha * offline_s + (1.0 - alpha) * i2i_s 
* **Итоговый скор**: final_score = base + 0.05 * pop_s

### 3. Роль параметра alpha

Параметр alpha (от 0.0 до 1.0, по умолчанию 0.6) управляет балансом:

* **alpha = 1.0**: Полный упор на стабильный офлайн-профиль пользователя.
* **alpha = 0.0**: Полный упор на свежую историю прослушиваний 
(реактивные i2i-рекомендации).

### 4. Обработка Cold Start

Если у пользователя нет офлайн-профиля (ALS/ranked) и не передана история, 
сервис автоматически переключается в режим `Cold Start`, возвращая 
отсортированный список треков из top_popular.

## Примеры использования API

### Запрос без истории (Cold Start)

Возвращает только популярные треки, так как пользователь новый или не имеет 
истории.

**Запрос**

![](docs/recommend_system/request_without_history/request.png)

```shell
curl -X 'POST' 'http://127.0.0.1:8080/recommendations' \
  -H 'Content-Type: application/json' \
  -d '{
  "user_id": 1,
  "limit": 10,
  "alpha": 0.6
}'
```

**Ответ**

![](docs/recommend_system/request_without_history/response.png)

```json
{
  "user_id": 1,
  "is_cold_start": true,
  "recommendations": [
    {
      "track_id": 53404,
      "final_score": 0.05,
      "als_score": 0,
      "i2i_score": 0,
      "popularity_score": 1,
      "sources": [
        "popular"
      ]
    },
    {
      "track_id": 178529,
      "final_score": 0.044567,
      "als_score": 0,
      "i2i_score": 0,
      "popularity_score": 0.891331,
      "sources": [
        "popular"
      ]
    },
    {
      "track_id": 33311009,
      "final_score": 0.039228,
      "als_score": 0,
      "i2i_score": 0,
      "popularity_score": 0.784556,
      "sources": [
        "popular"
      ]
    },
    {
      "track_id": 6705392,
      "final_score": 0.038801,
      "als_score": 0,
      "i2i_score": 0,
      "popularity_score": 0.776027,
      "sources": [
        "popular"
      ]
    },
    {
      "track_id": 37384,
      "final_score": 0.038085,
      "als_score": 0,
      "i2i_score": 0,
      "popularity_score": 0.761698,
      "sources": [
        "popular"
      ]
    },
    {
      "track_id": 24692821,
      "final_score": 0.036812,
      "als_score": 0,
      "i2i_score": 0,
      "popularity_score": 0.736236,
      "sources": [
        "popular"
      ]
    },
    {
      "track_id": 795836,
      "final_score": 0.036293,
      "als_score": 0,
      "i2i_score": 0,
      "popularity_score": 0.725855,
      "sources": [
        "popular"
      ]
    },
    {
      "track_id": 328683,
      "final_score": 0.036053,
      "als_score": 0,
      "i2i_score": 0,
      "popularity_score": 0.721052,
      "sources": [
        "popular"
      ]
    },
    {
      "track_id": 60292250,
      "final_score": 0.035548,
      "als_score": 0,
      "i2i_score": 0,
      "popularity_score": 0.710956,
      "sources": [
        "popular"
      ]
    },
    {
      "track_id": 17079396,
      "final_score": 0.034674,
      "als_score": 0,
      "i2i_score": 0,
      "popularity_score": 0.693473,
      "sources": [
        "popular"
      ]
    }
  ]
}
```

### Запрос с историей (Смешанная выдача)

Сервис объединяет офлайн-профиль пользователя и i2i-похожесть на последние 
прослушанные треки.

**Запрос**

![](docs/recommend_system/request_with_history/request.png)

```shell
curl -X 'POST' 'http://127.0.0.1:8080/recommendations' \
  -H 'Content-Type: application/json' \
  -d '{
  "user_id": 451571,
  "history": [
    {"track_id": 29544272, "listened_at": "2026-11-29T11:47:30"},
    {"track_id": 101490148, "listened_at": "2026-11-29T11:47:30"}
  ],
  "limit": 10,
  "alpha": 0.6
}'
```

**Ответ**

![](docs/recommend_system/request_with_history/response.png)

```json
{
  "user_id": 451571,
  "is_cold_start": false,
  "recommendations": [
    {
      "track_id": 24692821,
      "final_score": 0.998971,
      "als_score": 0.873863,
      "i2i_score": 1,
      "popularity_score": 0.736236,
      "sources": [
        "als",
        "offline_ranked",
        "i2i",
        "popular"
      ]
    },
    {
      "track_id": 795836,
      "final_score": 0.565986,
      "als_score": 0.821444,
      "i2i_score": 0,
      "popularity_score": 0.725855,
      "sources": [
        "als",
        "offline_ranked",
        "popular"
      ]
    },
    {
      "track_id": 6705392,
      "final_score": 0.490415,
      "als_score": 0.701072,
      "i2i_score": 0,
      "popularity_score": 0.776027,
      "sources": [
        "als",
        "offline_ranked",
        "popular"
      ]
    },
    {
      "track_id": 42197229,
      "final_score": 0.364202,
      "als_score": 0.459902,
      "i2i_score": 0.499215,
      "popularity_score": 0.530907,
      "sources": [
        "als",
        "i2i",
        "popular"
      ]
    },
    {
      "track_id": 33311009,
      "final_score": 0.349741,
      "als_score": 0,
      "i2i_score": 0.776282,
      "popularity_score": 0.784556,
      "sources": [
        "i2i",
        "popular"
      ]
    },
    {
      "track_id": 2278985,
      "final_score": 0.325473,
      "als_score": 1,
      "i2i_score": 0,
      "popularity_score": 0.509454,
      "sources": [
        "als",
        "popular"
      ]
    },
    {
      "track_id": 328683,
      "final_score": 0.30732,
      "als_score": 0.448758,
      "i2i_score": 0,
      "popularity_score": 0.721052,
      "sources": [
        "als",
        "offline_ranked",
        "popular"
      ]
    },
    {
      "track_id": 137670,
      "final_score": 0.293706,
      "als_score": 0.440071,
      "i2i_score": 0,
      "popularity_score": 0.58112,
      "sources": [
        "als",
        "offline_ranked",
        "popular"
      ]
    },
    {
      "track_id": 732401,
      "final_score": 0.281843,
      "als_score": 0.423644,
      "i2i_score": 0,
      "popularity_score": 0.595632,
      "sources": [
        "als",
        "offline_ranked",
        "popular"
      ]
    },
    {
      "track_id": 34976783,
      "final_score": 0.263741,
      "als_score": 0,
      "i2i_score": 0.586105,
      "popularity_score": 0.585984,
      "sources": [
        "i2i",
        "popular"
      ]
    }
  ]
}
```

## Тестирование

Проект покрыт модульными тестами с использованием `pytest`.

### Запуск тестов

```shell
pytest tests
```

![](docs/recommend_system/tests.png)

Результаты и подробные логи каждого шага также сохраняются в файл 
[test_service.log](tests/test_service.log).

### Покрытие тестов

**1. [test_coldstart.py](tests/test_coldstart.py)**

Проверяет, что:

* пользователю без истории возвращаются популярные треки, 
отсортированные по убыванию.
* при наличии истории, но отсутствии офлайн-профиля, 
используются только i2i-рекомендации.

**2. [test_online_offline.py](tests/test_online_offline.py)**

Проверяет:

* корректность объединения als, offline_ranked и i2i.
* если `als_score > 0`, то в sources обязательно есть "als" (и аналогично для 
других каналов).
* что треки из history гарантированно не попадают в ответ.
* что при `alpha=0.0` i2i-треки ранжируются выше офлайн-треков, при 
`alpha=1.0` — наоборот.
* отсутствие отрицательных значений в final_score 

**3. [test_personal.py](tests/test_personal.py)**

Проверяет:

* корректность работы офлайн-сценария без истории.
* что офлайн-ранжирование предпочитает треки с более высоким исходным скором.
* если каких-то источников рекомендаций не хватает, система не ломается и не 
выдает отрицательные оценки.
