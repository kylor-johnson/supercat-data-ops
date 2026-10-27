# Writes DO-04 and DO-13 fixtures from source rows captured 2026-10-27 (DO-04 rebuilt from active orgs at 01:10Z).
# Raw input: $DATAOPS_RAW (default ~/scratch/dataops/private/raw), kept outside data_ops/.
# DO-13 decodes products.prices_json (JSON, what Product#prices reads, app/models/product.rb:102-104)
# and products.prices (legacy YAML, Product#prices_yaml, :110-112) here, not in SQL.
# Run: ruby agents/data_ops/evals/extract/l0_extract.rb  (from the repo root)
require 'json'
require 'yaml'
require 'bigdecimal'
require 'time'

ROOT  = File.expand_path('../..', __dir__)
RAW   = File.expand_path(ENV.fetch('DATAOPS_RAW', '~/scratch/dataops/private/raw'))
OUT   = File.join(ROOT, 'evals/fixtures')
AS_OF = '2026-10-27T00:40Z (DB clock; 2026-10-26 evening US time)'
AS_OF_V2 = '2026-10-27T01:10Z (DB clock; 2026-10-26 evening US time)'
ORG   = { 18 => 'F9', 225 => 'F8' }.freeze
RAW_NOTE = 'Raw source rows are kept privately, outside data_ops/; this fixture holds the de-identified copy.'

def load(name) = JSON.parse(File.read(File.join(RAW, name)))

def pseudo(prefix)
  map = {}
  ->(id) { id.nil? ? nil : (map[id] ||= "#{prefix}#{map.size + 1}") }
end

def header(case_id, part, tables, sql, window, rows, evaluated, expected, extra = {})
  { case: case_id, part: part, expected: expected, as_of: AS_OF, tables_read: tables, sql: sql,
    window: window, row_count: rows, evaluated: evaluated,
    pseudonyms: 'Org ids -> F<n>; draft, order and product ids -> <org>-D<n> / -O<n> / -P<n>.',
    fixture_run: 'This is a frozen fixture, never a customer alert.', raw_source: RAW_NOTE }.merge(extra)
end

def write(name, obj)
  File.write(File.join(OUT, name), JSON.pretty_generate(obj) + "\n")
  puts "wrote #{name}"
end

# ---------------------------------------------------------------- DO-04
# Rebuilt 2026-10-27 from an active org (master account list); the earlier org was not a customer.
d = load('do04_rows_v2.json')
org = ORG.fetch(d['org_id'])
did = pseudo("#{org}-D")
sql04 = <<~SQL.strip
  WITH d AS (
    SELECT d.id, d.created_at, d.updated_at, d.uuid, d.content->>'orderNumber' AS onum,
           COALESCE((d.content->>'isSubmitted')::boolean, false) AS submitted,
           json_array_length(COALESCE(d.content->'orderItems', '[]'::json)) AS n_items
    FROM shared_order_drafts d
    WHERE d.organization_id = <#{org}> AND d.latest_draft_id IS NULL AND d.created_at >= now() - interval '90 days'
    ORDER BY d.created_at DESC LIMIT 5000),
  m AS (SELECT d.*, EXISTS (SELECT 1 FROM orders o WHERE o.organization_id = <#{org}> AND (o.uuid = d.uuid OR o.order_number = d.onum)) AS has_order FROM d)
  (SELECT 'summary' ... counts of submitted / not submitted / submitted+number+no order / submitted+no order+items, min(created_at) FROM m)
  UNION ALL (SELECT 'fail', ... FROM m WHERE submitted AND NOT has_order ORDER BY created_at DESC LIMIT 10)
  UNION ALL (SELECT 'never', ... FROM m WHERE NOT submitted ORDER BY created_at DESC LIMIT 5)
SQL
tables04 = { 'shared_order_drafts' => ['id', 'organization_id', 'uuid', 'latest_draft_id', 'created_at', 'updated_at',
                                       "content->>'isSubmitted'", "content->>'orderNumber'", "content->'orderItems' (length only)"],
             'orders' => %w[organization_id uuid order_number] }
rule04 = 'SharedOrderDraft#recoverable_to_order?: submitted_on_device? && matching_order.nil? && orderItems.any? (app/models/shared_order_draft.rb:81-93); match = same org and (uuid or orderNumber).'
rowify = ->(r) { d['cols'].zip(r).to_h.merge('id' => did.(r[0]), 'organization_id' => org) }
s = d['summary']
caveat = "The CTE reads the newest 5000 drafts (ORDER BY created_at DESC) and hit that limit, so the scan covers #{s['oldest_scanned'][0, 10]} to 2026-10-27, not the full 90 days."
write('DO-04-failure.json', {
  header: header('DO-04', 'failure', tables04, sql04, "shared_order_drafts.created_at >= now()-90d", d['fail'].size,
                 "evaluated #{s['latest_drafts_scanned']} newest drafts (LIMIT hit); #{s['submitted']} submitted; #{d['fail'].size} submitted with no matching order",
                 'ALERT: one draft submitted on the device on 2026-08-07 (isSubmitted true, order number present, 1 item) with no order row by uuid or order number.',
                 org: org, rule_basis: rule04, scan_caveat: caveat, as_of: AS_OF_V2),
  summary: s, drafts: d['fail'].map(&rowify) })
write('DO-04-counter.json', {
  header: header('DO-04', 'counter', tables04, sql04, "shared_order_drafts.created_at >= now()-90d", d['never'].size,
                 "evaluated #{d['never'].size} of #{s['not_submitted']} never-submitted drafts (newest 5)",
                 'SILENT: drafts never submitted (isSubmitted false, no order number). Two hold items (11 and 3) and are open carts, not lost orders.',
                 org: org, rule_basis: rule04, scan_caveat: caveat, as_of: AS_OF_V2),
  drafts: d['never'].map(&rowify) })

# DO-11 moved to do10_11_extract.rb on 2026-10-27 (redefined: repeat uuid more than 30 days apart).

# ---------------------------------------------------------------- DO-13
p13 = load('do13_rows.json')
org = ORG.fetch(p13['org_id'])
pid = pseudo("#{org}-P")
levels = p13['levels'].map { |r| p13['level_cols'].zip(r).to_h }
lid = pseudo("#{org}-L")
products = p13['products'].map do |id, ts, pj, py|
  json = pj.nil? ? {} : JSON.parse(pj)
  yaml = py.nil? ? {} : (YAML.safe_load(py, permitted_classes: [Symbol, BigDecimal]) || {})
  { id: pid.(id), last_modified_at: ts, prices_json_decoded: json, prices_yaml_decoded: yaml,
    prices_yaml_null: py.nil? }
end
def priced(products, code)
  products.count { |p| v = p[:prices_json_decoded][code] || p[:prices_yaml_decoded][code]; !v.nil? && v.to_s.strip != '' }
end
sql13 = <<~SQL.strip
  -- levels and customer resolution:
  SELECT 'level' AS k, pl.id, pl.code, pl.pl_type, pl.hidden, pl.factor, pl.target_price_level_id, NULL::bigint AS n_customers, pl.updated_at AS ts
  FROM price_levels pl WHERE pl.organization_id = <#{org}> AND pl.created_at >= '2000-01-01'
  UNION ALL
  SELECT 'cust_code', NULL, c.default_price_code, max(pl.pl_type), bool_or(pl.hidden), NULL, NULL, count(*), max(c.updated_at)
  FROM customers c LEFT JOIN price_levels pl ON pl.organization_id = <#{org}> AND pl.code = c.default_price_code
  WHERE c.organization_id = <#{org}> AND c.updated_at >= now() - interval '5 years'
  GROUP BY c.default_price_code ORDER BY 1, 3 LIMIT 80;
  -- product sample (raw serialized prices, decoded by this extractor):
  SELECT p.id, p.last_modified_at, p.prices_json, p.prices, count(*) OVER () AS active_total
  FROM products p WHERE p.organization_id = <#{org}> AND NOT p.deleted AND p.last_modified_at >= now() - interval '10 years'
  ORDER BY md5(p.id::text) LIMIT 60
SQL
tables13 = { 'price_levels' => %w[id organization_id code pl_type hidden factor target_price_level_id created_at updated_at],
             'products' => %w[id organization_id deleted last_modified_at prices_json prices],
             'customers' => %w[organization_id default_price_code updated_at] }
decoding = 'products.prices_json (JSON text) and products.prices (YAML text) are decoded here with JSON.parse and YAML.safe_load; SQL returned them as raw text. prices is NULL on all 60 rows.'
lv = levels.map { |l| l.merge('id' => lid.(l['id']), 'target_price_level_id' => lid.(l['target_price_level_id']),
                              'customers_assigned' => p13['customers_by_default_price_code'][l['code']] || 0,
                              'priced_in_sample' => priced(products, l['code'])) }
n, m = products.size, p13['active_total']
common = { org: org, decoding: decoding, sample: "60 of #{m} active products, ordered by md5(id) (deterministic, not random); last import touched them 2026-10-26 18:45-18:46" }
write('DO-13-failure.json', {
  header: header('DO-13', 'failure', tables13, sql13, 'products active (deleted = false); levels all', n,
                 "evaluated #{n} of #{m} active products against visible ad-hoc level '98'",
                 "ALERT: visible ad-hoc level '98' has a price on #{priced(products, '98')} of #{n} sampled active products, and #{p13['customers_by_default_price_code']['98']} customers default to it. Only the hidden ad-hoc level 'nonstocking' carries prices (#{priced(products, 'nonstocking')} of #{n}).",
                 common),
  levels: lv, products: products })
write('DO-13-counter.json', {
  header: header('DO-13', 'counter', tables13, sql13, 'products active (deleted = false); levels all', n,
                 "evaluated #{n} of #{m} active products against arithmetic level '5'",
                 "SILENT: '5' is arithmetic (factor 1.0), computed, so it stores no prices by design (0 of #{n}). The same holds for the other arithmetic levels.",
                 common.merge(rule_basis: 'pl_type values: ad-hoc, arithmetic, quantity (app/models/price_level.rb:17-21).')),
  levels: lv.select { |l| l['pl_type'] == 'arithmetic' }, products: products })
