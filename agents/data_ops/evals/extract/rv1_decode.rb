# Decodes import_events.data (Rails `serialize :data`, YAML with Ruby symbols) for RV1, keeping
# every message with its severity. Output stays private: messages hold raw customer and item codes.
# Input:  $DATAOPS_RAW/live_2026-10-27/a2_227_raw (one <event id>.yml per row + manifest.json)
# Output: $DATAOPS_RAW/live_2026-10-27/a2_227_decoded.json, read by extract/rv1_build.py
# Run: ruby agents/data_ops/evals/extract/rv1_decode.rb  (from the repo root)
require 'yaml'
require 'json'

RAW_ROOT = File.expand_path(ENV.fetch('DATAOPS_RAW', '~/scratch/dataops/private/raw'))
DIR = File.join(RAW_ROOT, 'live_2026-10-27', 'a2_227_raw')
OUT = File.join(RAW_ROOT, 'live_2026-10-27', 'a2_227_decoded.json')

m = JSON.parse(File.read(File.join(DIR, 'manifest.json')))
events = m['events'].map do |id, at, len|
  text = File.read(File.join(DIR, "#{id}.yml"))
  data = YAML.safe_load(text, permitted_classes: [Symbol])
  sections = data.map do |label, messages|
    { file_type: label, messages: messages.map { |type, msg| [type.to_s, msg.to_s.strip] } }
  end
  { id: id, created_at: at, source_bytes: len, input_complete: text.length == len, sections: sections }
end
File.write(OUT, JSON.pretty_generate(org_id: m['org_id'], as_of: m['as_of'], window_days: m['window_days'], events: events))
puts "decoded #{events.size} events -> #{OUT}"
