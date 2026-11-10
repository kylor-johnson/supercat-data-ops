"""The client data map's reads (main track step 4; plan/LOCKED.md item 37; plan/tasks/EVERY_LOAD.md section 0).

Kylor's yes to reads for the map (LOCKED 37): Postgres SELECT only, one org per read through rules/read_guard.py, about
30 across the six rerun clients, listed at Stop 1 and run after the orchestrator's check (approved 2026-11-10). Each
read here is declared in rules/test_read_guard.py READS and passes the guard; the results are saved privately with
their receipts, never in this repo.

- SETTINGS_SQL: the org's import and export settings (export type, multifile, the skip setting, the import flags) and
  how many error-email recipients it has. A count only: never the addresses (the orchestrator's condition).
- CENSUS_SQL: every feed label in the org's import log over a window, with loads, days, first and last load, loads
  refused whole, refused lines and the earliest and latest hour (UTC). The map starts from the org's own log (LOCKED 37).
  v2 (2026-11-10): the MCP validator refused v1 (mode() WITHIN GROUP and a scalar subquery); those six tries count
  toward the read budget.
- INT_SETTINGS_SQL: integration settings by an explicit key whitelist only (bound as :keys; the list is the
  orchestrator-approved one in the private folder, int_setting_keys.json, since two keys name an exporter);
  never a credential or token.
- INBOUND_SQL: inbound emails by status, counts and dates only; never bodies, senders or attachment contents.
"""

from __future__ import annotations

SETTINGS_SQL = """
SELECT o.shortname, o.export_type, o.import_method, o.is_multifile, o.skip_nonconfirmed_orders, o.imports_options,
       o.disable_sync, o.enable_data_import3, o.enable_image_import2, o.import_active, o.import_priority,
       o.enable_sales_data, o.customer_favorites_enabled, o.contract_pricing_enabled,
       o.properties -> 'flags' -> 'enable_ftp_import' AS enable_ftp_import,
       o.properties -> 'flags' -> 'enable_portal_delta_imports' AS enable_portal_delta_imports,
       o.properties -> 'flags' -> 'enable_new_product_importer' AS enable_new_product_importer,
       o.properties -> 'flags' -> 'import_taxonomies' AS import_taxonomies,
       json_array_length(o.properties -> 'error_email_recipients') AS error_email_recipient_count
FROM organizations o
WHERE o.id = :org_id
LIMIT 1
"""

CENSUS_SQL = """
WITH e AS (SELECT id, created_at, data FROM import_events
           WHERE organization_id = :org_id AND created_at >= :from AND created_at < :to
           ORDER BY created_at DESC LIMIT 50000),
b AS (SELECT e.id AS event_id, e.created_at AS loaded_at, x.n AS block_no, x.blk
      FROM e CROSS JOIN unnest(string_to_array(e.data, concat(chr(10), '- - '))) WITH ORDINALITY AS x(blk, n))
SELECT split_part(blk, chr(10), 1) AS feed, count(*) AS loads, count(DISTINCT date(loaded_at)) AS days,
       min(loaded_at) AS first_at, max(loaded_at) AS last_at,
       sum(CASE WHEN strpos(blk, ':fatal') > 0 THEN 1 ELSE 0 END) AS fatal_loads,
       sum((length(blk) - length(replace(blk, ':error', ''))) / 6) AS refused_lines,
       min(date_part('hour', loaded_at)) AS first_hour_utc, max(date_part('hour', loaded_at)) AS last_hour_utc,
       count(DISTINCT event_id) AS events
FROM b WHERE block_no > 1
GROUP BY 1 ORDER BY 1
LIMIT 200
"""

INT_SETTINGS_SQL = """
SELECT d.key, v.raw_value, v.data_file_file_name, v.data_file_updated_at, v.updated_at
FROM org_setting_values v JOIN org_setting_definitions d ON d.id = v.org_setting_definition_id
WHERE v.organization_id = :org_id AND d.organization_id = :org_id
  AND d.key = ANY(:keys)
LIMIT 50
"""

INBOUND_SQL = """
SELECT i.status, count(*) AS n, min(i.created_at) AS first_at, max(i.created_at) AS last_at
FROM inbound_emails i
WHERE i.organization_id = :org_id AND i.created_at >= :from
GROUP BY i.status
LIMIT 20
"""
