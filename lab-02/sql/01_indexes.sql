-- Індекси B-tree і BRIN (варіант 19). Дані: Users, Orders, OrderItem по ~100000 рядків з РГР.
-- Блоки 1 і 2 можна виконувати повторно в будь-якому порядку.

-- 0. Підготовка, виконується один раз.
-- Дати в Orders згенеровано випадково, тому порядок рядків на диску не залежить від OrderDate
-- (pg_stats.correlation ≈ 0). У реальному магазині замовлення додаються в хронологічному порядку.
-- Такий стан відтворено впорядкуванням таблиці за OrderDate командою CLUSTER.
CREATE INDEX IF NOT EXISTS "Orders_OrderDate_idx" ON "Orders" USING btree ("OrderDate");
CLUSTER "Orders" USING "Orders_OrderDate_idx";
DROP INDEX "Orders_OrderDate_idx";
ANALYZE "Orders";
ANALYZE "Users";

SELECT tablename, attname, correlation
FROM pg_stats
WHERE (tablename, attname) IN (('Orders', 'OrderDate'), ('Users', 'CreationDate'));

-- Для порівняння в однакових умовах вимикаються паралельні плани (діє в межах сесії).
SET max_parallel_workers_per_gather = 0;

-- 1. B-tree.
DROP INDEX IF EXISTS "Orders_OrderDate_brin";
DROP INDEX IF EXISTS "Users_CreationDate_brin";
CREATE INDEX IF NOT EXISTS "Orders_OrderDate_idx"   ON "Orders" USING btree ("OrderDate");
CREATE INDEX IF NOT EXISTS "Orders_UserID_idx"      ON "Orders" USING btree ("UserID");
CREATE INDEX IF NOT EXISTS "Users_CreationDate_idx" ON "Users"  USING btree ("CreationDate");
ANALYZE "Orders";
ANALYZE "Users";

-- 2. BRIN. B-tree за датами вилучаються, щоб планувальник обирав між BRIN і Seq Scan.
-- pages_per_range = 16: таблиця Orders займає 1162 сторінки, отже ~73 діапазони.
DROP INDEX IF EXISTS "Orders_OrderDate_idx";
DROP INDEX IF EXISTS "Users_CreationDate_idx";
CREATE INDEX IF NOT EXISTS "Orders_OrderDate_brin"   ON "Orders" USING brin ("OrderDate")    WITH (pages_per_range = 16);
CREATE INDEX IF NOT EXISTS "Users_CreationDate_brin" ON "Users"  USING brin ("CreationDate") WITH (pages_per_range = 16);
CREATE INDEX IF NOT EXISTS "Orders_UserID_idx"       ON "Orders" USING btree ("UserID");
ANALYZE "Orders";
ANALYZE "Users";

-- Розміри індексів.
SELECT indexrelname, pg_size_pretty(pg_relation_size(indexrelid)) AS size
FROM pg_stat_user_indexes
WHERE relname IN ('Orders', 'Users')
ORDER BY 1;
