# Книжковий магазин (Bookstore)

[![Django CI/CD](https://github.com/kiyalum/BookStore/actions/workflows/django.yml/badge.svg)](https://github.com/kiyalum/BookStore/actions/workflows/django.yml)
[![codecov](https://codecov.io/gh/kiyalum/BookStore/branch/main/graph/badge.svg)](https://codecov.io/gh/kiyalum/BookStore)
[![Docker Pulls](https://img.shields.io/docker/pulls/<DOCKERHUB_USERNAME>/bookstore)](https://hub.docker.com/r/<DOCKERHUB_USERNAME>/bookstore)

Вебзастосунок інтернет-магазину книг на **Django**, з каталогом книг, кошиком покупок, оформленням замовлень та оплатою через **Stripe Checkout**.

## Основний функціонал
- **Каталог книг (`store`):** перегляд активних книг із пагінацією, пошуком за назвою (`?q=`) та фільтрацією за категоріями (`?category=`).
- **Керування каталогом:** створення, редагування та м'яке видалення книг (з автоматичним видаленням порожніх категорій) для користувачів із відповідними правами доступу.
- **Користувачі та кошик (`store`, `cart`):** реєстрація, вхід/вихід, збереження гостьового кошика у сесії та автоматичне об'єднання його з `UserCart` під час входу.
- **Замовлення та оплата (`orders`):** перевірка наявності книг на складі, створення `Order` та `OrderItem` у транзакції, оплата через Stripe Checkout, обробка webhook-подій і надсилання email-підтвердження.

## Технологічний стек
- **Python / Django**
- **Stripe Checkout & Webhooks**
- **pytest / pytest-django / pytest-cov**

## Встановлення та запуск
1. Клонуйте репозиторій та перейдіть до каталогу проєкту:
   ```bash
   git clone <https://github.com/kiyalum/BookStore>
   cd <BookStore>
   
## AI Usage

Під час покращення проєкту AI використовувався для code review, генерації тестів, написання docstrings та документування:

- **Code Review:** проаналізовано складні views (`order_create`, `CustomLoginView`, `payment_process`), виявлено потенційні проблеми (точність розрахунку сум у копійках через `Decimal`, N+1 запити під час злиття кошика, зайві поля у початкових даних форми, обробку повторної оплати). Деталі наведено у `AI_REVIEW.md`.
- **Генерація тестів:** згенеровано тести для моделей `Book`, `Order` та `CustomUser` з використанням `pytest-django` (усі тести перевірено та адаптовано вручну з позначкою `# Generated with AI, reviewed and modified`).
- **Документація та docstrings:** додано docstrings до view-класів і функцій у `store/views.py`, `orders/views.py` та `cart/views.py`, створено цей `README.md` та зафіксовано перелік запитів у `AI_PROMPTS.md`.
