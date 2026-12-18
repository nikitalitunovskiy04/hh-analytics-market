# hh-analytics-market

## О проекте
Автоматический мониторинг рынка вакансий аналитика данных (junior+, DA, PA, BI) в России и Беларуси на основе данных hh.ru (веб-скрапинг через Playwright, т.к. публичный API закрыт).

## Стек
Python 3.11, PostgreSQL 15, SQL, Docker, Playwright, Power BI Desktop.

## Структура репозитория
Описание каталогов и файлов проекта.

## Схема пайплайна
Extract (hh.ru через Playwright) → Transform (clean, skills) → Load (PostgreSQL) → Marts → Power BI.

## Как запустить

### Установка браузера Playwright
Для веб-скрапинга hh.ru необходим Chromium:

```bash
pip install -r requirements.txt
playwright install chromium
```

### Запуск через Docker Compose
Инструкция по развёртыванию через Docker Compose.

## Выводы
Ответы на исследовательские вопросы (навыки, зарплаты, форматы работы, динамика).

## Ограничения
Известные ограничения и зоны роста проекта.
