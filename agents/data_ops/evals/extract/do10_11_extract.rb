# Writes the DO-10 counter and both DO-11 fixtures from source rows captured 2026-10-27 01:37Z.
# DO-11 redefined: the signal is a uuid repeated more than 30 days after its earlier copy; minutes-apart repeats are normal revisions.
# Raw input: $DATAOPS_RAW (default ~/scratch/dataops/private/raw), kept outside data_ops/.
# Run: ruby agents/data_ops/evals/extract/do10_11_extract.rb  (from the repo root)
require 'json'
require 'time'

ROOT  = File.expand_path('../..', __dir__)
RAW   = File.expand_path(ENV.fetch('DATAOPS_RAW', '~/scratch/dataops/private/raw'))
OUT   = File.join(ROOT, 'evals/fixtures')
AS_OF = '2026-10-27T01:37Z (DB clock; 2026-10-26 evening US time)'
ORG   = { 18 => 'F9', 225 => 'F8', 88 => 'F12', 164 => 'F2', 248 => 'F4' }.freeze
BYPASS_ORG = 87
RAW_NOTE = 'Raw source rows are kept privately, outside data_ops/; this fixture holds the de-identified copy.'

def load(name) = JSON.parse(File.read(File.join(RAW, name)))

def pseudo(prefix)
  map = {}
  ->(id) { id.nil? ? nil : (map[id] ||= "#{prefix}#{map.size + 1}") }
end

def header(case_id, part, tables, sql, window, rows, evaluated, expected, pseudonyms, extra = {})
  { case: case_id, part: part, expected: expected, as_of: AS_OF, tables_read: tables, sql: sql,
    window: window, row_count: rows, evaluated: evaluated, pseudonyms: pseudonyms,
    fixture_run: 'This is a frozen fixture, never a customer alert.', raw_source: RAW_NOTE }.merge(extra)
end

def write(name, obj)
  File.write(File.join(OUT, name), JSON.pretty_generate(obj) + "\n")
  puts "wrote #{name}"
end

def minutes(later, earlier) = ((Time.parse(later + 'Z') - Time.parse(earlier + 'Z')) / 60).round(1)

v3 = load('do10_11_v3.json')
q  = v3['queries'].to_h { |x| [x['no'], x] }
PSEUDO_ORDERS = 'Org ids -> F<n>; order ids -> <org>-O<n>. order_number was read for its suffix only and uuid was compared only (hashed in the raw rows, never copied here).'

# ---------------------------------------------------------------- DO-11
basis11 = 'A -1/-2 suffix marks a resubmission (app/models/order.rb:797-816), and reps may resubmit a revised order under the same uuid. ' \
          'The server suppresses a repeat only when the earlier copy is more than 30 days old (app/services/orders/create.rb:89-104), and skips even that ' \
          'when the order_type differs, for users whose latest login is on iPad build 20260808 or newer, and for one bypass-listed org (create.rb:20-25,193-229). ' \
          'Signal = a uuid repeated more than 30 days after its earlier copy. Two copies both exported (is_exported) may be a duplicate at the ERP.'
tables11 = { 'orders' => ['id', 'organization_id', 'created_at', 'order_number(suffix only)', 'uuid(compared only)', 'to_export', 'is_exported',
                          'order_type', 'order_state', 'total(compared only)', 'customer_num(compared only)'] }

# Counter: the 10 minutes-apart pairs from the earlier F9 fixture, with both copies' export state read back.
old = load('do11_rows_v2.json')
org = ORG.fetch(old['org_id'])
oid = pseudo("#{org}-O")
pairs_src = old['fail'].map { |r| old['cols'].zip(r).to_h }
pairs_src.each { |h| oid.(h['id']); oid.(h['earlier_uuid_id']) } # keeps the O-numbers of the retired fixture
now = q[1]['cols'].then { |c| q[1]['rows'].to_h { |r| [r[0], c.zip(r).to_h] } }
copy = ->(id) { r = now.fetch(id); { id: oid.(id), created_at: r['created_at'], to_export: r['to_export'], is_exported: r['is_exported'], order_type: r['order_type'], order_state: r['order_state'] } }
pairs = pairs_src.map do |h|
  later, earlier = now.fetch(h['id']), now.fetch(h['earlier_uuid_id'])
  { later: copy.(h['id']).merge(suffix: h['suffix']), earlier: copy.(h['earlier_uuid_id']),
    same_uuid: later['uuid_md5'] == earlier['uuid_md5'], same_order_type: later['order_type'] == earlier['order_type'],
    gap_minutes: minutes(later['created_at'], earlier['created_at']),
    both_exported: later['is_exported'] && earlier['is_exported'] }
end
gaps = pairs.map { |p| p[:gap_minutes] }
f9_long = q[2]['rows'].find { |r| r[0] == old['org_id'] }
sql11c = <<~SQL.strip
  SELECT o.id, o.created_at, o.to_export, o.is_exported, o.order_type, o.order_state, substring(o.order_number from '-([0-9]+)$') AS suffix, md5(o.uuid) AS uuid_hash
  FROM orders o
  WHERE o.organization_id = <#{org}> AND o.created_at >= now() - interval '90 days'
    AND o.id IN (<the 18 order ids of the 10 pairs>)
  ORDER BY o.id LIMIT 20
SQL
write('DO-11-counter.json', {
  header: header('DO-11', 'counter', tables11, sql11c, 'orders.created_at >= now()-90d', pairs.size,
                 "evaluated #{pairs.size} pairs (#{now.size} orders), the newest of #{old['summary']['shared_uuid']} same-uuid repeats in 90 days; all are within minutes, none older than 30 days",
                 "SILENT: each of the #{pairs.size} later orders repeats the uuid of an earlier order placed #{gaps.min} to #{gaps.max} minutes before (two base orders each have both a -1 and a -2). " \
                 'A repeat inside 30 days is a normal revision that the server lets through by design. Neither copy of any pair was exported to an ERP ' \
                 "(is_exported false on all #{now.size}), so there is no ERP duplicate to report.",
                 PSEUDO_ORDERS,
                 org: org, rule_basis: basis11,
                 export_state: "is_exported and to_export are false on both copies of every pair; #{org} has no ERP export (see DO-10-failure).",
                 scope: "This fixture is the #{pairs.size} pairs only. Across 180 days #{org} also has #{f9_long[1]} orders repeating a uuid more than 30 days old (none exported); they are not part of this fixture."),
  summary: { pairs: pairs.size, gap_minutes_min: gaps.min, gap_minutes_max: gaps.max, older_than_30_days: 0,
             both_exported: pairs.count { |p| p[:both_exported] } },
  pairs: pairs })

# Failure: one discovery query over active orgs, then a one-org follow-up on the org with the most repeats.
disc = q[2]['rows'].map { |r| q[2]['cols'].zip(r).to_h }
fu = q[5]
org = ORG.fetch(88)
oid = pseudo("#{org}-O")
s = fu['summary']
rows = fu['rows'].map do |r|
  { id: oid.(r['id']), created_at: r['created_at'], suffix: r['suffix'], earlier_id: oid.(r['earlier_id']), earlier_created: r['earlier_created'],
    gap_days: r['gap_days'], to_export: r['to_export'], is_exported: r['is_exported'], earlier_to_export: r['earlier_to_export'],
    earlier_exported: r['earlier_exported'], both_exported: r['is_exported'] && r['earlier_exported'],
    same_order_type: r['same_type'], same_total: r['same_total'], same_customer: r['same_customer'],
    order_state: r['order_state'], earlier_state: r['earlier_state'] }
end
d88 = disc.find { |r| r['organization_id'] == 88 }
discovery = disc.map do |r|
  label = ORG[r['organization_id']] || (r['organization_id'] == BYPASS_ORG ? 'bypass-listed org' : 'other active org')
  { org: label, repeats: r['n'], both_exported: r['both_exported'], same_order_type: r['same_type'], min_gap_days: r['min_gap_days'], max_gap_days: r['max_gap_days'] }
end
active_list = '<94 active org ids: master account list + 1>'
sql11d = <<~SQL.strip
  WITH o AS (
    SELECT o.id, o.organization_id, o.uuid, o.created_at, o.is_exported, o.to_export, o.order_type
    FROM orders o
    WHERE o.organization_id IN (#{active_list})
      AND o.created_at >= now() - interval '180 days' AND COALESCE(o.uuid, '') <> ''),
  m AS (
    SELECT o.organization_id, o.id, o.created_at, o.is_exported, o.to_export, o.order_type,
           e.id AS earlier_id, e.created_at AS earlier_created, e.is_exported AS earlier_exported, e.order_type AS earlier_type
    FROM o
    JOIN LATERAL (SELECT y.id, y.created_at, y.is_exported, y.order_type FROM orders y
                  WHERE y.organization_id = o.organization_id AND y.uuid = o.uuid AND y.id <> o.id
                    AND y.created_at < o.created_at - interval '30 days' AND y.created_at >= now() - interval '3 years'
                  ORDER BY y.created_at LIMIT 1) e ON true)
  SELECT organization_id, count(*) AS n,
         count(*) FILTER (WHERE is_exported AND earlier_exported) AS both_exported,
         count(*) FILTER (WHERE order_type IS NOT DISTINCT FROM earlier_type) AS same_type,
         min(created_at) AS first_seen, max(created_at) AS last_seen,
         round(min(extract(epoch FROM created_at - earlier_created)/86400)::numeric,1) AS min_gap_days,
         round(max(extract(epoch FROM created_at - earlier_created)/86400)::numeric,1) AS max_gap_days,
         (array_agg(id ORDER BY created_at DESC))[1:3] AS sample_ids
  FROM m GROUP BY organization_id ORDER BY n DESC LIMIT 15
SQL
sql11f = <<~SQL.strip
  WITH o AS (
    SELECT o.id, o.uuid, o.created_at, o.order_number, o.is_exported, o.to_export, o.order_type, o.order_state, o.total, o.customer_num
    FROM orders o WHERE o.organization_id = <#{org}> AND o.created_at >= now() - interval '180 days' AND COALESCE(o.uuid,'') <> ''),
  m AS (
    SELECT o.id, o.created_at, substring(o.order_number from '-([0-9]+)$') AS suffix,
           e.id AS earlier_id, e.created_at AS earlier_created,
           round((extract(epoch FROM o.created_at - e.created_at)/86400)::numeric,1) AS gap_days,
           o.to_export, o.is_exported, e.to_export AS earlier_to_export, e.is_exported AS earlier_exported,
           (o.order_type IS NOT DISTINCT FROM e.order_type) AS same_type,
           (o.total IS NOT DISTINCT FROM e.total) AS same_total,
           (o.customer_num IS NOT DISTINCT FROM e.customer_num) AS same_customer,
           o.order_state, e.order_state AS earlier_state
    FROM o JOIN LATERAL (SELECT y.id, y.created_at, y.is_exported, y.to_export, y.order_type, y.order_state, y.total, y.customer_num FROM orders y
                  WHERE y.organization_id = <#{org}> AND y.uuid = o.uuid AND y.id <> o.id
                    AND y.created_at < o.created_at - interval '30 days' AND y.created_at >= now() - interval '3 years'
                  ORDER BY y.created_at LIMIT 1) e ON true),
  s AS (
    SELECT m.*, count(*) OVER () AS n_repeats,
      count(*) FILTER (WHERE is_exported AND earlier_exported) OVER () AS n_both_exported,
      count(*) FILTER (WHERE same_type) OVER () AS n_same_type,
      count(*) FILTER (WHERE same_type AND same_total AND same_customer) OVER () AS n_same_type_total_customer,
      count(*) FILTER (WHERE same_type AND same_total AND same_customer AND is_exported AND earlier_exported) OVER () AS n_same_all_both_exported,
      count(*) FILTER (WHERE suffix IS NULL) OVER () AS n_no_suffix,
      (SELECT count(*) FROM o) AS n_scanned
    FROM m)
  SELECT * FROM s ORDER BY (same_type AND same_total AND same_customer AND is_exported AND earlier_exported) DESC, created_at DESC LIMIT 10
SQL
type_changed = s['n_repeats'] - s['n_same_type']
write('DO-11-failure.json', {
  header: header('DO-11', 'failure', tables11, [sql11d, sql11f], 'later copy orders.created_at >= now()-180d; earlier copy >= now()-3y', rows.size,
                 "discovery: #{disc.size} active orgs returned (LIMIT 15 hit). Follow-up on #{org}: #{s['n_scanned']} orders with a uuid in 180 days, all scanned; " \
                 "#{s['n_repeats']} repeat a uuid more than 30 days old; the #{rows.size} newest of the #{s['n_same_all_both_exported']} identical, both-exported repeats kept",
                 "ALERT: #{s['n_repeats']} orders in 180 days repeat the uuid of an earlier order of the same org created #{d88['min_gap_days']} to #{d88['max_gap_days']} days before. " \
                 "#{s['n_both_exported']} of them have both copies exported to the ERP, so the ERP may hold duplicates. #{s['n_same_all_both_exported']} also match the earlier copy " \
                 "on order type, total and customer number; those are the strongest duplicate candidates and all #{rows.size} kept rows are among them " \
                 "(gaps #{rows.map { |r| r[:gap_days] }.min} to #{rows.map { |r| r[:gap_days] }.max} days; one earlier order is repeated twice, as -1 and -2). " \
                 "#{type_changed} repeats change order_type (for example quote to order), which the server treats as legitimate.",
                 PSEUDO_ORDERS,
                 org: org, rule_basis: basis11,
                 export_state: "#{s['n_both_exported']} of #{s['n_repeats']} repeats: both copies is_exported true. Every kept row: to_export and is_exported true on both copies.",
                 discovery: discovery,
                 open_question: 'Line items were not compared, and the submitting user\'s iPad build was not read, so this data does not show whether a repeat was a deliberate re-order the server allowed or a replay. ' \
                                "#{org} is not on the server's bypass list. The bypass-listed org also appears in discovery (its repeats are allowed by design)."),
  summary: { orders_scanned: s['n_scanned'], repeats_over_30d: s['n_repeats'], both_exported: s['n_both_exported'], same_order_type: s['n_same_type'],
             same_type_total_customer: s['n_same_type_total_customer'], same_all_and_both_exported: s['n_same_all_both_exported'],
             without_suffix: s['n_no_suffix'], min_gap_days: d88['min_gap_days'], max_gap_days: d88['max_gap_days'] },
  orders: rows })

# ---------------------------------------------------------------- DO-10 counter
d = q[3]['row']
org = ORG.fetch(d['id'])
sql10 = <<~SQL.strip
  SELECT g.id, g.send_order_email_on_submit, (COALESCE(trim(g.order_email_recipient),'') <> '') AS org_recipient_set,
    (COALESCE(trim(g.backup_order_email_recipient),'') <> '') AS backup_set, g.export_type,
    (SELECT json_agg(json_build_object('ms', ms.id, 'flag_order_recipient', ms.properties->'flags'->'send_confirmation_email_to_order_email_recipient', 'flag_send_conf', ms.properties->'flags'->'send_order_confirmation_emails', 'online_ordering', ms.enable_online_ordering)) FROM mobile_sites ms WHERE ms.organization_id = <#{org}>) AS sites,
    (SELECT count(*) FROM user_types u WHERE u.organization_id = <#{org}>) AS user_groups,
    (SELECT count(*) FROM user_types u WHERE u.organization_id = <#{org}> AND COALESCE(trim(u.order_email_recipient),'') <> '') AS groups_with_recipient,
    (SELECT count(*) FROM orders o WHERE o.organization_id = <#{org}> AND o.is_submitted AND o.submit_date >= now() - interval '180 days') AS orders_180d,
    (SELECT count(*) FROM orders o WHERE o.organization_id = <#{org}> AND o.is_submitted AND o.submit_date >= now() - interval '180 days' AND o.order_source <> 'ipad') AS web_orders_180d,
    (SELECT max(o.submit_date) FROM orders o WHERE o.organization_id = <#{org}> AND o.is_submitted AND o.submit_date >= now() - interval '180 days') AS last_submit,
    now() AS db_now
  FROM organizations g WHERE g.id = <#{org}> LIMIT 1
SQL
tables10 = { 'organizations' => %w[id send_order_email_on_submit order_email_recipient(blank?) backup_order_email_recipient(blank?) export_type],
             'mobile_sites' => ["id", "organization_id", "enable_online_ordering", "properties->'flags'->'send_confirmation_email_to_order_email_recipient'", "properties->'flags'->'send_order_confirmation_emails'"],
             'user_types' => %w[organization_id order_email_recipient(blank?)],
             'orders' => %w[organization_id is_submitted submit_date order_source] }
basis10 = 'Device: organizations.send_order_email_on_submit. Web: mobile_sites flag send_confirmation_email_to_order_email_recipient, falling back to send_order_confirmation_emails, default false (app/models/mobile_site.rb:15,171-179,244-246). There is no mobile_sites.flags column; flags live in properties. Recipient = user group (user_types) first, else organization (app/models/order_builder.rb:186-192).'
site = d['sites'].each_with_index.map { |x, i| x.merge('ms' => "#{org}-M#{i + 1}") }
write('DO-10-counter.json', {
  header: header('DO-10', 'counter', tables10, sql10, 'orders.submit_date >= now()-180d', 1,
                 'one active org read in detail (one-org query)',
                 "SILENT: order email is on (device setting and the web flags) and a recipient is set at org level, with a backup recipient too. None of the #{d['user_groups']} user groups " \
                 "sets its own recipient, so every order falls back to the org recipient. #{d['orders_180d']} orders were submitted in 180 days (#{d['web_orders_180d']} from the web, last 2026-10-26). Nothing to report.",
                 'Org ids -> F<n>; mobile site ids -> <org>-M<n>. Recipient columns were read as present/blank booleans only; no address was selected.',
                 org: org, rule_basis: basis10),
  org: { id: org, export_type: d['export_type'], push: false, send_order_email_on_submit: d['send_order_email_on_submit'],
         org_recipient_set: d['org_recipient_set'], backup_recipient_set: d['backup_set'],
         user_groups: d['user_groups'], user_groups_with_recipient: d['groups_with_recipient'],
         orders_180d: d['orders_180d'], web_orders_180d: d['web_orders_180d'], last_submit: d['last_submit'] },
  mobile_sites: site })
