# Бензин Уралмаш — Cloudflare Workers

Новая версия для бесплатного Cloudflare Workers. Исходная Railway-версия и ветка main не меняются.

## Перенос
- Telegram webhook вместо постоянного polling;
- проверка tboo.ru каждые 5 минут;
- наличие АИ-92/АИ-95 и цены по 8 АЗС из текущей конфигурации;
- уведомления о появлении/исчезновении топлива и снижении цены;
- меню, подписка, список АЗС, настройки, справочные разделы автомоек/магазинов;
- статистика пользователей и уведомлений;
- импорт старого state.json через защищённый endpoint.

## Настройка
1. Создать KV namespace с именем uralmash-fuel-state.
2. В wrangler.jsonc заменить REPLACE_WITH_KV_NAMESPACE_ID на ID созданного namespace.
3. Установить секреты: BOT_TOKEN, OWNER_ID, WEBHOOK_SECRET, SETUP_SECRET.
4. Выполнить npx wrangler deploy.
5. Проверить /health.
6. Экспортировать старый data/state.json из Railway Volume, если он существует. Передать его POST-запросом на /admin/import-state?key=SETUP_SECRET.
7. Вызвать POST /admin/set-webhook?key=SETUP_SECRET.
8. Проверить /start, /status, меню, /stats владельца и дождаться Cron.
9. Только после проверки остановить Railway service.

## Секреты
- BOT_TOKEN: токен Telegram-бота.
- OWNER_ID: Telegram ID владельца.
- WEBHOOK_SECRET: случайная строка 32+ символа, только латиница/цифры/подчёркивание.
- SETUP_SECRET: отдельная случайная строка для административных endpoint.

## Важно
Не отключать Railway до успешного теста Cloudflare и проверки перенесённой подписки. После переключения webhook не запускать параллельно два мониторинга, чтобы не получить дубли уведомлений.

Cloudflare Workers Free: 100 000 входящих запросов в сутки, 10 мс CPU на запуск и до 5 Cron Triggers на аккаунт. KV Free: 1 000 записей в сутки. Состояние записывается на событие пользователя и после каждого пятиминутного цикла.
