-- 01_clean.sql: section 3 of ANALYSIS_PLAN.md. Inputs (loaded by 01_build.py):
--   lines_raw(line_no, order_id, date, status, fulfilment, category, qty, amount, ship_state, ship_postal_code, b2b)
--   pin_dir_raw (pincode.csv, every column as text)
-- Every rule logs the rows it touches in dq_log.

DROP TABLE IF EXISTS dq_log;
CREATE TABLE dq_log (rule TEXT, rows INTEGER);
INSERT INTO dq_log SELECT 'raw order lines', COUNT(*) FROM lines_raw;

-- ---------- pincode directory -> one (StateName, District) pair per pincode (rule 3) ----------
DROP TABLE IF EXISTS pin_dir;
CREATE TABLE pin_dir AS SELECT DISTINCT * FROM pin_dir_raw;
INSERT INTO dq_log SELECT 'directory: exact-duplicate rows dropped',
  (SELECT COUNT(*) FROM pin_dir_raw) - (SELECT COUNT(*) FROM pin_dir);

DROP TABLE IF EXISTS pin_pairs;
CREATE TABLE pin_pairs AS
SELECT TRIM(Pincode) AS pin, TRIM(StateName) AS state, TRIM(District) AS district, COUNT(*) AS offices
FROM pin_dir GROUP BY 1, 2, 3;

DROP TABLE IF EXISTS pin_map;
CREATE TABLE pin_map AS
SELECT pin, state, district FROM (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY pin ORDER BY offices DESC, district, state) AS rk
  FROM pin_pairs) WHERE rk = 1;

INSERT INTO dq_log SELECT 'directory: pincodes mapping to 2+ districts',
  COUNT(*) FROM (SELECT pin FROM pin_pairs GROUP BY pin HAVING COUNT(*) > 1);
INSERT INTO dq_log SELECT 'directory: pincodes mapping to 2+ states',
  COUNT(*) FROM (SELECT pin FROM pin_pairs GROUP BY pin HAVING COUNT(DISTINCT state) > 1);
INSERT INTO dq_log SELECT 'directory: pincodes whose top district is tied (alphabetical rule applied)',
  COUNT(*) FROM (SELECT pin FROM pin_pairs p
                 WHERE offices = (SELECT MAX(offices) FROM pin_pairs q WHERE q.pin = p.pin)
                 GROUP BY pin HAVING COUNT(*) > 1);

-- ---------- merchant lines (rule 1), pincode normalisation (rule 3), outcome classes (section 3) ----------
DROP TABLE IF EXISTS lines;
CREATE TABLE lines AS
SELECT l.*,
  CASE WHEN CAST(ship_postal_code AS INTEGER) BETWEEN 100000 AND 999999
        AND CAST(ship_postal_code AS REAL) = CAST(ship_postal_code AS INTEGER)
       THEN printf('%06d', CAST(ship_postal_code AS INTEGER)) END AS pin,
  CASE status
    WHEN 'Shipped - Returned to Seller' THEN 'rto'
    WHEN 'Shipped - Returning to Seller' THEN 'rto'
    WHEN 'Shipped - Rejected by Buyer' THEN 'rto'
    WHEN 'Shipped - Delivered to Buyer' THEN 'delivered'
    WHEN 'Cancelled' THEN 'cancelled'
    WHEN 'Pending' THEN 'open'
    WHEN 'Pending - Waiting for Pick Up' THEN 'open'
    WHEN 'Shipping' THEN 'open'
    WHEN 'Shipped - Picked Up' THEN 'open'
    WHEN 'Shipped - Out for Delivery' THEN 'open'
    WHEN 'Shipped - Lost in Transit' THEN 'courier_loss'
    WHEN 'Shipped - Damaged' THEN 'courier_loss'
  END AS outcome
FROM lines_raw l WHERE fulfilment = 'Merchant';
INSERT INTO dq_log SELECT 'merchant (Easy Ship) lines kept', COUNT(*) FROM lines;
INSERT INTO dq_log SELECT 'merchant lines with an unknown status string (must be 0)', COUNT(*) FROM lines WHERE outcome IS NULL;
INSERT INTO dq_log SELECT 'merchant lines with a missing or invalid pincode (pin = NULL)', COUNT(*) FROM lines WHERE pin IS NULL;

-- ---------- order level (unit of analysis, section 2) ----------
-- Category: the highest-value line with Qty >= 1 (missing Amount = 0; ties: first line in file order) (rule 6).
DROP TABLE IF EXISTS order_cat;
CREATE TABLE order_cat AS
SELECT order_id,
  CASE WHEN category IN ('Set', 'kurta', 'Western Dress', 'Top') THEN category ELSE 'Other' END AS category
FROM (SELECT order_id, category,
             ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY COALESCE(amount, 0) DESC, line_no) AS rk
      FROM lines WHERE qty >= 1) WHERE rk = 1;

DROP TABLE IF EXISTS orders;
CREATE TABLE orders AS
WITH o AS (
  SELECT order_id, MIN(date) AS date, MIN(outcome) AS outcome, MIN(status) AS status,
         MAX(pin) AS pin, MAX(ship_state) AS ship_state, MAX(b2b) AS b2b,
         SUM(CASE WHEN qty >= 1 THEN amount END) AS value,                  -- rule 5 (Qty = 0 lines dropped)
         SUM(CASE WHEN qty >= 1 AND amount IS NULL THEN 1 ELSE 0 END) AS missing_amount_lines,
         SUM(CASE WHEN qty = 0 THEN 1 ELSE 0 END) AS qty0_lines,
         COUNT(DISTINCT CASE WHEN qty >= 1 THEN category END) AS n_categories,
         COUNT(*) AS n_lines
  FROM lines GROUP BY order_id)
SELECT o.*, c.category, m.state AS dir_state, m.district AS dir_district,
  -- rule 4: ship-state fallback, only when the pincode has no directory match
  CASE
    WHEN m.state IS NOT NULL THEN m.state
    WHEN o.ship_state IS NULL OR TRIM(o.ship_state) = '' THEN 'UNKNOWN'
    ELSE CASE UPPER(TRIM(o.ship_state))
      WHEN 'NEW DELHI' THEN 'DELHI'
      WHEN 'ORISSA' THEN 'ODISHA'
      WHEN 'RJ' THEN 'RAJASTHAN'
      WHEN 'PUNJAB/MOHALI/ZIRAKPUR' THEN 'PUNJAB'
      WHEN 'JAMMU & KASHMIR' THEN 'JAMMU AND KASHMIR'
      WHEN 'ANDAMAN & NICOBAR' THEN 'ANDAMAN AND NICOBAR ISLANDS'
      WHEN 'DADRA AND NAGAR' THEN 'THE DADRA AND NAGAR HAVELI AND DAMAN AND DIU'
      ELSE UPPER(TRIM(o.ship_state)) END
  END AS state,
  m.district AS district,
  CASE WHEN o.outcome IN ('rto', 'delivered') THEN 1 ELSE 0 END AS resolved,
  CASE WHEN o.outcome = 'rto' THEN 1 ELSE 0 END AS rto,
  CASE WHEN o.status = 'Shipped - Returning to Seller' THEN 1 ELSE 0 END AS returning_to_seller,
  CASE WHEN o.date <= '2022-05-31' THEN 1 ELSE 0 END AS in_window,
  CASE WHEN o.date <= '2022-04-30' THEN 'apr' WHEN o.date <= '2022-05-31' THEN 'may' ELSE 'jun' END AS period
FROM o
LEFT JOIN order_cat c USING (order_id)
LEFT JOIN pin_map m ON m.pin = o.pin;

-- ---------- logged counts for the in-scope resolved orders ----------
INSERT INTO dq_log SELECT 'merchant orders', COUNT(*) FROM orders;
INSERT INTO dq_log SELECT 'merchant orders dated after 2022-05-31 (June: sensitivity check 1 only)', COUNT(*) FROM orders WHERE in_window = 0;
INSERT INTO dq_log SELECT 'resolved orders in scope (31 Mar - 31 May)', COUNT(*) FROM orders WHERE in_window = 1 AND resolved = 1;
INSERT INTO dq_log SELECT 'in-scope orders not yet final (Pending / Picked Up / Out for Delivery / Shipping)', COUNT(*) FROM orders WHERE in_window = 1 AND outcome = 'open';
INSERT INTO dq_log SELECT 'in-scope courier losses (Lost in Transit / Damaged), excluded', COUNT(*) FROM orders WHERE in_window = 1 AND outcome = 'courier_loss';
INSERT INTO dq_log SELECT 'rule 2: Qty = 0 lines inside resolved in-scope orders, dropped for value and category', COALESCE(SUM(qty0_lines), 0) FROM orders WHERE in_window = 1 AND resolved = 1;
INSERT INTO dq_log SELECT 'rule 3: resolved in-scope orders with no directory match', COUNT(*) FROM orders WHERE in_window = 1 AND resolved = 1 AND dir_state IS NULL;
INSERT INTO dq_log SELECT 'rule 3: resolved in-scope orders on a pincode mapping to 2+ districts', COUNT(*) FROM orders
  WHERE in_window = 1 AND resolved = 1 AND pin IN (SELECT pin FROM pin_pairs GROUP BY pin HAVING COUNT(*) > 1);
INSERT INTO dq_log SELECT 'rule 4: resolved in-scope orders using the ship-state fallback', COUNT(*) FROM orders WHERE in_window = 1 AND resolved = 1 AND dir_state IS NULL AND state <> 'UNKNOWN';
INSERT INTO dq_log SELECT 'rule 4: resolved in-scope orders with state UNKNOWN', COUNT(*) FROM orders WHERE in_window = 1 AND resolved = 1 AND state = 'UNKNOWN';
INSERT INTO dq_log SELECT 'rule 5: resolved in-scope orders with value 0', COUNT(*) FROM orders WHERE in_window = 1 AND resolved = 1 AND value = 0;
INSERT INTO dq_log SELECT 'rule 5: resolved in-scope orders with a missing Amount on a Qty >= 1 line', COUNT(*) FROM orders WHERE in_window = 1 AND resolved = 1 AND missing_amount_lines > 0;
INSERT INTO dq_log SELECT 'rule 6: resolved in-scope multi-category orders', COUNT(*) FROM orders WHERE in_window = 1 AND resolved = 1 AND n_categories > 1;
