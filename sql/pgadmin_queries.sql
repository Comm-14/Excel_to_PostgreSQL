-- Базовые запросы для просмотра данных в pgAdmin.

-- 1. Список всех импортов.
select *
from import_batches
order by id desc;


-- 2. Последние 100 родительских записей.
select *
from parent_orders
order by id desc
limit 100;


-- 3. Последние 100 дочерних позиций.
select *
from order_items
order by id desc
limit 100;


-- 4. Все родительские записи только из последнего импорта.
select *
from parent_orders
where import_batch_id = (
    select max(id)
    from import_batches
)
order by id;


-- 5. Все дочерние позиции только из последнего импорта.
select i.*
from order_items i
join parent_orders p
    on p.id = i.parent_order_id
where p.import_batch_id = (
    select max(id)
    from import_batches
)
order by i.id;


-- 6. Развёрнутый просмотр: родительская запись + дочерние позиции.
select
    p.id as parent_id,
    p.import_batch_id,
    p.excel_row_number as parent_excel_row_number,
    p.parent_nomenclature,
    p.parent_characteristic,
    p.color,
    p.order_comment,
    p.in_work_qty,
    p.waiting_qty,
    p.extracted_order_code,
    p.extracted_production_task_code,
    i.id as item_id,
    i.excel_row_number as item_excel_row_number,
    i.nomenclature as item_nomenclature,
    i.characteristic as item_characteristic,
    i.quantity as item_quantity
from parent_orders p
left join order_items i
    on i.parent_order_id = p.id
order by p.id, i.id;


-- 7. Та же развёртка, но только по последнему импорту.
select
    p.id as parent_id,
    p.parent_nomenclature,
    p.parent_characteristic,
    p.color,
    p.order_comment,
    i.nomenclature as item_nomenclature,
    i.characteristic as item_characteristic,
    i.quantity as item_quantity
from parent_orders p
left join order_items i
    on i.parent_order_id = p.id
where p.import_batch_id = (
    select max(id)
    from import_batches
)
order by p.id, i.id;


-- 8. Короткая сводка по последнему импорту.
select
    p.parent_nomenclature,
    p.parent_characteristic,
    p.color,
    count(i.id) as item_count,
    coalesce(sum(i.quantity), 0) as total_item_quantity
from parent_orders p
left join order_items i
    on i.parent_order_id = p.id
where p.import_batch_id = (
    select max(id)
    from import_batches
)
group by
    p.parent_nomenclature,
    p.parent_characteristic,
    p.color
order by p.parent_nomenclature, p.parent_characteristic;


-- 9. Проверка сырых строк из Excel.
select *
from raw_excel_rows
order by excel_row_number
limit 100;
