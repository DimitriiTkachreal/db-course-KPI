-- Тригер BEFORE INSERT, DELETE на таблиці Orders (варіант 19).
--
-- INSERT: користувач має існувати; порожня дата замовлення замінюється поточною;
--         дата не може бути пізнішою за поточну і ранішою за дату реєстрації користувача;
--         адреса доставки нормалізується: прибираються зайві пробіли, додається префікс "м. ".
-- DELETE: рядки замовлення з OrderItem вилучаються курсором; якщо замовленню не більше
--         14 днів (скасування до відвантаження), кількість товару повертається на склад Items.Quantity.

CREATE OR REPLACE FUNCTION orders_before_ins_del() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE
    reg_date   date;
    addr       text;
    line       record;
    lines_cur  CURSOR (oid integer) FOR
        SELECT "ArticleID", "Quantity" FROM "OrderItem" WHERE "OrderID" = oid FOR UPDATE;
    n_lines    integer := 0;
    n_returned integer := 0;
BEGIN
    CASE TG_OP
    WHEN 'INSERT' THEN
        IF NEW."UserID" IS NULL THEN
            RETURN NEW;  -- відхилить обмеження NOT NULL
        END IF;

        BEGIN
            SELECT "CreationDate" INTO STRICT reg_date
            FROM "Users" WHERE "UserID" = NEW."UserID";
        EXCEPTION
            WHEN no_data_found THEN
                RAISE EXCEPTION 'Користувача з UserID = % не існує.', NEW."UserID"
                    USING ERRCODE = 'foreign_key_violation', CONSTRAINT = 'Orders_UserID_fkey';
        END;

        IF NEW."OrderDate" IS NULL THEN
            NEW."OrderDate" := CURRENT_DATE;
        ELSIF NEW."OrderDate" > CURRENT_DATE THEN
            RAISE EXCEPTION 'Дата замовлення % пізніша за поточну дату.', NEW."OrderDate";
        ELSIF NEW."OrderDate" < reg_date THEN
            RAISE EXCEPTION 'Дата замовлення % раніша за дату реєстрації користувача %.',
                NEW."OrderDate", reg_date;
        END IF;

        IF NEW."DeliveryAddress" IS NOT NULL THEN
            addr := regexp_replace(btrim(NEW."DeliveryAddress"), '\s+', ' ', 'g');
            IF addr = '' THEN
                RAISE EXCEPTION 'Адреса доставки порожня.';
            END IF;
            IF addr NOT LIKE 'м. %' THEN
                addr := 'м. ' || addr;
            END IF;
            NEW."DeliveryAddress" := addr;
        END IF;
        RETURN NEW;

    WHEN 'DELETE' THEN
        OPEN lines_cur(OLD."OrderID");
        LOOP
            FETCH lines_cur INTO line;
            EXIT WHEN NOT FOUND;
            n_lines := n_lines + 1;
            IF OLD."OrderDate" >= CURRENT_DATE - 14 THEN
                UPDATE "Items" SET "Quantity" = "Quantity" + line."Quantity"
                WHERE "ArticleID" = line."ArticleID";
                n_returned := n_returned + line."Quantity";
            END IF;
            DELETE FROM "OrderItem" WHERE CURRENT OF lines_cur;
        END LOOP;
        CLOSE lines_cur;

        RAISE NOTICE 'Замовлення %: вилучено рядків OrderItem: %, повернуто на склад одиниць: %.',
            OLD."OrderID", n_lines, n_returned;
        RETURN OLD;
    END CASE;
END;
$$;

DROP TRIGGER IF EXISTS orders_before_ins_del_trg ON "Orders";

CREATE TRIGGER orders_before_ins_del_trg
    BEFORE INSERT OR DELETE ON "Orders"
    FOR EACH ROW EXECUTE FUNCTION orders_before_ins_del();
