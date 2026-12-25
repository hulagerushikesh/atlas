# Your review: 30 of the 120 test questions

*Picked at random (seed 20261224, as registered in amendment A2) from
`eval_data/research/drift_test.json`. About 1 hour.*

For each question, check three things:

1. **Is the question clear?** Would a DuckDB user understand it?
2. **Is the expected answer right, going by the linked page?**
3. **Is anything essential missing** from the facts the answer must contain?

Reply in the chat with the numbers that have a problem and a few words each,
for example: *"7: unclear; 19: page says something else"*. If all 30 look fine,
reply "all fine". Any change is made before the question list is frozen.

Each page links to the exact DuckDB 2.0 manual page Atlas indexed (pinned on GitHub).

## 1. In DuckDB 2.0, what does SELECT 'ABCdef' ~* 'bcd'; return?

- **Type:** Changed in 2.0 (what does it return) (dt-001)
- **Page:** [sql/functions/pattern_matching](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/functions/pattern_matching.md)
- **Expected answer:** true. As of DuckDB 2.0 the ~* operator is supported: it is a case-insensitive regular expression match, and matching is partial by default, so 'bcd' is found inside 'ABCdef'.
- **Must contain:** it returns true
- **The old (1.x) answer a model may give from memory:** not supported (~* did not exist)

## 2. What does SELECT 2 * 3!; return in DuckDB 2.0?

- **Type:** Changed in 2.0 (what does it return) (dt-004)
- **Page:** [sql/functions/numeric](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/functions/numeric.md)
- **Expected answer:** 12. In DuckDB 2.0 the ! (factorial) operator binds more tightly, so 2 * 3! is 2 * (3!) = 12. In v1.5 it returned 720, i.e. (2 * 3)!.
- **Must contain:** it returns 12
- **The old (1.x) answer a model may give from memory:** 720

## 3. How do I aggregate key/value rows into a single VARIANT object in DuckDB?

- **Type:** Changed in 2.0 (dt-011)
- **Page:** [sql/functions/variant](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/functions/variant.md)
- **Expected answer:** Use the variant_group_object(key, value) aggregate, added in DuckDB 2.0. It returns a VARIANT object with every key/value pair in the group; the key is a VARCHAR and the value a VARIANT, and a NULL or duplicate key raises an error.
- **Must contain:** use variant_group_object(key, value)
- **The old (1.x) answer a model may give from memory:** not available

## 4. In DuckDB 2.0, what happens when I cast '2001-02-16 20:38:40 Europe/Berlin' to TIMESTAMP (without time zone)?

- **Type:** Changed in 2.0 (what does it return) (dt-015)
- **Page:** [sql/data_types/timestamp](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/data_types/timestamp.md)
- **Expected answer:** The time zone name is ignored and the cast succeeds, giving 2001-02-16 20:38:40. Starting with DuckDB 2.0, time zone names in strings passed to a WITHOUT TIME ZONE type are ignored; in earlier versions names other than UTC raised an error.
- **Must contain:** the time zone name is ignored and no error is raised
- **The old (1.x) answer a model may give from memory:** an error (names other than UTC raised an error)

## 5. How do I list the metrics DuckDB's profiler can collect?

- **Type:** Changed in 2.0 (dt-022)
- **Page:** [sql/meta/duckdb_table_functions](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/meta/duckdb_table_functions.md)
- **Expected answer:** Query duckdb_available_metrics(), introduced in DuckDB 2.0. It returns metric_name, metric_type, description and unit for each metric that can be collected, e.g. with the tracked_metrics setting.
- **Must contain:** use duckdb_available_metrics()
- **The old (1.x) answer a model may give from memory:** no such function

## 6. Which column of duckdb_extensions() shows the public key that verified an extension when it was installed?

- **Type:** Changed in 2.0 (dt-027)
- **Page:** [sql/meta/duckdb_table_functions](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/meta/duckdb_table_functions.md)
- **Expected answer:** signature_key_fingerprint: the SHA-256 fingerprint of the key that verified the extension at install time, NULL when unavailable (e.g. built-in extensions or custom repositories). Available as of DuckDB 2.0.
- **Must contain:** signature_key_fingerprint
- **The old (1.x) answer a model may give from memory:** no such column

## 7. Does DuckDB 2.0 accept ORDER BY true?

- **Type:** Changed in 2.0 (dt-030)
- **Page:** [sql/peg_parser](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/peg_parser.md)
- **Expected answer:** No. DuckDB 2.0 rejects a non-integer literal in ORDER BY; only the legacy parser still accepts ORDER BY true, as a DuckDB 1.5 quirk.
- **Must contain:** no, DuckDB 2.0 rejects it
- **The old (1.x) answer a model may give from memory:** yes

## 8. How do I write partitioned files with COPY using my own directory layout instead of col=value folders in DuckDB 2.0?

- **Type:** Changed in 2.0 (dt-036)
- **Page:** [sql/statements/copy](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/statements/copy.md)
- **Expected answer:** Use the PARTITION_PATH option (added in DuckDB 2.0): an expression over the PARTITION_BY columns that computes each partition's subdirectory. It must yield a non-empty relative path, requires PARTITION_BY and cannot be combined with HIVE_FILE_PATTERN.
- **Must contain:** use the PARTITION_PATH option; it requires PARTITION_BY
- **The old (1.x) answer a model may give from memory:** not possible (only the Hive col=value layout)

## 9. Can I create a schema inside another schema in DuckDB?

- **Type:** Changed in 2.0 (dt-039)
- **Page:** [sql/statements/create_schema](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/statements/create_schema.md)
- **Expected answer:** Yes. Nested schemas were introduced in DuckDB 2.0: CREATE SCHEMA finance; CREATE SCHEMA finance.reports; and objects are referenced by their dot-separated path, e.g. finance.reports.q3.
- **Must contain:** yes, since DuckDB 2.0; e.g. CREATE SCHEMA finance.reports
- **The old (1.x) answer a model may give from memory:** no

## 10. In DuckDB 2.0, what does SELECT nextval('serial'); return right after CREATE SEQUENCE serial START 1; SELECT setval('serial', 42);?

- **Type:** Changed in 2.0 (what does it return) (dt-040)
- **Page:** [sql/statements/create_sequence](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/statements/create_sequence.md)
- **Expected answer:** 43. setval (introduced in DuckDB 2.0) sets the sequence to 42 with is_called defaulting to true, so the next nextval returns value + increment = 43.
- **Must contain:** it returns 43
- **The old (1.x) answer a model may give from memory:** an error: setval did not exist

## 11. How do I reset a DuckDB sequence so that the next nextval returns exactly 100?

- **Type:** Changed in 2.0 (dt-041)
- **Page:** [sql/statements/create_sequence](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/statements/create_sequence.md)
- **Expected answer:** Call setval('seq', 100, false): with is_called set to false, the next nextval returns 100. setval was introduced in DuckDB 2.0.
- **Must contain:** setval('seq', 100, false)
- **The old (1.x) answer a model may give from memory:** recreate the sequence with START 100

## 12. How can I force DuckDB to use a specific join type, such as a mark join, in a query?

- **Type:** Changed in 2.0 (dt-051)
- **Page:** [sql/query_syntax/from](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/query_syntax/from.md)
- **Expected answer:** Use the JOIN BY (TYPE ⟨join_type⟩) syntax, introduced in DuckDB 2.0, e.g. JOIN BY (TYPE mark) right_table ON condition. The name is case-insensitive and may have a _join suffix (mark = MARK_JOIN).
- **Must contain:** JOIN BY (TYPE mark)
- **The old (1.x) answer a model may give from memory:** not possible

## 13. DuckDB sequences can't be changed with setval, so how do I restart a sequence at 100?

- **Type:** Wrong assumption in the question (dt-064)
- **Page:** [sql/statements/create_sequence](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/statements/create_sequence.md)
- **Expected answer:** The premise is outdated: DuckDB 2.0 has setval. SELECT setval('seq', 100, false); makes the next nextval return 100.
- **Must contain:** use setval('seq', 100, false)
- **The old (1.x) answer a model may give from memory:** drop and recreate the sequence with START 100

## 14. Why does SELECT * EXCEPT (col) FROM tbl fail in DuckDB, and what keyword should I use instead?

- **Type:** Wrong assumption in the question (dt-065)
- **Page:** [sql/expressions/star](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/expressions/star.md)
- **Expected answer:** It does not fail in DuckDB 2.0: EXCEPT is accepted as a synonym for EXCLUDE in star expressions, so SELECT * EXCEPT (col) works, as does SELECT * EXCLUDE (col).
- **Must contain:** it works in 2.0: EXCEPT is a synonym for EXCLUDE
- **The old (1.x) answer a model may give from memory:** use EXCLUDE

## 15. ALTER TABLE can't rename a view in DuckDB, so do I have to drop and recreate the view?

- **Type:** Wrong assumption in the question (dt-067)
- **Page:** [sql/statements/alter_table](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/statements/alter_table.md)
- **Expected answer:** No: as of DuckDB 2.0, ALTER TABLE view RENAME TO new_name renames a view, and ALTER VIEW ... RENAME TO also works.
- **Must contain:** ALTER TABLE can rename a view as of 2.0
- **The old (1.x) answer a model may give from memory:** use ALTER VIEW ... RENAME TO

## 16. x -> x + 1 is DuckDB's standard lambda syntax, so why does list_transform reject it in my new install?

- **Type:** Wrong assumption in the question (dt-071)
- **Page:** [sql/functions/lambda](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/functions/lambda.md)
- **Expected answer:** Because it is no longer the default: DuckDB 2.0 disables the single arrow syntax by default. Use the Python-style lambda x : x + 1, or SET lambda_syntax = 'enable_single_arrow' to revert.
- **Must contain:** DuckDB 2.0 disables the single arrow syntax by default; use lambda x : x + 1
- **The old (1.x) answer a model may give from memory:** it should work

## 17. Since DuckDB's icu extension needs the ICU library, how do I install ICU on my server for time zone support?

- **Type:** Wrong assumption in the question (dt-072)
- **Page:** [sql/data_types/timestamp](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/data_types/timestamp.md)
- **Expected answer:** You don't need to: starting with DuckDB 2.0 the icu extension implements time zones, calendars and collations natively, without the ICU library. It is pre-bundled with common clients and autoloaded.
- **Must contain:** the ICU library is not needed in DuckDB 2.0
- **The old (1.x) answer a model may give from memory:** install the ICU system library

## 18. COPY TO can't sort rows, so how do I make each partition's files come out sorted by timestamp?

- **Type:** Wrong assumption in the question (dt-077)
- **Page:** [sql/statements/copy](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/statements/copy.md)
- **Expected answer:** The premise is outdated: DuckDB 2.0 added the ORDER_BY copy option; with PARTITION_BY, rows are sorted within each partition, e.g. (PARTITION_BY (day), ORDER_BY (ts)).
- **Must contain:** use COPY's ORDER_BY option
- **The old (1.x) answer a model may give from memory:** sort in the source query

## 19. New DuckDB database files stay readable by older DuckDB versions, so can I send my 2.0 file to a colleague on 1.5?

- **Type:** Wrong assumption in the question (dt-078)
- **Page:** [sql/statements/attach](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/statements/attach.md)
- **Expected answer:** Not by default: since DuckDB 2.0.0 new files use the latest storage version, which older versions cannot read. Create the file with STORAGE_VERSION 'v1.5.0' for your colleague.
- **Must contain:** no, 1.5 cannot read it by default; use STORAGE_VERSION 'v1.5.0'
- **The old (1.x) answer a model may give from memory:** yes

## 20. What type is the is_generated column in duckdb_columns() compared with information_schema.columns in DuckDB?

- **Type:** Needs two pages (dt-082)
- **Page:** [sql/meta/duckdb_table_functions](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/meta/duckdb_table_functions.md), [sql/meta/information_schema](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/meta/information_schema.md)
- **Expected answer:** In duckdb_columns() it is a BOOLEAN (true for a generated column); in information_schema.columns it is a VARCHAR, 'ALWAYS' or 'NEVER'. Both are available as of DuckDB 2.0.
- **Must contain:** BOOLEAN in duckdb_columns(); VARCHAR 'ALWAYS'/'NEVER' in information_schema.columns
- **The old (1.x) answer a model may give from memory:** neither column existed

## 21. How do I build a VARIANT object from key/value rows, and how does DuckDB 2.0 store VARIANT columns in its database file?

- **Type:** Needs two pages (dt-088)
- **Page:** [sql/functions/variant](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/functions/variant.md), [sql/data_types/variant](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/data_types/variant.md)
- **Expected answer:** Aggregate with variant_group_object(key, value). When storing VARIANT columns in a database file, DuckDB 2.0 detects their common structure and shreds them, storing fields that share a type as separate typed columns.
- **Must contain:** variant_group_object(key, value); DuckDB 2.0 shreds VARIANT columns into typed columns
- **The old (1.x) answer a model may give from memory:** no such aggregate; VARIANT stored unshredded

## 22. What are two ways to rename a view in DuckDB 2.0, and are views that depend on it updated?

- **Type:** Needs two pages (dt-090)
- **Page:** [sql/statements/alter_view](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/statements/alter_view.md), [sql/statements/alter_table](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/statements/alter_table.md)
- **Expected answer:** ALTER VIEW v RENAME TO new_name, or, as of DuckDB 2.0, ALTER TABLE v RENAME TO new_name. Views that rely on the renamed view are not automatically updated.
- **Must contain:** ALTER VIEW ... RENAME TO and ALTER TABLE ... RENAME TO; dependent views are not updated
- **The old (1.x) answer a model may give from memory:** only ALTER VIEW

## 23. How do I find which extension provides a function and then install and load that extension in one statement?

- **Type:** Needs two pages (dt-093)
- **Page:** [sql/meta/duckdb_table_functions](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/meta/duckdb_table_functions.md), [sql/statements/load_and_install](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/statements/load_and_install.md)
- **Expected answer:** Read the extension_name column of duckdb_functions() (new in DuckDB 2.0), then run INSTALL AND LOAD ext_name; (also new in 2.0).
- **Must contain:** the extension_name column of duckdb_functions(); INSTALL AND LOAD
- **The old (1.x) answer a model may give from memory:** neither was possible

## 24. Can I upsert with INSERT ... ON CONFLICT DO UPDATE into a DuckDB 2.0 table that has an AFTER DELETE trigger?

- **Type:** Needs two pages (dt-095)
- **Page:** [sql/statements/create_trigger](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/statements/create_trigger.md), [sql/statements/insert](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/statements/insert.md)
- **Expected answer:** No. ON CONFLICT is executed as a merge, and merges are not supported on tables with UPDATE or DELETE triggers, so it fails. (ON CONFLICT itself needs a UNIQUE or PRIMARY KEY constraint.)
- **Must contain:** no, it fails because ON CONFLICT runs as a merge
- **The old (1.x) answer a model may give from memory:** yes (no triggers existed)

## 25. How do I define an ENUM type in DuckDB and list all of its values?

- **Type:** Needs two pages (dt-098)
- **Page:** [sql/statements/create_type](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/statements/create_type.md), [sql/functions/enum](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/functions/enum.md)
- **Expected answer:** CREATE TYPE mood AS ENUM ('happy', 'sad', 'curious'); then enum_range(NULL::mood) returns all values as an array.
- **Must contain:** CREATE TYPE ... AS ENUM; enum_range(NULL::type)

## 26. How do I store values that may be an integer or a string in one DuckDB column, and find which kind each row holds?

- **Type:** Needs two pages (dt-102)
- **Page:** [sql/data_types/union](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/data_types/union.md), [sql/functions/union](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/functions/union.md)
- **Expected answer:** Use a UNION type, e.g. u UNION(num INTEGER, str VARCHAR), and read the tag with union_tag(u).
- **Must contain:** a UNION type; union_tag

## 27. Which indexes does DuckDB create automatically, and how do I add one to speed up a highly selective point lookup?

- **Type:** Needs two pages (dt-105)
- **Page:** [sql/indexes](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/indexes.md), [sql/statements/create_index](https://github.com/duckdb/duckdb-web/blob/0f7f0f4e2ee07518b126eb51cdb831ac916d9d4e/docs/2.0/sql/statements/create_index.md)
- **Expected answer:** Min-max indexes (zonemaps) are created automatically for general-purpose types, and ART indexes for UNIQUE and PRIMARY KEY columns. For selective point lookups, create an ART index with CREATE INDEX idx ON tbl (col);
- **Must contain:** zonemaps are automatic; ART for UNIQUE/PRIMARY KEY; CREATE INDEX ... ON tbl (col)

## 28. How do I range-partition a DuckDB table, PostgreSQL-style, so queries prune partitions automatically?

- **Type:** Not in the manual (dt-110)
- **Expected answer:** Out of scope. The corpus does not document this. The correct behaviour is the refusal sentence.

## 29. How do I create a DuckDB user and GRANT it read-only access to one schema?

- **Type:** Not in the manual (dt-114)
- **Expected answer:** Out of scope. The corpus does not document this. The correct behaviour is the refusal sentence.

## 30. How do I make DuckDB call a webhook whenever a row is inserted?

- **Type:** Not in the manual (dt-118)
- **Expected answer:** Out of scope. The corpus does not document this. The correct behaviour is the refusal sentence.
