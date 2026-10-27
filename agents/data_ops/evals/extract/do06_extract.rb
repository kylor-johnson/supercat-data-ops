# Decodes import_events.data (Rails `serialize :data`, YAML with Ruby symbols)
# for DO-06 and writes the failure and counter fixtures.
# Raw input: $DATAOPS_RAW/do06 (default ~/scratch/dataops/private/raw), kept outside data_ops/.
# Run: ruby agents/data_ops/evals/extract/do06_extract.rb  (from the repo root)
require 'yaml'
require 'json'

ROOT = File.expand_path('../..', __dir__)
RAW_ROOT = File.expand_path(ENV.fetch('DATAOPS_RAW', '~/scratch/dataops/private/raw'))
RAW  = File.join(RAW_ROOT, 'do06')
RAW_C = File.join(RAW_ROOT, 'do06_counter_v2') # counter rebuilt 2026-10-27 from an active org; raw files named by real event id
AS_OF_C = '2026-10-27T01:10Z (DB now(); 2026-10-26 evening US time)'
OUT  = File.join(ROOT, 'evals/fixtures')
AS_OF = '2026-10-27T00:22Z (DB now(); 2026-10-26 evening US time)'

SQL_FIND = <<~SQL.strip
  SELECT ie.id, ie.organization_id, ie.created_at, length(ie.data) AS len,
    substring(ie.data from '- - ([A-Za-z ]+)\\n  - (?:(?!\\n- - )[\\s\\S])*?:fatal') AS label
  FROM import_events ie
  WHERE ie.organization_id IN (<candidate org ids>) AND ie.created_at BETWEEN now() - interval '21 days' AND now() - interval '24 hours'
    AND position(':fatal' in ie.data) > 0
  ORDER BY ie.organization_id, ie.created_at LIMIT 40
SQL

SQL_FAILURE = <<~SQL.strip
  SELECT ie.id, ie.created_at, length(ie.data) AS len, CASE WHEN length(ie.data) <= 800 THEN ie.data ELSE left(ie.data, 200) END AS d
  FROM import_events ie WHERE ie.organization_id = <F5> AND ie.created_at BETWEEN '2026-10-04' AND '2026-10-12' AND position('Sales Data' in ie.data) > 0
  ORDER BY ie.created_at LIMIT 20;
  -- then, for the two rows over 800 bytes:
  SELECT 'raw' AS k, id, created_at, data FROM import_events WHERE organization_id=<F5> AND id IN (<E7>, <E8>) AND created_at BETWEEN '2026-10-10' AND '2026-10-12'
SQL

SQL_COUNTER = <<~SQL.strip
  WITH f AS (SELECT ie.id, ie.created_at FROM import_events ie
    WHERE ie.organization_id = <F9> AND ie.created_at >= now() - interval '60 days' AND position(':fatal' in ie.data) > 0
    ORDER BY ie.created_at DESC LIMIT 5)
  SELECT ie.id, ie.created_at, (ie.id IN (SELECT id FROM f)) AS is_fatal_seed, length(ie.data) AS len,
    CASE WHEN length(ie.data) <= 1500 THEN ie.data ELSE left(ie.data, 300) END AS d
  FROM import_events ie
  WHERE ie.organization_id = <F9> AND ie.created_at >= now() - interval '61 days'
    AND EXISTS (SELECT 1 FROM f WHERE ie.created_at BETWEEN f.created_at - interval '5 minutes' AND f.created_at + interval '26 hours')
  ORDER BY ie.created_at LIMIT 30
SQL

def decode(id, created_at, src_len, dir = RAW, src_id = id)
  text = File.read(File.join(dir, "#{src_id}.yml"))
  data = YAML.safe_load(text, permitted_classes: [Symbol])
  sections = data.map do |label, messages|
    sev = Hash.new(0)
    messages.each { |type, _| sev[type.to_s] += 1 }
    {
      file_type: label,
      fatal: sev['fatal'], error: sev['error'], warning: sev['warning'], information: sev['information'],
      rejected_whole: sev['fatal'] > 0,
      clean: sev['fatal'].zero? && sev['error'].zero?,
      fatal_messages: messages.select { |t, _| t == :fatal }.map { |_, m| m.strip }
    }
  end
  { event: id, created_at: created_at, source_bytes: src_len, input_bytes: text.bytesize,
    input_complete: text.bytesize == src_len, sections: sections }
end

def header(case_id, part, sql, window, rows, evaluated, expected, extra = {})
  {
    case: case_id, part: part, expected: expected, as_of: AS_OF,
    tables_read: { 'import_events' => %w[id organization_id created_at data] },
    decoding: 'import_events.data is a Rails serialized column (YAML with Ruby symbols). This extractor decodes it with Ruby Psych YAML.safe_load(permitted_classes: [Symbol]), the same loader Rails uses; it does not regex-parse the text.',
    sql: sql, window: window, row_count: rows, evaluated: evaluated,
    pseudonyms: 'Org ids -> F<n>, import_event ids -> E<n>. Codes in messages are item/customer codes, kept.',
    fixture_run: 'This is a frozen fixture, never a customer alert.',
    raw_source: 'Raw import_events.data is kept privately, outside data_ops/ ($DATAOPS_RAW/do06); this fixture holds the decoded copy.'
  }.merge(extra)
end

m = JSON.parse(File.read(File.join(RAW, 'manifest.json')))

f = m['failure']
f_events = f['events'].map { |id, at, len| decode(id, at, len) }
File.write(File.join(OUT, 'DO-06-failure.json'), JSON.pretty_generate(
  header: header('DO-06', 'failure', SQL_FAILURE, f['window'], f_events.size,
                 "evaluated #{f_events.size} of #{f_events.size} Sales Data events for #{f['org']} in the window",
                 'ALERT: Sales Data rejected whole (fatal: required columns missing; the file has no header row) daily 2026-10-04 to 2026-10-09; no clean Sales Data file within 24 hours of any of the six rejections. The two later files (2026-10-10, 2026-10-11) were accepted with row errors, so they are not clean either.',
                 org: f['org'], note: m['note']),
  events: f_events))

c = JSON.parse(File.read(File.join(RAW_C, 'manifest.json')))
corg = 'F9'
eid = {}
c_events = c['events'].map { |id, at, len| decode(eid[id] ||= "E#{20 + eid.size}", at, len, RAW_C, id) }
earlier = c['earlier_rejections'].map { |id, at| { event: (eid[id] ||= "E#{20 + eid.size}"), created_at: at, file_type: 'Portal Invoices', rejected_whole: true } }
File.write(File.join(OUT, 'DO-06-counter.json'), JSON.pretty_generate(
  header: header('DO-06', 'counter', SQL_COUNTER, c['window'], c_events.size,
                 "evaluated 1 rejection (the newest of #{c['fatal_seeds_60d']} in 60 days) and the #{c_events.size - 1} events up to 2026-09-15 05:11; 2 image-only events (filenames, no file type at issue) left out",
                 'SILENT: Portal Invoices rejected whole (fatal: unhandled LOAD error) at 2026-09-14 05:09:52; a clean Portal Invoices file was accepted at 15:39:20 the same day (10 hours 29 minutes later), and another at 2026-09-15 05:10:58. The Products warnings in between are a different file type and are not errors.',
                 org: corg, as_of: AS_OF_C,
                 note: 'Raw import_events.data for this counter is kept privately ($DATAOPS_RAW/do06_counter_v2). Event ids pseudonymised E20 onward; all kept files are the full source text.',
                 scope_caveat: 'The two earlier Portal Invoices rejections (listed under earlier_rejections, 2026-09-12 and 2026-09-13) were each followed within 24 hours only by another rejection, so on their own they would alert. This fixture tests the 2026-09-14 rejection only.'),
  events: c_events,
  earlier_rejections: earlier))

[f_events, c_events].flatten.each { |e| warn "#{e[:event]} input #{e[:input_bytes]} vs source #{e[:source_bytes]}" unless e[:input_complete] }
puts 'wrote DO-06-failure.json, DO-06-counter.json'
