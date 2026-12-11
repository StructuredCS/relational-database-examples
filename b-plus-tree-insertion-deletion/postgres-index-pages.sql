-- A real B+ tree: the primary-key index PostgreSQL builds for an orders table.
-- Run in a scratch database (psql -f postgres-index-pages.sql). Needs the pageinspect extension (superuser).
CREATE EXTENSION IF NOT EXISTS pageinspect;
DROP TABLE IF EXISTS orders;
CREATE TABLE orders (
  order_id  int PRIMARY KEY,
  customer  text NOT NULL,
  placed_on date NOT NULL,
  total     numeric(8,2) NOT NULL
);
INSERT INTO orders
SELECT g,
       (ARRAY['Maria Gonzalez','Wei Chen','Aisha Bello','Tom Becker','Priya Nair','Lena Novak'])[1 + g % 6],
       date '2026-01-01' + g % 365,
       round((5 + (g * 37 % 9500) / 100.0)::numeric, 2)
FROM generate_series(1, 100000) g;

-- What the table holds.
SELECT * FROM orders WHERE order_id <= 4;

-- PRIMARY KEY made an index on order_id: orders_pkey, a B+ tree.
SELECT indexname, indexdef FROM pg_indexes WHERE tablename = 'orders';

-- How tall is the tree? level = how many levels sit above the leaves.
SELECT level FROM bt_metap('orders_pkey');

-- The root page: one inner node pointing to every leaf.
SELECT type, live_items FROM bt_page_stats('orders_pkey', (SELECT root FROM bt_metap('orders_pkey')));

-- The first two leaves, and the link from each leaf to the next one.
SELECT blkno, type, live_items, btpo_next FROM bt_page_stats('orders_pkey', 1)
UNION ALL
SELECT blkno, type, live_items, btpo_next FROM bt_page_stats('orders_pkey', 2);

-- The keys themselves. An int4 key is stored as 4 little-endian bytes; this turns them back into numbers.
-- In a leaf that has a right neighbour, item 1 is the "high key": the first key that belongs to the next leaf.
CREATE OR REPLACE FUNCTION int_key(data text) RETURNS int LANGUAGE sql IMMUTABLE AS $$
  SELECT CASE WHEN data = '' THEN NULL ELSE
    get_byte(decode(replace(data, ' ', ''), 'hex'), 0)
    + get_byte(decode(replace(data, ' ', ''), 'hex'), 1) * 256
    + get_byte(decode(replace(data, ' ', ''), 'hex'), 2) * 65536 END $$;

-- The root's first separators (item 1 points to the first leaf and has no key).
SELECT itemoffset, int_key(data) AS separator
FROM bt_page_items('orders_pkey', (SELECT root FROM bt_metap('orders_pkey')))
WHERE itemoffset <= 4;

-- Leaf 1: its high key, then its smallest and largest order_id.
SELECT int_key(data) AS high_key FROM bt_page_items('orders_pkey', 1) WHERE itemoffset = 1;
SELECT min(int_key(data)) AS first_key, max(int_key(data)) AS last_key, count(*) AS keys
FROM bt_page_items('orders_pkey', 1) WHERE itemoffset > 1;

-- Empty leaf 2 completely, and leave leaf 1 with a single key (order_id 1).
DELETE FROM orders WHERE order_id BETWEEN 2 AND 733;
VACUUM (INDEX_CLEANUP ON) orders;

-- Leaf 1 is not merged with a neighbour; leaf 2 is deleted (type d) and leaf 1 now links past it.
SELECT blkno, type, live_items, btpo_next FROM bt_page_stats('orders_pkey', 1)
UNION ALL
SELECT blkno, type, live_items, btpo_next FROM bt_page_stats('orders_pkey', 2);
SELECT itemoffset, int_key(data) AS order_id FROM bt_page_items('orders_pkey', 1);
-- The root lost the separator for the deleted leaf: 367 now points to the leaf after it (block 4).
SELECT itemoffset, int_key(data) AS separator, ctid
FROM bt_page_items('orders_pkey', (SELECT root FROM bt_metap('orders_pkey')))
WHERE itemoffset <= 3;
