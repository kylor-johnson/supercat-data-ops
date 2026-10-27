# Writes the DO-10 failure and the DO-12-not-live fixture from source rows captured 2026-10-27.
# Raw input: $DATAOPS_RAW (default ~/scratch/dataops/private/raw), kept outside data_ops/.
# Run: ruby agents/data_ops/evals/extract/do10_12_extract.rb  (from the repo root)
require 'json'

ROOT  = File.expand_path('../..', __dir__)
RAW   = File.expand_path(ENV.fetch('DATAOPS_RAW', '~/scratch/dataops/private/raw'))
OUT   = File.join(ROOT, 'evals/fixtures')
AS_OF = '2026-10-27T01:00Z (DB clock; 2026-10-26 evening US time)'
ORG   = { 18 => 'F9', 299 => 'F11' }.freeze
EXCL  = '(5,6,13,43,81,82,85,101,106,129,143,145,154,172,173,174,178,179,180,183,251,254,267,270,271,280,281)'
RAW_NOTE = 'Raw source rows are kept privately, outside data_ops/; this fixture holds the de-identified copy.'

def header(case_id, part, tables, sql, window, rows, evaluated, expected, extra = {})
  { case: case_id, part: part, expected: expected, as_of: AS_OF, tables_read: tables, sql: sql,
    window: window, row_count: rows, evaluated: evaluated,
    pseudonyms: 'Org ids -> F<n>; price-level ids -> <org>-L<n>, mobile site ids -> <org>-M<n>. Recipient columns were read as present/blank booleans only; no address was selected.',
    fixture_run: 'This is a frozen fixture, never a customer alert.', raw_source: RAW_NOTE }.merge(extra)
end

def write(name, obj)
  File.write(File.join(OUT, name), JSON.pretty_generate(obj) + "\n")
  puts "wrote #{name}"
end

r = JSON.parse(File.read(File.join(RAW, 'do10_12_rows.json')))
v2 = JSON.parse(File.read(File.join(RAW, 'do12_v2.json')))

# ---------------------------------------------------------------- DO-10
sql10_discovery = <<~SQL.strip
  WITH o AS (
    SELECT g.id,
      (g.send_order_email_on_submit IS TRUE
       OR EXISTS (SELECT 1 FROM mobile_sites ms WHERE ms.organization_id = g.id AND COALESCE((ms.properties->'flags'->>'send_confirmation_email_to_order_email_recipient')::boolean, (ms.properties->'flags'->>'send_order_confirmation_emails')::boolean, false))) AS email_on,
      (COALESCE(trim(g.order_email_recipient), '') = '') AS org_blank,
      NOT EXISTS (SELECT 1 FROM user_types u WHERE u.organization_id = g.id AND COALESCE(trim(u.order_email_recipient), '') <> '') AS groups_blank,
      EXISTS (SELECT 1 FROM orders x WHERE x.organization_id = g.id AND x.is_submitted AND x.submit_date >= now() - interval '180 days') AS has_orders
    FROM organizations g
    WHERE g.sandbox_of_id IS NULL AND g.id NOT IN #{EXCL})
  (SELECT 'failure' AS kind, id FROM o WHERE email_on AND org_blank AND groups_blank AND has_orders ORDER BY id LIMIT 3)
  UNION ALL
  (SELECT 'counter_email_off', id FROM o WHERE NOT email_on AND has_orders ORDER BY id LIMIT 2)
  LIMIT 5
SQL
sql10_detail = <<~SQL.strip
  SELECT g.send_order_email_on_submit, (COALESCE(trim(g.order_email_recipient),'') <> '') AS org_recipient_set,
    (COALESCE(trim(g.backup_order_email_recipient),'') <> '') AS backup_set, g.export_type,
    (SELECT json_agg(json_build_object('ms', ms.id, 'flag_order_recipient', ms.properties->'flags'->'send_confirmation_email_to_order_email_recipient', 'flag_send_conf', ms.properties->'flags'->'send_order_confirmation_emails', 'online_ordering', ms.enable_online_ordering)) FROM mobile_sites ms WHERE ms.organization_id = <F9>) AS sites,
    (SELECT count(*) FROM user_types u WHERE u.organization_id = <F9>) AS user_groups,
    (SELECT count(*) FROM user_types u WHERE u.organization_id = <F9> AND COALESCE(trim(u.order_email_recipient),'') <> '') AS groups_with_recipient,
    (SELECT count(*) FROM orders o WHERE o.organization_id = <F9> AND o.is_submitted AND o.submit_date >= now() - interval '180 days') AS orders_180d,
    (SELECT count(*) FROM orders o WHERE o.organization_id = <F9> AND o.is_submitted AND o.submit_date >= now() - interval '180 days' AND o.order_source <> 'ipad') AS web_orders_180d,
    (SELECT max(o.submit_date) FROM orders o WHERE o.organization_id = <F9> AND o.is_submitted AND o.submit_date >= now() - interval '180 days') AS last_submit
  FROM organizations g WHERE g.id = <F9> LIMIT 1
SQL
tables10 = { 'organizations' => %w[id sandbox_of_id send_order_email_on_submit order_email_recipient(blank?) backup_order_email_recipient(blank?) export_type],
             'mobile_sites' => ["id", "organization_id", "enable_online_ordering", "properties->'flags'->'send_confirmation_email_to_order_email_recipient'", "properties->'flags'->'send_order_confirmation_emails'"],
             'user_types' => %w[organization_id order_email_recipient(blank?)],
             'orders' => %w[organization_id is_submitted submit_date order_source] }
basis10 = 'Device: organizations.send_order_email_on_submit. Web: mobile_sites flag send_confirmation_email_to_order_email_recipient, falling back to send_order_confirmation_emails, default false (app/models/mobile_site.rb:15,171-179,244-246). There is no mobile_sites.flags column; flags live in properties. Recipient = user group (user_types) first, else organization (app/models/order_builder.rb:186-192).'
found = r['do10_discovery'].count { |k, _| k == 'failure' }
d = r['do10_detail']
org = ORG.fetch(d['org_id'])
site = d['sites'].each_with_index.map { |s, i| s.merge('ms' => "#{org}-M#{i + 1}") }
write('DO-10-failure.json', {
  header: header('DO-10', 'failure', tables10, [sql10_discovery, sql10_detail], 'orders.submit_date >= now()-180d', 1,
                 "discovery returned #{found} failure orgs (LIMIT 3 of the failure branch hit); evaluated 1 in detail",
                 "ALERT: order email is on through the device setting, but there is no recipient at org, backup or any of #{d['user_groups']} user groups, and #{d['orders_180d']} orders were submitted in 180 days (last 2026-10-26). The org has no ERP export, so email is its only landing path. The web flag is false, so the alert comes from the device setting.",
                 org: org, rule_basis: basis10),
  org: { id: org, export_type: d['export_type'], push: false, send_order_email_on_submit: d['send_order_email_on_submit'],
         org_recipient_set: d['org_recipient_set'], backup_recipient_set: d['backup_set'],
         user_groups: d['user_groups'], user_groups_with_recipient: d['groups_with_recipient'],
         orders_180d: d['orders_180d'], web_orders_180d: d['web_orders_180d'], last_submit: d['last_submit'] },
  mobile_sites: site })
# DO-10 counter: the email-off orgs from discovery are not active customers (master account list, 2026-10-27).
# Three active orgs read one at a time all had email on, so no counter fixture is written (README: NOT FOUND).

# ---------------------------------------------------------------- DO-12
p = r['do12_detail']
org = ORG.fetch(p['org_id'])
lmap = {}
levels = p['levels'].map { |id, code, t, h, ca, ua| { id: (lmap[id] ||= "#{org}-L#{lmap.size + 1}"), code: code, pl_type: t, hidden: h, created_at: ca, updated_at: ua } }
codes = p['codes'].map { |c, n, first, last, res| { default_price_code: c, customers: n, first_created: first, last_updated: last, resolves: res } }
sql12 = [<<~SQL.strip, <<~SQL2.strip]
  SELECT c.organization_id AS id, count(*) AS n_customers
  FROM customers c JOIN organizations g ON g.id = c.organization_id
  WHERE g.sandbox_of_id IS NULL AND g.id NOT IN #{EXCL}
    AND c.updated_at >= now() - interval '3 years' AND COALESCE(trim(c.default_price_code), '') <> ''
    AND NOT EXISTS (SELECT 1 FROM price_levels pl WHERE pl.organization_id = c.organization_id AND pl.code = c.default_price_code)
  GROUP BY c.organization_id ORDER BY 2 DESC LIMIT 5
SQL
  SELECT 'levels' AS k, (SELECT json_agg(json_build_object('id', pl.id, 'code', pl.code, 'pl_type', pl.pl_type, 'hidden', pl.hidden, 'created_at', pl.created_at, 'updated_at', pl.updated_at) ORDER BY pl.code) FROM price_levels pl WHERE pl.organization_id = <F11> AND pl.created_at >= '2000-01-01') AS v
  UNION ALL
  SELECT 'codes', (SELECT json_agg(t ORDER BY t.n DESC) FROM (
     SELECT c.default_price_code AS code, count(*) AS n, min(c.created_at) AS first_created, max(c.updated_at) AS last_updated,
            bool_or(pl.id IS NOT NULL) AS resolves, bool_or(pl.hidden) AS hidden_level
     FROM customers c LEFT JOIN price_levels pl ON pl.organization_id = <F11> AND pl.code = c.default_price_code
     WHERE c.organization_id = <F11> AND c.updated_at >= now() - interval '3 years'
     GROUP BY c.default_price_code ORDER BY count(*) DESC LIMIT 25) t)
  UNION ALL
  SELECT 'totals', (SELECT json_build_object('customers', count(*), 'max_updated', max(updated_at)) FROM customers WHERE organization_id = <F11> AND updated_at >= now() - interval '3 years')
  LIMIT 5
SQL2
unresolved = codes.reject { |c| c[:resolves] }.sum { |c| c[:customers] }
live = v2['do12_299_orders']
sql12 << <<~SQL3.strip
  SELECT count(*) AS orders_ever, count(*) FILTER (WHERE is_submitted) AS submitted_ever, min(created_at), max(created_at),
    (SELECT count(*) FROM shared_order_drafts d WHERE d.organization_id = <F11> AND d.created_at >= '2000-01-01') AS drafts_ever
  FROM orders WHERE organization_id = <F11> AND created_at >= '2000-01-01' LIMIT 1
SQL3
write('DO-12-not-live.json', {
  header: header('DO-12', 'not-live',
                 { 'customers' => %w[organization_id default_price_code created_at updated_at], 'price_levels' => %w[id organization_id code pl_type hidden created_at updated_at],
                   'organizations' => %w[id sandbox_of_id], 'orders' => %w[organization_id is_submitted created_at], 'shared_order_drafts' => %w[organization_id created_at] },
                 sql12, 'customers.updated_at >= now()-3y; orders and drafts all time', codes.size,
                 "evaluated #{p['customers_total']} of #{p['customers_total']} customers; #{unresolved} carry a code that matches no price level; #{live['orders_ever']} orders and #{live['drafts_ever']} drafts ever",
                 "NOT CHECKED: the org has never taken an order (#{live['orders_ever']} orders, #{live['drafts_ever']} drafts ever) and is not an active customer, so no order has used these codes. The data does show every customer (#{unresolved}) on a numeric code (0, 4, 1, 2) while the #{levels.size} levels use word codes (contract, mid, msrp, netprice, ret); that belongs in onboarding, not in a live alert.",
                 org: ORG.fetch(p['org_id']), discovery: "found by the 2026-10-27 00:22Z fleet discovery query (2 orgs, neither active); the 01:11Z re-run over active orgs only returned 0 rows",
                 deleted_caveat: 'customers has no deleted column (db/structure.sql), so every row is treated as live.',
                 not_live_basis: 'Not on the master account list (ttfv/active_orgs.csv, supercat-4.0 main @6945cce); zero orders and drafts ever (query run 2026-10-27 01:11Z).'),
  levels: levels, customer_codes: codes, orders: { orders_ever: live['orders_ever'], submitted_ever: live['submitted_ever'], drafts_ever: live['drafts_ever'] } })
