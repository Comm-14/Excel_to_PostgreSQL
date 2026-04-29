# Excel to PostgreSQL

ETL-проект для импорта данных из Excel-диспетчеризации в локальную PostgreSQL с заделом под дальнейшую аналитику в Metabase.

## Что умеет сейчас

- читает `.xlsx` файл;
- выделяет родительские строки и связанные с ними позиции;
- сохраняет сырой слой строк Excel;
- сохраняет нормализованный слой `parent_orders` и `order_items`;
- защищает от повторного импорта одного и того же файла по хэшу.

## Структура данных

Проект исходит из текущей структуры файла:

- строка с признаками в колонках `F/G/H/I` считается родительской;
- последующие строки с данными в `A` и `D` считаются дочерними позициями;
- количество дочерней позиции читается из `J`;
- из комментария родительской строки дополнительно извлекаются коды вида `АА-00003861` и `Номер задания на производство: ...`.

Если формат Excel позже изменится, править нужно логику в [src/excel_to_postgres/parser.py](/Users/comm_14/python_projects/Excel_to_PostgreSQL/src/excel_to_postgres/parser.py).

## Быстрый старт без Docker

Требования:

- Python 3.9+
- локальная PostgreSQL

Шаги:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install .
cp .env.example .env
```

В `.env` укажите свою строку подключения:

```env
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/excel_dispatch
```

Создайте таблицы:

```bash
excel-to-postgres init-db
```

Импортируйте файл:

```bash
excel-to-postgres import "Dispetcherizatsiya ShP - (monitor sop_shveyka pf) Urazbakhtin (XLSX).xlsx"
```

## PostgreSQL в Docker

Для локальной разработки можно поднять PostgreSQL через Docker:

```bash
docker compose up -d postgres
```

После этого используйте `.env.example` без изменений и выполните:

```bash
excel-to-postgres init-db
excel-to-postgres import "Dispetcherizatsiya ShP - (monitor sop_shveyka pf) Urazbakhtin (XLSX).xlsx"
```

## Metabase как опция

Metabase не является обязательной частью MVP. Если Docker есть, его можно поднять отдельно:

```bash
docker compose --profile metabase up -d metabase
```

Дальше в Metabase нужно подключиться к той же PostgreSQL базе.

## Таблицы

- `import_batches` — сведения о запуске импорта;
- `raw_excel_rows` — сырой слой строк Excel;
- `parent_orders` — родительские записи;
- `order_items` — дочерние позиции.

## Следующие шаги

- добавить Alembic-миграции вместо `create_all`;
- вынести аналитические `VIEW` под Metabase;
- покрыть парсер тестами на контрольных Excel-файлах;
- добавить загрузку из директории с несколькими файлами.
