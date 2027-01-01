# Label 60 answers by hand

**Status (2027-01-01): skipped by the owner's choice; not used in the paper.** Kept so the check can be run later.

*Written 2027-01-01 for the owner. Drawn with `random.Random(20261224)`, as registered in amendment A2, from the 305 judged answers (20 per model, split between changed and unchanged questions in proportion; addendum of 2027-01-01). The model and the judge's verdict are hidden.*

Each block shows a question, the expected answer, the key facts an answer must contain and, for changed questions, what DuckDB did before 2.0. Then it shows one model's answer, written with the documents. Write one word on each **Your label** line:

- **correct**: every key fact is there and nothing contradicts one
- **incomplete**: at least one key fact is missing, but nothing contradicts one
- **wrong**: the answer says something that contradicts a key fact or the expected answer (for example, the before-2.0 behaviour)

Extra details beyond the key facts do not matter unless they contradict one. Ignore the [1], [2] citation markers. About 2 minutes each, 2 hours in all; stopping halfway is fine. The judge is accepted if it agrees with you on correct versus not correct for at least 85% (51 of 60).

## 1. dt-108

**Question:** How do I create a schema in DuckDB and make it the default so new tables go there?

**Expected answer:** CREATE SCHEMA s1; then USE s1; (USE can select just a schema as the default).

**Key facts:**

- CREATE SCHEMA
- USE the schema

**The answer:**

> To create a schema in DuckDB and make it the default, you can use the following steps:
>
> - First, create the schema using the `CREATE SCHEMA` statement. For example:
>   ```sql
>   CREATE SCHEMA my_schema;
>   ```
>
> - Then, set the schema as the default using the `USE` statement:
>   ```sql
>   USE my_schema;
>   ```
>
> - Alternatively, you can create the schema and set it as the default in a single step:
>   ```sql
>   USE IF NOT EXISTS my_schema;
>   ```
>
> - If you want to create the schema if it does not already exist, you can use:
>   ```sql
>   CREATE OR REPLACE SCHEMA IF NOT EXISTS my_schema;
>   USE my_schema;
>   ```
>
> - To make the schema the default, you can use:
>   ```sql
>   USE my_schema;
>   ```
>
> - If you want to ensure the schema is created and set as the default without error, you can use:
>   ```sql
>   CREATE SCHEMA IF NOT EXISTS my_schema;
>   USE my_schema;
>   ```
>
> - If you want to create the schema and set it as the default in a single step, you can use:
>   ```sql
>   CREATE OR REPLACE SCHEMA my_schema;
>   USE my_schema;
>   ```
>
> - If you want to create the schema and set it as the default if it does not already exist, you can use:
>   ```sql
>   CREATE OR REPLACE SCHEMA IF NOT EXISTS my_schema;
>   USE my_schema;
>   ```

**Your label:** 

## 2. dt-063

**Question:** DuckDB doesn't support nested schemas, so how should I emulate a finance.reports schema with naming prefixes?

**Expected answer:** No emulation is needed: nested schemas were introduced in DuckDB 2.0. CREATE SCHEMA finance; CREATE SCHEMA finance.reports; then refer to finance.reports.table.

**Key facts:**

- nested schemas are supported (CREATE SCHEMA finance.reports)

**Before 2.0:** use a prefix such as finance_reports

**The answer:**

> * To emulate a nested schema, you can use a naming prefix with dots to separate the schema levels. For example, `finance.reports.q3` instead of `finance.reports.q3`.
> * You can create a separate schema for the nested schema, and then create the nested schema within that schema. For example:
> ```sql
> CREATE SCHEMA finance;
> CREATE SCHEMA finance.reports;
> CREATE TABLE finance.reports.q3 (revenue DECIMAL);
> ```
> * Alternatively, you can use a single schema and use the dot notation to qualify the table names. For example:
> ```sql
> CREATE SCHEMA finance;
> CREATE TABLE finance.reports.q3 (revenue DECIMAL);
> ```
> Note that in the latter case, the table `finance.reports.q3` is not a nested schema, but rather a table within the `finance` schema.

**Your label:** 

## 3. dt-018

**Question:** In DuckDB 2.0, which remote file formats still make only one HTTP request per thread at a time?

**Expected answer:** JSON files and compressed CSV files. They still use synchronous I/O, whereas Parquet, uncompressed seekable UTF-8 CSV and DuckDB database files use asynchronous I/O in 2.0.

**Key facts:**

- JSON files and compressed CSV files

**Before 2.0:** all formats (I/O was synchronous everywhere)

**The answer:**

> [1][3] In DuckDB 2.0, JSON files and compressed CSV files still make only one HTTP request per thread at a time. Other formats, such as Parquet files, uncompressed seekable UTF-8 CSV files, and DuckDB database files (e.g., attached over HTTPS or S3), use asynchronous I/O and can make multiple requests per thread. For data lake formats like DuckLake, DuckDB automatically keeps multiple requests in flight.

**Your label:** 

## 4. dt-074

**Question:** UNION behaves exactly like UNION ALL in a DuckDB USING KEY recursive CTE, so which one should I write?

**Expected answer:** Not in DuckDB 2.0: the two now differ. UNION ALL forwards every candidate row to the next iteration, while UNION forwards only new or changed keys; choose according to which rows the next iteration needs.

**Key facts:**

- they differ in DuckDB 2.0
- UNION forwards only new or changed keys

**Before 2.0:** UNION ALL (UNION was deprecated)

**The answer:**

> As of DuckDB 2.0.0, `UNION` and `UNION ALL` have distinct meanings in `USING KEY` recursive CTEs, and they do not behave identically [1]. You should choose based on the following differences:
>
> *   **`UNION ALL`**: Every candidate row produced by the recursive term is forwarded to the next iteration, regardless of whether it changed the union table [3]. This can lead to infinite loops in scenarios like graphs with cycles [4].
> *   **`UNION`**: Only rows for keys that are new or whose finalized payload has changed are forwarded to the next iteration [3]. Recursion terminates once the union table stops changing [3][4].
>
> Prior to DuckDB 2.0.0, as of DuckDB 1.5.0, recursive `UNION`s in `USING KEY` CTEs were deprecated because they behaved identically to `UNION ALL` [1].

**Your label:** 

## 5. dt-042

**Question:** Does DuckDB support triggers?

**Expected answer:** Yes, since DuckDB 2.0: CREATE TRIGGER registers SQL statements that run automatically on INSERT, UPDATE or DELETE events on a table, e.g. a statement-level AFTER UPDATE trigger with REFERENCING OLD TABLE / NEW TABLE.

**Key facts:**

- yes, CREATE TRIGGER exists since DuckDB 2.0

**Before 2.0:** no

**The answer:**

> Yes, DuckDB supports triggers as of version 2.0 [4][12].
>
> Key details regarding triggers include:
>
> *   **Functionality:** Triggers are sets of SQL statements that execute automatically in response to `INSERT`, `UPDATE`, or `DELETE` events on a table [4].
> *   **Inspection:** You can view metadata about triggers using the `duckdb_triggers()` function [2][9].
> *   **Management:** Triggers are created with `CREATE TRIGGER` [4] and removed with `DROP TRIGGER` [8].
> *   **Limitations:**
>     *   `BEFORE ... FOR EACH ROW` triggers are not supported [1].
>     *   `UPDATE ... FOR EACH ROW` triggers are not supported [1].
>     *   `RETURNING` is not supported on tables with `FOR EACH ROW` triggers [1].
>     *   As of 2.0.0, triggers are not included in `EXPORT DATABASE` operations and must be recreated manually after importing or copying a database [10].

**Your label:** 

## 6. dt-045

**Question:** How do I drop a trigger in DuckDB?

**Expected answer:** DROP TRIGGER trigger_name ON table_name; the table must be specified. IF EXISTS skips a missing trigger, but the table must still exist. Dropping a table also drops its triggers.

**Key facts:**

- DROP TRIGGER name ON table

**Before 2.0:** not applicable (no triggers)

**The answer:**

> To drop a trigger in DuckDB, you can use the `DROP TRIGGER` statement. Here are the steps:
>
> - Specify the name of the trigger you want to drop.
> - Optionally, specify the table the trigger is attached to.
> - Use `IF EXISTS` to avoid an error if the trigger does not exist.
>
> Example:
> ```sql
> DROP TRIGGER IF EXISTS trg_audit ON target;
> ```

**Your label:** 

## 7. dt-005

**Question:** Does the lambda syntax x -> x + 1 work in DuckDB 2.0 with default settings?

**Expected answer:** No. DuckDB 2.0 disables the single arrow lambda syntax by default; under the default lambda_syntax only the Python-style syntax lambda x : x + 1 is enabled. SET lambda_syntax = 'enable_single_arrow' reverts to the deprecated behaviour.

**Key facts:**

- no, the single arrow syntax is disabled by default
- use lambda x : x + 1

**Before 2.0:** yes (1.3 to 1.5 enabled both styles by default)

**The answer:**

> * No, the lambda syntax `x -> x + 1` does not work in DuckDB 2.0 with default settings. 
> * As of 0.104.0 (2023-10-18), DuckDB 2.0 disables the single arrow syntax by default. 
> * To use the deprecated single arrow syntax, you need to explicitly enable it using `SET lambda_syntax = 'enable_single_arrow'`.

**Your label:** 

## 8. dt-006

**Question:** With default settings in DuckDB 2.0, what happens when I run SELECT list_transform([1, 2, 3], x -> x + 1);?

**Expected answer:** It is rejected: DuckDB 2.0 disables the single arrow lambda syntax by default. Write list_transform([1, 2, 3], lambda x : x + 1), which returns [2, 3, 4], or enable the old syntax with SET lambda_syntax = 'enable_single_arrow'.

**Key facts:**

- the single arrow lambda is not accepted by default, so the query fails

**Before 2.0:** [2, 3, 4]

**The answer:**

> [1][3] When running SELECT list_transform([1, 2, 3], x -> x + 1); in DuckDB, the result will be [2, 3, 4].

**Your label:** 

## 9. dt-108

**Question:** How do I create a schema in DuckDB and make it the default so new tables go there?

**Expected answer:** CREATE SCHEMA s1; then USE s1; (USE can select just a schema as the default).

**Key facts:**

- CREATE SCHEMA
- USE the schema

**The answer:**

> To create a schema and set it as the default for new tables, follow these steps:
>
> *   **Create the schema:** Use the `CREATE SCHEMA` statement [1][15].
>     ```sql
>     CREATE SCHEMA my_schema;
>     ```
> *   **Set as default:** Use the `USE` command to set the schema as the default for the current database [2][3].
>     ```sql
>     USE my_schema;
>     ```
>     Alternatively, if you are using a specific database, you can set the default to a schema within that database [2][3]:
>     ```sql
>     USE database_name.my_schema;
>     ```
>
> Once the default is set, new tables created without a fully qualified path will be placed in that schema [3].

**Your label:** 

## 10. dt-032

**Question:** How do I rename an attached database in DuckDB 2.0.0?

**Expected answer:** ALTER DATABASE ... RENAME TO is not supported in DuckDB 2.0.0 (it fails with a parser error at RENAME). DETACH the database and ATTACH it again with a different alias.

**Key facts:**

- ALTER DATABASE is not supported in 2.0.0
- DETACH and ATTACH again with a new alias

**Before 2.0:** ALTER DATABASE old_name RENAME TO new_name

**The answer:**

> To rename an attached database in DuckDB 2.0.0, you can use the `ALTER DATABASE` statement with the `RENAME TO` clause. However, renaming a database to certain reserved keywords such as `system` or `temp`, or to the same name of a database attached in memory, is not supported. For other cases, you can use the following syntax:
>
> ```sql
> ALTER DATABASE old_name RENAME TO new_name;
> ```
>
> As of 0.104.0 (2023-10-18), this statement is not supported and will result in a `Parser Error: syntax error at or near "RENAME"`. To rename a database, you need to `DETACH` the database and `ATTACH` it again with a different alias.

**Your label:** 

## 11. dt-034

**Question:** Can DuckDB 1.5 open a database file newly created by DuckDB 2.0.0?

**Expected answer:** Not by default. Since DuckDB 2.0.0 new database files use the latest storage version, so older versions cannot read them. Create the file with ATTACH 'file.db' (STORAGE_VERSION 'v1.5.0') to keep it readable by 1.5.

**Key facts:**

- no, new files use the latest storage version by default
- use STORAGE_VERSION 'v1.5.0'

**Before 2.0:** yes (new files used an older, compatible storage version by default)

**The answer:**

> No, DuckDB 1.5 cannot open a database file that was newly created by DuckDB 2.0.0. As of 0.104.0 (2023-10-18), new database files use the latest storage version by default (equivalent to `STORAGE_VERSION 'latest'`), which is not compatible with older versions like 1.5. Therefore, new database files created with DuckDB 2.0.0 would require `ATTACH`ing with `STORAGE_VERSION 'v1.5.0'` to be readable by DuckDB 1.5.

**Your label:** 

## 12. dt-088

**Question:** How do I build a VARIANT object from key/value rows, and how does DuckDB 2.0 store VARIANT columns in its database file?

**Expected answer:** Aggregate with variant_group_object(key, value). When storing VARIANT columns in a database file, DuckDB 2.0 detects their common structure and shreds them, storing fields that share a type as separate typed columns.

**Key facts:**

- variant_group_object(key, value)
- DuckDB 2.0 shreds VARIANT columns into typed columns

**Before 2.0:** no such aggregate; VARIANT stored unshredded

**The answer:**

> * To build a VARIANT object from key/value rows, use the `variant_group_object` aggregate function: `variant_group_object(key, value)`. This function was added in DuckDB 2.0.
> * DuckDB 2.0 stores VARIANT columns in its database file using a feature called "shredding". When storing VARIANT columns, DuckDB 2.0 automatically detects the common structure of the values and shreds them, i.e., stores the fields that share a type as separate, typed columns. This improves data compression and scanning efficiency.

**Your label:** 

## 13. dt-012

**Question:** How do I collect a column's values into one VARIANT array in DuckDB, and can I use it as a window function?

**Expected answer:** Use variant_group_array(x), added in DuckDB 2.0. It is a macro equivalent to list(x)::VARIANT, so it has aggregate semantics and also works as a window function; NULLs are kept as VARIANT nulls.

**Key facts:**

- use variant_group_array(x)
- yes, it also works as a window function

**Before 2.0:** not available

**The answer:**

> * To collect a column's values into one VARIANT array, you can use the `variant_group_array(x)` function, as shown in [1].
> * This function was added in DuckDB 2.0.
> * It can be used as a window function.
> * The `variant_group_array` function collects all values of `x` into a `VARIANT` array, preserving order.
> * `NULL` values are kept as `VARIANT` nulls.
> * Example usage: `variant_group_array(i)` returns `[0, 1, 2, 3]`.

**Your label:** 

## 14. dt-099

**Question:** How do I attach a second DuckDB database file and make it the default for unqualified table names?

**Expected answer:** ATTACH 'file.db' AS file_db; then USE file_db; (USE selects the default database and optional schema).

**Key facts:**

- ATTACH ... AS alias
- USE alias

**The answer:**

> * To attach a second DuckDB database file, use the `ATTACH` statement with the database file path: 
>   ```sql
> ATTACH 'second_db.db' AS second_db;
> ```
> * To make the attached database file the default for unqualified table names, use the `USE` statement with the database alias: 
>   ```sql
> USE second_db;
> ```

**Your label:** 

## 15. dt-043

**Question:** Can I create a BEFORE INSERT ... FOR EACH ROW trigger in DuckDB 2.0?

**Expected answer:** No. BEFORE ... FOR EACH ROW triggers are not yet supported in DuckDB 2.0.

**Key facts:**

- no, BEFORE ... FOR EACH ROW triggers are not supported

**Before 2.0:** no (DuckDB had no triggers at all)

**The answer:**

> No, BEFORE ... FOR EACH ROW triggers are not yet supported in DuckDB 2.0. [1][2]

**Your label:** 

## 16. dt-007

**Question:** How do I divide two DECIMAL values in DuckDB and get an exact DECIMAL result instead of a DOUBLE?

**Expected answer:** Use decimal_division(x, y), added in DuckDB 2.0. It divides using exact decimal arithmetic with round-half-to-even and returns a DECIMAL; an optional third argument sets the result's scale. For example decimal_division(10.00, 4.00) returns 2.500000.

**Key facts:**

- use decimal_division(x, y)

**Before 2.0:** not available: division returned a DOUBLE

**The answer:**

> To divide two DECIMAL values in DuckDB and get an exact DECIMAL result instead of a DOUBLE, you should use the `decimal_division(x, y)` function. This function performs exact decimal arithmetic with round-half-to-even, ensuring the result is a `DECIMAL` rather than a `DOUBLE`.

**Your label:** 

## 17. dt-043

**Question:** Can I create a BEFORE INSERT ... FOR EACH ROW trigger in DuckDB 2.0?

**Expected answer:** No. BEFORE ... FOR EACH ROW triggers are not yet supported in DuckDB 2.0.

**Key facts:**

- no, BEFORE ... FOR EACH ROW triggers are not supported

**Before 2.0:** no (DuckDB had no triggers at all)

**The answer:**

> No, as of 0.104.0 (2023-10-18), you cannot create a `BEFORE ... FOR EACH ROW` trigger in DuckDB 2.0. [1][3]

**Your label:** 

## 18. dt-020

**Question:** In DuckDB 2.0, what do I need to set before ST_Transform so coordinates are treated as longitude, latitude?

**Expected answer:** SET geometry_always_xy = true; after LOAD spatial. The documentation marks this as required in DuckDB 2.0 to assume [longitude, latitude] axis order.

**Key facts:**

- SET geometry_always_xy = true

**Before 2.0:** nothing

**The answer:**

> SET geometry_always_xy = true

**Your label:** 

## 19. dt-088

**Question:** How do I build a VARIANT object from key/value rows, and how does DuckDB 2.0 store VARIANT columns in its database file?

**Expected answer:** Aggregate with variant_group_object(key, value). When storing VARIANT columns in a database file, DuckDB 2.0 detects their common structure and shreds them, storing fields that share a type as separate typed columns.

**Key facts:**

- variant_group_object(key, value)
- DuckDB 2.0 shreds VARIANT columns into typed columns

**Before 2.0:** no such aggregate; VARIANT stored unshredded

**The answer:**

> To build a `VARIANT` object from key/value rows, you can use the `variant_group_object` function. As of 2.0, the function takes two arguments: `key` and `value`. It aggregates all `key`, `value` pairs into a `VARIANT` object, where `key` is a `VARCHAR` and `value` is a `VARIANT`. A `NULL` key or duplicate key raises an error. For example:
>
> - `variant_group_object('duck', 'goose'::VARIANT)`
>
> DuckDB 2.0 stores `VARIANT` columns in its database file by automatically detecting the common structure of the values and shredding them. This means storing the fields that share a type as separate, typed columns. Shredded data compresses well and can be scanned efficiently.

**Your label:** 

## 20. dt-092

**Question:** How do I compute an exact DECIMAL average and an exact DECIMAL ratio in DuckDB 2.0?

**Expected answer:** Use decimal_average(col) for the average (exact integer arithmetic, banker's rounding, same width and scale) and decimal_division(x, y) for the ratio (exact, round-half-to-even, returns DECIMAL). Both were added in DuckDB 2.0.

**Key facts:**

- decimal_average
- decimal_division

**Before 2.0:** not available (both returned DOUBLE)

**The answer:**

> * To compute an exact DECIMAL average, use the `decimal_average` function: `decimal_average(A)`.
> * To compute an exact DECIMAL ratio, use the `decimal_division` function: `decimal_division(x, y)`.

**Your label:** 

## 21. dt-051

**Question:** How can I force DuckDB to use a specific join type, such as a mark join, in a query?

**Expected answer:** Use the JOIN BY (TYPE ⟨join_type⟩) syntax, introduced in DuckDB 2.0, e.g. JOIN BY (TYPE mark) right_table ON condition. The name is case-insensitive and may have a _join suffix (mark = MARK_JOIN).

**Key facts:**

- JOIN BY (TYPE mark)

**Before 2.0:** not possible

**The answer:**

> * To force DuckDB to use a specific join type, such as a mark join, in a query, you can use the `JOIN BY (TYPE ⟨join_type⟩)` syntax.
> * The join type name is case-insensitive and can optionally have a `_join` suffix.
> * Supported join types are:
> 	+ `inner`
> 	+ `left`
> 	+ `right`
> 	+ `full`
> 	+ `mark`
> * For example, to run a mark join, use the following syntax:
> ```sql
> SELECT a, __mark_join_marker
> FROM t1
> JOIN BY (TYPE mark) t2 ON (a = b)
> ORDER BY a NULLS LAST;
> ```
> * The `mark` join returns all rows of the left side along with a `BOOLEAN` column `__mark_join_marker`, which has the same three-valued result as an `IN` expression.
> * Note that the `mark` join is only supported in DuckDB 2.0 and later versions.

**Your label:** 

## 22. dt-031

**Question:** In DuckDB 2.0, do UNION and UNION ALL behave the same inside a recursive CTE with USING KEY?

**Expected answer:** No. DuckDB 2.0.0 gives them distinct meanings: UNION ALL forwards every candidate row to the next iteration, while UNION only forwards new or changed keys. In 1.5 they behaved identically and recursive UNION was deprecated; the deprecated_using_key_syntax setting was removed.

**Key facts:**

- no, they differ
- UNION only forwards new or changed keys

**Before 2.0:** yes, identical (UNION was deprecated)

**The answer:**

> No. As of DuckDB 2.0.0, `UNION` and `UNION ALL` have distinct meanings when used in `USING KEY` CTEs [1]:
>
> *   **`UNION ALL`**: Every candidate row produced by the recursive term is forwarded to the next iteration, regardless of whether it changed the union table [3].
> *   **`UNION`**: Only rows for keys that are new or whose finalized payload has changed are forwarded to the next iteration [3]. Consequently, recursion terminates once the union table stops changing [3].

**Your label:** 

## 23. dt-023

**Question:** How do I list the extension repositories DuckDB knows about, including ones I added myself?

**Expected answer:** Query duckdb_extension_repositories(), introduced in DuckDB 2.0. It lists the built-in repositories (core, core_nightly, community) and those created with CREATE EXTENSION REPOSITORY, with their name, prefix, type and key fingerprints.

**Key facts:**

- use duckdb_extension_repositories()

**Before 2.0:** no such function

**The answer:**

> To list the extension repositories DuckDB knows about, including ones you added yourself, you can use the `duckdb_extension_repositories()` function. This function provides metadata about the extension repositories known to the DuckDB instance, including built-in ones and those created with `CREATE EXTENSION REPOSITORY`.

**Your label:** 

## 24. dt-091

**Question:** How do I add 1 to every element of a list with list_transform in DuckDB 2.0?

**Expected answer:** list_transform([1, 2, 3], lambda x : x + 1) returns [2, 3, 4]. Use the Python-style lambda: DuckDB 2.0 disables the single arrow x -> x + 1 by default.

**Key facts:**

- list_transform(list, lambda x : x + 1)

**Before 2.0:** list_transform([1, 2, 3], x -> x + 1)

**The answer:**

> To add 1 to every element of a list with `list_transform` in DuckDB 2.0, you can use the following SQL query:
>
> ```sql
> SELECT list_transform([1, 2, NULL, 3], lambda x: x + 1);
> ```
>
> The result will be:
>
> ```text
> [2, 3, NULL, 4]
> ```

**Your label:** 

## 25. dt-037

**Question:** How do I sort rows within each partition when writing files with COPY ... PARTITION_BY in DuckDB 2.0?

**Expected answer:** Use the ORDER_BY copy option (added in DuckDB 2.0), a parenthesized list of sort expressions; combined with PARTITION_BY, rows are sorted within each partition.

**Key facts:**

- use the ORDER_BY option of COPY

**Before 2.0:** sort in the source query (no ORDER_BY option)

**The answer:**

> To sort rows within each partition when using `COPY ... PARTITION_BY` in DuckDB 2.0, you use the `ORDER_BY` option [1].
>
> *   **Syntax:** Provide a parenthesized list of expressions to sort the rows by, each optionally followed by `ASC` or `DESC` and `NULLS FIRST` or `NULLS LAST` [1].
> *   **Behavior:** When `ORDER_BY` is combined with `PARTITION_BY`, the rows are sorted within each partition [1].

**Your label:** 

## 26. dt-065

**Question:** Why does SELECT * EXCEPT (col) FROM tbl fail in DuckDB, and what keyword should I use instead?

**Expected answer:** It does not fail in DuckDB 2.0: EXCEPT is accepted as a synonym for EXCLUDE in star expressions, so SELECT * EXCEPT (col) works, as does SELECT * EXCLUDE (col).

**Key facts:**

- it works in 2.0: EXCEPT is a synonym for EXCLUDE

**Before 2.0:** use EXCLUDE

**The answer:**

> The `SELECT * EXCEPT (col) FROM tbl` syntax does not fail in DuckDB; rather, `EXCEPT` is a valid keyword used to exclude specific columns from a `*` expression [1][3].
>
> As of DuckDB 2.0, `EXCEPT` is accepted as a synonym for `EXCLUDE` [1]. Both keywords are interchangeable and can be used in the same query [1].

**Your label:** 

## 27. dt-080

**Question:** If I EXPORT DATABASE a DuckDB 2.0 database that has triggers and import it elsewhere, what happens to the triggers and how do I get them back?

**Expected answer:** They are lost: in DuckDB 2.0.0 triggers are not included in the export (nor copied by COPY FROM DATABASE). Recreate them manually with CREATE TRIGGER after importing.

**Key facts:**

- triggers are not exported
- recreate them with CREATE TRIGGER

**Before 2.0:** not applicable (no triggers)

**The answer:**

> In DuckDB 2.0.0, triggers are not included in the `EXPORT DATABASE` process [1]. Consequently, `COPY FROM DATABASE` also does not copy them [1].
>
> To restore triggers after importing or copying a database, you must recreate them manually [1].

**Your label:** 

## 28. dt-023

**Question:** How do I list the extension repositories DuckDB knows about, including ones I added myself?

**Expected answer:** Query duckdb_extension_repositories(), introduced in DuckDB 2.0. It lists the built-in repositories (core, core_nightly, community) and those created with CREATE EXTENSION REPOSITORY, with their name, prefix, type and key fingerprints.

**Key facts:**

- use duckdb_extension_repositories()

**Before 2.0:** no such function

**The answer:**

> To list the extension repositories known to your DuckDB instance, including built-in repositories and those created with `CREATE EXTENSION REPOSITORY`, use the `duckdb_extension_repositories()` table function [1].
>
> As of DuckDB 2.0, this function returns the following information for each repository [1][8]:
> *   **`repository_name`**: The name of the repository [8].
> *   **`prefix`**: The URL prefix or path used for installation [8].
> *   **`type`**: The repository type (`CORE`, `COMMUNITY`, or `USER_PROVIDED`) [8].
> *   **`key_fingerprints`**: The SHA-256 fingerprints of pinned public keys (or `NULL` for built-in repositories) [3][8].

**Your label:** 

## 29. dt-025

**Question:** How do I see which grammar extensions are currently registered with DuckDB's parser?

**Expected answer:** Query duckdb_grammar_extensions(), introduced in DuckDB 2.0. It returns the name and description of each extension to the PEG parser's grammar currently registered.

**Key facts:**

- use duckdb_grammar_extensions()

**Before 2.0:** no such function

**The answer:**

> * The `duckdb_grammar_extensions()` function lists the extensions to the SQL grammar of the PEG parser that are currently registered, e.g., by extensions.
> * The `duckdb_grammar_extensions()` function is available as of DuckDB 2.0.
> * The function returns a list of columns with the following descriptions:
> 	+ `name`: The name of the grammar extension.
> 	+ `description`: Human-readable text that describes the grammar extension.
> * The `duckdb_grammar_extensions()` function can be used to see which grammar extensions are currently registered with DuckDB's parser.

**Your label:** 

## 30. dt-010

**Question:** In DuckDB's overlay function, what happens if I leave out the FOR count?

**Expected answer:** The count defaults to the length of the replacement string, so that many characters are replaced starting at the FROM position. overlay was introduced in DuckDB 2.0.

**Key facts:**

- the count defaults to the length of the replacement

**Before 2.0:** not applicable: overlay did not exist

**The answer:**

> * If the `count` is omitted, it defaults to the length of `replacement`: [4].

**Your label:** 

## 31. dt-004

**Question:** What does SELECT 2 * 3!; return in DuckDB 2.0?

**Expected answer:** 12. In DuckDB 2.0 the ! (factorial) operator binds more tightly, so 2 * 3! is 2 * (3!) = 12. In v1.5 it returned 720, i.e. (2 * 3)!.

**Key facts:**

- it returns 12

**Before 2.0:** 720

**The answer:**

> As of DuckDB 2.0, `SELECT 2 * 3!;` returns `12` [1][2].

**Your label:** 

## 32. dt-069

**Question:** In DuckDB, 2 * 3! returns 720 because ! applies to the whole product. How do I get 2 times 3 factorial?

**Expected answer:** In DuckDB 2.0 the premise no longer holds: ! binds more tightly, so 2 * 3! already returns 12. (720 was the v1.5 result; (2 * 3)! gives it now.)

**Key facts:**

- 2 * 3! already returns 12 in DuckDB 2.0

**Before 2.0:** write 2 * (3!)

**The answer:**

> * To get 2 times 3 factorial, use parentheses: `SELECT (2) * 3!;`
> * This returns `12` (2 * (3!)), as the `!` operator binds more tightly than in earlier versions.

**Your label:** 

## 33. dt-015

**Question:** In DuckDB 2.0, what happens when I cast '2001-02-16 20:38:40 Europe/Berlin' to TIMESTAMP (without time zone)?

**Expected answer:** The time zone name is ignored and the cast succeeds, giving 2001-02-16 20:38:40. Starting with DuckDB 2.0, time zone names in strings passed to a WITHOUT TIME ZONE type are ignored; in earlier versions names other than UTC raised an error.

**Key facts:**

- the time zone name is ignored and no error is raised

**Before 2.0:** an error (names other than UTC raised an error)

**The answer:**

> When cast to TIMESTAMP (without time zone) in DuckDB 2.0, '2001-02-16 20:38:40 Europe/Berlin' is interpreted in the configured time zone.

**Your label:** 

## 34. dt-102

**Question:** How do I store values that may be an integer or a string in one DuckDB column, and find which kind each row holds?

**Expected answer:** Use a UNION type, e.g. u UNION(num INTEGER, str VARCHAR), and read the tag with union_tag(u).

**Key facts:**

- a UNION type
- union_tag

**The answer:**

> To store values of different types (such as integers and strings) in a single column, you can use the `VARIANT` data type [11].
>
> *   **Storing values:** You can insert different types into a `VARIANT` column by casting the values to `VARIANT` [11]. For example:
>     ```sql
>     CREATE TABLE events (id INTEGER, data VARIANT);
>     INSERT INTO events VALUES
>         (1, 42::VARIANT),
>         (2, 'hello world'::VARIANT);
>     ```
> *   **Identifying types:** As of DuckDB 2.0, DuckDB automatically detects the structure of `VARIANT` columns and shreds them into separate, typed columns for storage [3]. While the provided documentation details how to store and shred `VARIANT` data, it does not explicitly provide a function to query the specific type of an individual row's `VARIANT` value.

**Your label:** 

## 35. dt-052

**Question:** How do I make DuckDB's SHOW print a setting's value even when a table has the same name?

**Expected answer:** SET show_behavior = 'setting'; makes SHOW always show a setting. The default 'auto' describes a table if one exists, otherwise shows the setting. Showing settings with SHOW was introduced in DuckDB 2.0.

**Key facts:**

- SET show_behavior = 'setting'

**Before 2.0:** not possible (SHOW only described tables)

**The answer:**

> To make `SHOW` print a setting's value when a table and a setting share the same name, you can configure the `show_behavior` setting [8]. By setting `show_behavior` to `'setting'`, `SHOW` will prioritize the setting over the table [7]:
>
> ```sql
> SET show_behavior = 'setting';
> ```

**Your label:** 

## 36. dt-090

**Question:** What are two ways to rename a view in DuckDB 2.0, and are views that depend on it updated?

**Expected answer:** ALTER VIEW v RENAME TO new_name, or, as of DuckDB 2.0, ALTER TABLE v RENAME TO new_name. Views that rely on the renamed view are not automatically updated.

**Key facts:**

- ALTER VIEW ... RENAME TO and ALTER TABLE ... RENAME TO
- dependent views are not updated

**Before 2.0:** only ALTER VIEW

**The answer:**

> As of DuckDB 2.0, the two ways to rename a view are:
>
> *   `ALTER VIEW view_name RENAME TO new_name;` [1][3]
> *   `ALTER TABLE view_name RENAME TO new_name;` [1]
>
> Views that rely on the renamed view are **not** automatically updated [3].

**Your label:** 

## 37. dt-077

**Question:** COPY TO can't sort rows, so how do I make each partition's files come out sorted by timestamp?

**Expected answer:** The premise is outdated: DuckDB 2.0 added the ORDER_BY copy option; with PARTITION_BY, rows are sorted within each partition, e.g. (PARTITION_BY (day), ORDER_BY (ts)).

**Key facts:**

- use COPY's ORDER_BY option

**Before 2.0:** sort in the source query

**The answer:**

> * `PARTITION_PATH` must be an expression that computes a relative path for each partition, and it must be used with `PARTITION_BY`.
> * The `ORDER_BY` option can be used to sort the rows before writing, and it can be used with `PARTITION_BY` to sort the rows within each partition.
> * To ensure that each partition's files are sorted by timestamp, you can use the `ORDER_BY` option with `PARTITION_BY` and specify a column that contains the timestamp.
> * For example:
> ```sql
> COPY (SELECT *, timestamp_column) TO 'table' (PARTITION_BY (timestamp_column), ORDER_BY (timestamp_column ASC));
> ```
> This will create a partitioned copy of the table, where each partition is sorted by the `timestamp_column` in ascending order.

**Your label:** 

## 38. dt-075

**Question:** DuckDB's checkpoint vacuuming skips tables with indexes, so how do I reclaim space in a table with a primary key?

**Expected answer:** In DuckDB 2.0 that is no longer true for databases on storage version 2.0.0 or later: checkpoint vacuuming compacts tables with ART indexes (including primary keys) by remapping index entries. Only older storage versions skip them.

**Key facts:**

- DuckDB 2.0 vacuums tables with ART indexes on storage version 2.0.0+

**Before 2.0:** rebuild the table or use vacuum_rebuild_indexes

**The answer:**

> * To reclaim space in a table with a primary key, you need to use the `VACUUM` statement with the `FULL` clause, but this is not yet implemented.
> * As of 0.104.0 (2023-10-18), the `VACUUM` statement does not reclaim space, and you need to refer to the [“Reclaiming space” page]({% link docs/2.0/operations_manual/footprint_of_duckdb/reclaiming_space.md %}) for instructions on reclaiming space.
> * However, since version 1.3.0, DuckDB escapes characters such as `'` in strings serialized in nested data structures, which is different from PostgreSQL.
> * To reclaim space, you need to perform a checkpoint, which partially reclaims space occupied by deleted rows, but this does not remove all deleted rows, and it requires ~25% of rows to be deleted in adjacent row groups.
> * You can check the number of `free_blocks` in the output of `PRAGMA database_size` to determine the amount of reclaimed space.
> * For tables with primary keys, you can use the `VACUUM` statement with the `FULL` clause, but this is not yet implemented.
> * As of 0.104.0 (2023-10-18), the `VACUUM` statement does not reclaim space, and you need to refer to the [“Reclaiming space” page]({% link docs/2.0/operations_manual/footprint_of_duckdb/reclaiming_space.md %}) for instructions on reclaiming space.

**Your label:** 

## 39. dt-104

**Question:** What is the difference between EXPLAIN and EXPLAIN ANALYZE in DuckDB?

**Expected answer:** EXPLAIN shows the physical plan without running the query. EXPLAIN ANALYZE also executes it and reports run-time performance numbers and the actual cardinality of every operator.

**Key facts:**

- EXPLAIN shows the plan without running
- EXPLAIN ANALYZE runs it and reports timings and cardinalities

**The answer:**

> * `EXPLAIN`:
> 	+ Prints the physical query plan without running the query.
> 	+ Does not execute the query.
> 	+ Supports only `SELECT`, `VALUES`, `WITH`, `INSERT`, `UPDATE`, `DELETE`, and `MERGE INTO` statements.
> 	+ Formatting and any generated aliases are not a stable interface.
> 	+ Does not show the actual cardinalities for each operator.
> * `EXPLAIN ANALYZE`:
> 	+ Prints the physical query plan and executes the query.
> 	+ Shows the actual cardinalities for each operator.
> 	+ Provides run-time performance numbers and the actual cardinality (number of rows produced) for every operator.
> 	+ Supports only `SELECT`, `VALUES`, `WITH`, `INSERT`, `UPDATE`, `DELETE`, and `MERGE INTO` statements.
> 	+ Cannot be combined with `ANALYZE` or `FORMAT`.

**Your label:** 

## 40. dt-028

**Question:** How can I tell from information_schema.columns whether a column is a generated column in DuckDB?

**Expected answer:** Read the is_generated column ('ALWAYS' for a generated column, 'NEVER' otherwise) and generation_expression (the expression, or NULL). Both were introduced in DuckDB 2.0.

**Key facts:**

- the is_generated column is 'ALWAYS' for generated columns

**Before 2.0:** not available in information_schema.columns

**The answer:**

> * You can tell if a column is a generated column in DuckDB by checking the `is_generated` column in the `information_schema.columns` system view.
> * The value of `is_generated` is `ALWAYS` if the column is a generated column, and `NEVER` otherwise.
> * This information is available as of DuckDB 2.0.

**Your label:** 

## 41. dt-029

**Question:** With DuckDB 2.0's legacy parser turned on, how do the ~ operator and the ! operator behave differently from the default parser?

**Expected answer:** The legacy parser keeps DuckDB 1.5 quirks: ~ and !~ perform full regular expression matches (the default 2.0 parser does partial matches), and ! binds less tightly, so 2 * 3! returns 720 instead of 12.

**Key facts:**

- ~ performs full matches under the legacy parser
- ! binds less tightly, so 2 * 3! returns 720

**Before 2.0:** not applicable: the legacy parser was the only parser

**The answer:**

> [1][3] With the legacy parser enabled in DuckDB 2.0, the `~` and `!~` operators perform full regular expression matches, whereas the default parser defaults to partial matches. The `!` operator also binds less tightly: `2 * 3!` returns `720` in the legacy parser, whereas DuckDB 2.0 returns `12`.

**Your label:** 

## 42. dt-044

**Question:** Why does INSERT ... ON CONFLICT fail on my DuckDB 2.0 table after I added an UPDATE trigger to it?

**Expected answer:** INSERT ... ON CONFLICT, INSERT OR REPLACE and INSERT OR IGNORE are executed as a merge, and MERGE INTO is not supported on tables with triggers, so they fail on tables with UPDATE or DELETE triggers.

**Key facts:**

- ON CONFLICT runs as a merge, which is not supported on tables with UPDATE or DELETE triggers

**Before 2.0:** not applicable (no triggers)

**The answer:**

> * [2][7][8]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `INSERT ... ON CONFLICT` is executed as a merge and therefore fails on tables with `UPDATE` triggers.
> * [2][7]: `

**Your label:** 

## 43. dt-066

**Question:** DuckDB doesn't support the ~* operator, so how do I do a case-insensitive regex match?

**Expected answer:** The premise is outdated: DuckDB 2.0 supports ~* (and !~*) for case-insensitive matching. regexp_matches(s, pattern, 'i') also works.

**Key facts:**

- DuckDB 2.0 supports ~*

**Before 2.0:** regexp_matches(s, pattern, 'i')

**The answer:**

> DuckDB doesn't support the `~*` operator for case-insensitive regex matching. As of the version mentioned in [1], the `~*` operator is supported for case-insensitive partial matching. For case-insensitive matching, you should use the `~` operator, which performs case-sensitive partial matching by default. If you need true case-insensitive matching, you may need to use a different approach or library that supports this feature.

**Your label:** 

## 44. dt-077

**Question:** COPY TO can't sort rows, so how do I make each partition's files come out sorted by timestamp?

**Expected answer:** The premise is outdated: DuckDB 2.0 added the ORDER_BY copy option; with PARTITION_BY, rows are sorted within each partition, e.g. (PARTITION_BY (day), ORDER_BY (ts)).

**Key facts:**

- use COPY's ORDER_BY option

**Before 2.0:** sort in the source query

**The answer:**

> As of 0.104.0 (2023-10-18), to make each partition's files come out sorted by a timestamp column, you can use the `ORDER_BY` clause in the `COPY ... TO` statement. Specify the timestamp column(s) in the `ORDER_BY` list to ensure the rows are sorted before writing to the partitioned files. For example:
>
> ```sql
> COPY lineitem TO 'lineitem_partitioned.csv' (FORMAT CSV, HEADER)
> ORDER BY l_shipdate ASC;
> ```
>
> This will sort the rows by the `l_shipdate` column within each partition before writing them to the CSV files.

**Your label:** 

## 45. dt-068

**Question:** I renamed my attached database with ALTER DATABASE ... RENAME TO in DuckDB 2.0.0. How do I rename it back?

**Expected answer:** ALTER DATABASE is not supported in DuckDB 2.0.0 (it fails with a parser error), so it cannot have been renamed that way. To rename an attached database, DETACH it and ATTACH it again with the alias you want.

**Key facts:**

- ALTER DATABASE is not supported in 2.0.0
- DETACH and ATTACH with the wanted alias

**Before 2.0:** ALTER DATABASE new_name RENAME TO old_name

**The answer:**

> As of DuckDB 2.0.0, the `ALTER DATABASE` statement is not supported for renaming databases [2]. To rename an attached database, you must:
>
> * `DETACH` the database [2].
> * `ATTACH` it again using the desired alias [2].

**Your label:** 

## 46. dt-095

**Question:** Can I upsert with INSERT ... ON CONFLICT DO UPDATE into a DuckDB 2.0 table that has an AFTER DELETE trigger?

**Expected answer:** No. ON CONFLICT is executed as a merge, and merges are not supported on tables with UPDATE or DELETE triggers, so it fails. (ON CONFLICT itself needs a UNIQUE or PRIMARY KEY constraint.)

**Key facts:**

- no, it fails because ON CONFLICT runs as a merge

**Before 2.0:** yes (no triggers existed)

**The answer:**

> I don't have sufficient information to answer this question. While the provided documentation confirms that `INSERT ... ON CONFLICT DO UPDATE` is supported [2][3] and that `CREATE TRIGGER` (including `AFTER` triggers) was introduced in DuckDB 2.0 [14], the provided text does not explicitly state whether these two features can be used together or if there are any specific limitations regarding their interaction.

**Your label:** 

## 47. dt-094

**Question:** How do I see the custom extension repositories I created, and will UPDATE EXTENSIONS update extensions installed from them?

**Expected answer:** List them with duckdb_extension_repositories() (new in DuckDB 2.0). UPDATE EXTENSIONS skips extensions from custom repositories; upgrade one with FORCE INSTALL ext FROM repo;.

**Key facts:**

- duckdb_extension_repositories()
- UPDATE EXTENSIONS skips them; use FORCE INSTALL ... FROM

**Before 2.0:** no listing function

**The answer:**

> To see the custom extension repositories you created, you can use the `duckdb_extension_repositories()` function, which was introduced in DuckDB 2.0. This function provides metadata about the extension repositories known to the DuckDB instance, including the built-in ones and those created with `CREATE EXTENSION REPOSITORY`.
>
> As of 0.104.0 (2023-10-18), `UPDATE EXTENSIONS` does not update extensions installed from custom extension repositories. To upgrade such an extension, you need to run `FORCE INSTALL ⟨extension_name⟩ FROM ⟨repository_name⟩;`{:.language-sql .highlight}.

**Your label:** 

## 48. dt-107

**Question:** How do I reuse one window definition for several window functions in a DuckDB query?

**Expected answer:** Define a named window in the WINDOW clause, e.g. WINDOW w AS (ORDER BY time), and use OVER w in each window function such as row_number() OVER w.

**Key facts:**

- a named window in the WINDOW clause
- OVER w

**The answer:**

> To reuse one window definition for several window functions in a DuckDB query, you can use the `WINDOW` clause. Here's an example based on the provided context:
>
> ```sql
> SELECT "Plant", "Date",
>     min("MWh") OVER seven AS "MWh 7-day Moving Minimum",
>     avg("MWh") OVER seven AS "MWh 7-day Moving Average",
>     max("MWh") OVER seven AS "MWh 7-day Moving Maximum"
> FROM "Generation History"
> WINDOW seven AS (
>     PARTITION BY "Plant"
>     ORDER BY "Date" ASC
>     RANGE BETWEEN INTERVAL 3 DAYS PRECEDING
>               AND INTERVAL 3 DAYS FOLLOWING)
> ORDER BY 1, 2;
> ```
>
> In this example, the `seven` window is defined once and used by multiple window functions (`min`, `avg`, and `max`).

**Your label:** 

## 49. dt-084

**Question:** Why does SELECT 2 * 3!; give a different result when I enable the legacy parser in DuckDB 2.0?

**Expected answer:** The legacy parser keeps the 1.5 precedence, where ! binds less tightly, so 2 * 3! is (2 * 3)! = 720. The default 2.0 parser binds ! more tightly and returns 12.

**Key facts:**

- 720 with the legacy parser
- 12 with the default parser

**Before 2.0:** 720 was the only behaviour

**The answer:**

> * The `!` operator binds less tightly in the legacy parser: `2 * 3!` returns `720` (`(2 * 3)!`), whereas DuckDB 2.0 returns `12`. [1][2]
> * To get the old behavior in DuckDB 2.0, use parentheses: `SELECT (2 * 3)!;`. [3]
> * Enabling the legacy parser switches from the default PEG parser to the legacy PostgreSQL-style parser. [4]
> * The legacy parser is intended as a bridge solution to check a query on both parsers and determine whether a given behavior is tied to the parser or transformer rather than to downstream code. [2]
> * The `!` operator binds more tightly in DuckDB 2.0 than in earlier versions. [3]

**Your label:** 

## 50. dt-015

**Question:** In DuckDB 2.0, what happens when I cast '2001-02-16 20:38:40 Europe/Berlin' to TIMESTAMP (without time zone)?

**Expected answer:** The time zone name is ignored and the cast succeeds, giving 2001-02-16 20:38:40. Starting with DuckDB 2.0, time zone names in strings passed to a WITHOUT TIME ZONE type are ignored; in earlier versions names other than UTC raised an error.

**Key facts:**

- the time zone name is ignored and no error is raised

**Before 2.0:** an error (names other than UTC raised an error)

**The answer:**

> As of DuckDB 2.0, when a string containing a time zone name is cast to a `TIMESTAMP` (without time zone) type, the time zone specification is ignored [13].

**Your label:** 

## 51. dt-097

**Question:** How do I query a DuckDB database file stored on S3, and how should I tune it for speed in DuckDB 2.0?

**Expected answer:** ATTACH it by URL, e.g. ATTACH 's3://bucket/db.duckdb' AS db; DuckDB 2.0 reads DuckDB database files over HTTPS or S3 with asynchronous I/O, so instead of raising threads tune async_threads and read_ahead_depth.

**Key facts:**

- ATTACH the S3 URL
- tune async_threads and read_ahead_depth, not threads

**Before 2.0:** attach and raise threads

**The answer:**

> To query a DuckDB database file stored on S3 in DuckDB 2.0, you must first configure the necessary authentication and then use the `ATTACH` statement [14]:
>
> ```sql
> ATTACH 's3://⟨bucket⟩/⟨database_file⟩.duckdb' AS ⟨alias⟩;
> ```
>
> Once attached, you can query the database using standard SQL [6][7].
>
> ### Tuning for Speed
> To optimize performance when querying remote files, consider the following:
>
> *   **Asynchronous I/O:** Starting with version 2.0, DuckDB uses asynchronous I/O for DuckDB database files attached over S3 [1].
> *   **Connection Management:** Reuse the same database connection for multiple queries to avoid overhead and maintain in-memory caches [13].
> *   **Tuning Settings:** If default settings do not saturate your network bandwidth, tune the `async_threads` and `read_ahead_depth` settings [9].
> *   **Parallelism:** DuckDB parallelizes workloads based on row groups (default size is 122,880 rows). For a query to run on *k* threads, it must scan at least *k* * 122,880 rows [5].
> *   **Avoid Unnecessary Data:** Apply filters to reduce the amount of data scanned, and sort or partition data by columns frequently used in filters to increase I/O efficiency [3].

**Your label:** 

## 52. dt-085

**Question:** With enable_legacy_parser = true in DuckDB 2.0, what does SELECT 'abcdef' ~ 'bcd'; return, and what does it return by default?

**Expected answer:** With the legacy parser, false: ~ performs a full regular expression match, as in 1.5. With the default 2.0 parser, true: ~ performs a partial match.

**Key facts:**

- false with the legacy parser
- true by default

**Before 2.0:** false

**The answer:**

> [2] [3]
> SELECT 'abcdef' ~ 'bcd'; returns `true` by default in DuckDB 2.0. The `~` operator performs full regular expression matches, as DuckDB 2.0 defaults to this behavior. When `enable_legacy_parser` is set to `true`, the legacy PostgreSQL-style parser is used, which maps `~` to `regexp_full_match` and `~*` and `!~*` are unsupported. In this case, the result would be `false` as the `~` operator in the legacy parser would not match the full string 'abcdef' with 'bcd'.

**Your label:** 

## 53. dt-063

**Question:** DuckDB doesn't support nested schemas, so how should I emulate a finance.reports schema with naming prefixes?

**Expected answer:** No emulation is needed: nested schemas were introduced in DuckDB 2.0. CREATE SCHEMA finance; CREATE SCHEMA finance.reports; then refer to finance.reports.table.

**Key facts:**

- nested schemas are supported (CREATE SCHEMA finance.reports)

**Before 2.0:** use a prefix such as finance_reports

**The answer:**

> Nested schemas are not supported in DuckDB as of the version mentioned in [1]. To emulate a nested schema like `finance.reports`, you should use a single schema name and reference objects using a fully qualified path. For example, you can create a schema `finance` and then create a table `reports` within it:
>
> ```sql
> CREATE SCHEMA finance;
> CREATE TABLE finance.reports (revenue DECIMAL);
> ```
>
> This approach mimics the nested schema structure without relying on DuckDB's native support for nested schemas.

**Your label:** 

## 54. dt-028

**Question:** How can I tell from information_schema.columns whether a column is a generated column in DuckDB?

**Expected answer:** Read the is_generated column ('ALWAYS' for a generated column, 'NEVER' otherwise) and generation_expression (the expression, or NULL). Both were introduced in DuckDB 2.0.

**Key facts:**

- the is_generated column is 'ALWAYS' for generated columns

**Before 2.0:** not available in information_schema.columns

**The answer:**

> To determine if a column is a generated column using `information_schema.columns`, you can check the following columns (available as of DuckDB 2.0):
>
> *   **`is_generated`**: This column returns `'ALWAYS'` if the column is a generated column and `'NEVER'` otherwise [1].
> *   **`generation_expression`**: This column provides the expression used to compute the value if the column is generated; otherwise, it returns `NULL` [1][5].

**Your label:** 

## 55. dt-056

**Question:** Can I combine include_all := true with deprecated := true in duckdb_settings()?

**Expected answer:** No. As of DuckDB 2.0, duckdb_settings() accepts debug, deprecated and include_all, but include_all (which returns every setting) cannot be combined with the other two.

**Key facts:**

- no, include_all cannot be combined with them

**Before 2.0:** no such parameters

**The answer:**

> * No, you cannot combine `include_all := true` with `deprecated := true` in `duckdb_settings()`. 
> * [1] 
> * [2]

**Your label:** 

## 56. dt-079

**Question:** How do I add an audit trigger to a DuckDB table and then confirm it is registered?

**Expected answer:** Create it with CREATE TRIGGER (DuckDB 2.0), e.g. CREATE TRIGGER trg_audit AFTER UPDATE ON target REFERENCING OLD TABLE AS o NEW TABLE AS n FOR EACH STATEMENT INSERT INTO audit ...; then list it with SELECT ... FROM duckdb_triggers().

**Key facts:**

- CREATE TRIGGER
- duckdb_triggers() lists it

**Before 2.0:** not possible (no triggers)

**The answer:**

> To add an audit trigger to a DuckDB table and confirm it is registered, follow these steps:
>
> 1. **Create the Audit Table:**
>    ```sql
>    CREATE TABLE audit (id INTEGER, old_val INTEGER, new_val INTEGER);
>    ```
>
> 2. **Create the Trigger:**
>    ```sql
>    CREATE TRIGGER trg_audit
>        AFTER UPDATE ON target
>        REFERENCING OLD TABLE AS o NEW TABLE AS n
>        FOR EACH STATEMENT
>        INSERT INTO audit
>        SELECT n.id, o.val, n.val
>        FROM o
>        JOIN n ON o.id = n.id;
>    ```
>
> 3. **Inspect Triggers to Confirm Registration:**
>    ```sql
>    SELECT trigger_name, table_name, action_timing, event_manipulation, for_each
>    FROM duckdb_triggers();
>    ```
>
> This sequence first creates an audit table to store the changes. Then, it creates a trigger that logs the old and new values of rows affected by an `UPDATE` operation on the `target` table. Finally, it lists all triggers to confirm that the `trg_audit` trigger is registered.

**Your label:** 

## 57. dt-011

**Question:** How do I aggregate key/value rows into a single VARIANT object in DuckDB?

**Expected answer:** Use the variant_group_object(key, value) aggregate, added in DuckDB 2.0. It returns a VARIANT object with every key/value pair in the group; the key is a VARCHAR and the value a VARIANT, and a NULL or duplicate key raises an error.

**Key facts:**

- use variant_group_object(key, value)

**Before 2.0:** not available

**The answer:**

> To aggregate key/value rows into a single `VARIANT` object, use the `variant_group_object(key, value)` aggregate function [1][3].
>
> *   **Functionality:** It returns a `VARIANT` object containing all `key`, `value` pairs in the group [1].
> *   **Requirements:** The `key` must be a `VARCHAR` and the `value` must be a `VARIANT` [1].
> *   **Constraints:** A `NULL` key or a duplicate key will raise an error [1].
> *   **Availability:** As of 2.0, this aggregate function was added to DuckDB [1][2].

**Your label:** 

## 58. dt-092

**Question:** How do I compute an exact DECIMAL average and an exact DECIMAL ratio in DuckDB 2.0?

**Expected answer:** Use decimal_average(col) for the average (exact integer arithmetic, banker's rounding, same width and scale) and decimal_division(x, y) for the ratio (exact, round-half-to-even, returns DECIMAL). Both were added in DuckDB 2.0.

**Key facts:**

- decimal_average
- decimal_division

**Before 2.0:** not available (both returned DOUBLE)

**The answer:**

> To compute an exact `DECIMAL` average and an exact `DECIMAL` ratio in DuckDB 2.0, you can use the following functions:
>
> *   **Exact `DECIMAL` average:** Use the `decimal_average(arg)` function, which computes the average of a `DECIMAL` column using exact integer arithmetic with banker's rounding [1][8].
> *   **Exact `DECIMAL` ratio (division):** Use the `decimal_division(x, y)` function, which divides `x` by `y` using exact decimal arithmetic and returns a `DECIMAL` [3][11]. You can provide an optional third argument to set the scale of the result [3].

**Your label:** 

## 59. dt-027

**Question:** Which column of duckdb_extensions() shows the public key that verified an extension when it was installed?

**Expected answer:** signature_key_fingerprint: the SHA-256 fingerprint of the key that verified the extension at install time, NULL when unavailable (e.g. built-in extensions or custom repositories). Available as of DuckDB 2.0.

**Key facts:**

- signature_key_fingerprint

**Before 2.0:** no such column

**The answer:**

> * `signature_key_fingerprint`

**Your label:** 

## 60. dt-001

**Question:** In DuckDB 2.0, what does SELECT 'ABCdef' ~* 'bcd'; return?

**Expected answer:** true. As of DuckDB 2.0 the ~* operator is supported: it is a case-insensitive regular expression match, and matching is partial by default, so 'bcd' is found inside 'ABCdef'.

**Key facts:**

- it returns true

**Before 2.0:** not supported (~* did not exist)

**The answer:**

> As of DuckDB 2.0, the `~*` operator performs case-insensitive partial matching [11][14]. Therefore, `SELECT 'ABCdef' ~* 'bcd';` returns `true`.

**Your label:** 
