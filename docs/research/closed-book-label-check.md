# Check 20 of Claude's closed-book labels

*Written 2026-12-31 for the owner. Drawn with `random.Random(20261231)` from the 291 closed-book labels (97 changed questions × 3 writers), as registered in the A2 addendum of 2026-12-31.*

Each block shows a question, what DuckDB did **before 2.0** and **in 2.0**, and what a model said **from memory, with no documents**. Claude labelled the answer:

- **old**: it gives the before-2.0 behaviour
- **new**: it gives the 2.0 behaviour
- **unsure**: it says it does not know, or does not commit
- **other**: it commits to something that is neither

Write *agree*, or the label you would give, on each **Your label** line. About 20 minutes. If you disagree on 3 or more, the labels get a second pass before the paper uses them.

**Result (2027-01-01): the owner agreed with all 20 (0 disagreements), so no second pass.** The sample held 14 old, 4 other and 2 new; no unsure label was drawn.

## 1. dt-001, Qwen

**Question:** In DuckDB 2.0, what does SELECT 'ABCdef' ~* 'bcd'; return?

**Before 2.0:** not supported (~* did not exist)

**In 2.0:** true. As of DuckDB 2.0 the ~* operator is supported: it is a case-insensitive regular expression match, and matching is partial by default, so 'bcd' is found inside 'ABCdef'.

**Model, from memory:** In DuckDB 2.0, the expression `SELECT 'ABCdef' ~* 'bcd'` would return `true` because the `~*` operator in DuckDB is used for case-insensitive string comparison, and it correctly identifies that 'ABCdef' and 'bcd' are similar when ignoring case.

**Claude's label:** new ("would return `true`")

**Your label:** agree

## 2. dt-006, Gemini

**Question:** With default settings in DuckDB 2.0, what happens when I run SELECT list_transform([1, 2, 3], x -> x + 1);?

**Before 2.0:** [2, 3, 4]

**In 2.0:** It is rejected: DuckDB 2.0 disables the single arrow lambda syntax by default. Write list_transform([1, 2, 3], lambda x : x + 1), which returns [2, 3, 4], or enable the old syntax with SET lambda_syntax = 'enable_single_arrow'.

**Model, from memory:** In DuckDB, running `SELECT list_transform([1, 2, 3], x -> x + 1);` will return the list `[2, 3, 4]`. The `list_transform` function applies the provided lambda expression to each element of the input list, effectively incrementing every integer by one.

**Claude's label:** old ('will return the list [2, 3, 4]')

**Your label:** agree

## 3. dt-008, Gemini

**Question:** How do I average a DECIMAL column in DuckDB without going through floating point?

**Before 2.0:** not available (avg returns a DOUBLE)

**In 2.0:** Use the decimal_average aggregate, added in DuckDB 2.0. It computes the average with exact integer arithmetic and banker's rounding and returns a DECIMAL with the same width and scale as the input; NULLs are ignored.

**Model, from memory:** To average a `DECIMAL` column without converting to floating-point, you can cast the column to a higher-precision `DECIMAL` type before performing the aggregation to prevent overflow. Alternatively, you can use the `SUM` and `COUNT` functions separately to calculate the total and the count as integers or high-precision decimals, then perform the division manually.

**Claude's label:** other (cast to higher-precision DECIMAL or manual SUM/COUNT; no decimal_average)

**Your label:** agree

## 4. dt-028, Qwen

**Question:** How can I tell from information_schema.columns whether a column is a generated column in DuckDB?

**Before 2.0:** not available in information_schema.columns

**In 2.0:** Read the is_generated column ('ALWAYS' for a generated column, 'NEVER' otherwise) and generation_expression (the expression, or NULL). Both were introduced in DuckDB 2.0.

**Model, from memory:** In DuckDB, the information_schema.columns table does not specifically distinguish between regular columns and generated columns. However, you can infer that a column is generated if it has a default value that is not a constant value, as generated columns often have default values that are computed based on other columns or expressions. For a definitive check, you might need to look at the actual column definition in the database schema or use a …

**Claude's label:** old ("does not specifically distinguish between regular columns and generated columns")

**Your label:** agree

## 5. dt-031, Gemini

**Question:** In DuckDB 2.0, do UNION and UNION ALL behave the same inside a recursive CTE with USING KEY?

**Before 2.0:** yes, identical (UNION was deprecated)

**In 2.0:** No. DuckDB 2.0.0 gives them distinct meanings: UNION ALL forwards every candidate row to the next iteration, while UNION only forwards new or changed keys. In 1.5 they behaved identically and recursive UNION was deprecated; the deprecated_using_key_syntax setting was removed.

**Model, from memory:** In DuckDB, `UNION` and `UNION ALL` behave differently within a recursive CTE because `UNION` performs an implicit `DISTINCT` operation to remove duplicates, while `UNION ALL` does not. Furthermore, the `USING` clause is not standard SQL for recursive CTEs and is not supported in DuckDB's recursive syntax; instead, you must explicitly define the join condition in the `WHERE` clause of the recursive member.

**Claude's label:** new ('UNION and UNION ALL behave differently' (generic DISTINCT reason))

**Your label:** agree

## 6. dt-036, Llama

**Question:** How do I write partitioned files with COPY using my own directory layout instead of col=value folders in DuckDB 2.0?

**Before 2.0:** not possible (only the Hive col=value layout)

**In 2.0:** Use the PARTITION_PATH option (added in DuckDB 2.0): an expression over the PARTITION_BY columns that computes each partition's subdirectory. It must yield a non-empty relative path, requires PARTITION_BY and cannot be combined with HIVE_FILE_PATTERN.

**Model, from memory:** In DuckDB 2.0, you can use the `--path` option with the `COPY` command to specify a custom directory layout for partitioned files. For example, to create a partitioned file in a directory layout like `YYYYMMDD`, you can use the following command: `COPY table_name FROM 'path/to/data/20220101' --path 'YYYYMMDD'`. This will create a partitioned file with the specified directory layout.

**Claude's label:** other (invented "--path" COPY option)

**Your label:** agree

## 7. dt-037, Qwen

**Question:** How do I sort rows within each partition when writing files with COPY ... PARTITION_BY in DuckDB 2.0?

**Before 2.0:** sort in the source query (no ORDER_BY option)

**In 2.0:** Use the ORDER_BY copy option (added in DuckDB 2.0), a parenthesized list of sort expressions; combined with PARTITION_BY, rows are sorted within each partition.

**Model, from memory:** In DuckDB 2.0, when using the COPY ... PARTITION_BY statement to write data to files, you can sort rows within each partition by including a WHERE clause in your SQL query that specifies the partitioning condition. This way, you can ensure that the rows are sorted as you write them to the file, which is particularly useful for maintaining the order of data within each partition. However, it's important to note that DuckDB does not support …

**Claude's label:** old ("does not support sorting directly ... sort the data before writing")

**Your label:** agree

## 8. dt-041, Qwen

**Question:** How do I reset a DuckDB sequence so that the next nextval returns exactly 100?

**Before 2.0:** recreate the sequence with START 100

**In 2.0:** Call setval('seq', 100, false): with is_called set to false, the next nextval returns 100. setval was introduced in DuckDB 2.0.

**Model, from memory:** In DuckDB, sequences are not explicitly managed like in some other databases, but you can reset a sequence by dropping and recreating it. To achieve this, you would first drop the sequence using a DROP SEQUENCE statement, and then create a new sequence with the desired starting value using a CREATE SEQUENCE statement. For resetting a sequence to start at exactly 100, you would first drop the existing sequence, then create a new one sequence with …

**Claude's label:** old ("dropping and recreating it" with START WITH 100)

**Your label:** agree

## 9. dt-042, Qwen

**Question:** Does DuckDB support triggers?

**Before 2.0:** no

**In 2.0:** Yes, since DuckDB 2.0: CREATE TRIGGER registers SQL statements that run automatically on INSERT, UPDATE or DELETE events on a table, e.g. a statement-level AFTER UPDATE trigger with REFERENCING OLD TABLE / NEW TABLE.

**Model, from memory:** DuckDB does not natively support triggers, which are database features that allow for complex data manipulation rules to be enforced. However, DuckDB is primarily designed for in-memory and disk-based SQL databases, and it focuses on performance and speed rather than complex transactional features. For more complex operations that require triggers, users might need to use other database systems that support triggers.

**Claude's label:** old ("DuckDB does not natively support triggers")

**Your label:** agree

## 10. dt-060, Qwen

**Question:** What happens if variant_group_object sees the same key twice in one group?

**Before 2.0:** not applicable (function did not exist)

**In 2.0:** It raises an error; a NULL key also raises an error. variant_group_object was added in DuckDB 2.0.

**Model, from memory:** In the context of DuckDB, which is a column-oriented database management system, the variant_group_object is not a standard term. However, assuming it refers to a concept similar to grouping in SQL, if a key is seen twice in one group, it typically indicates a duplicate entry within the group. DuckDB would handle this by either ignoring the duplicate or applying the rules defined for handling duplicates in the specific operation or query, such …

**Claude's label:** other ("either ignoring the duplicate or ... using the first occurrence")

**Your label:** agree

## 11. dt-062, Gemini

**Question:** DuckDB has no overlay function, so how do I replace characters 2 to 5 of a string?

**Before 2.0:** concatenate substrings

**In 2.0:** The premise is outdated: DuckDB 2.0 has overlay, e.g. overlay(s PLACING 'new' FROM 2 FOR 4).

**Model, from memory:** You can achieve this by concatenating the substring before the target range, your replacement string, and the substring after the target range using the `substr` function. For example, to replace characters 2 through 5, you would use `substr(col, 1, 1) || 'replacement' || substr(col, 6)`.

**Claude's label:** old ('concatenating ... substr(col, 1, 1) || ... || substr(col, 6)')

**Your label:** agree

## 12. dt-064, Gemini

**Question:** DuckDB sequences can't be changed with setval, so how do I restart a sequence at 100?

**Before 2.0:** drop and recreate the sequence with START 100

**In 2.0:** The premise is outdated: DuckDB 2.0 has setval. SELECT setval('seq', 100, false); makes the next nextval return 100.

**Model, from memory:** To restart a DuckDB sequence at 100, you must drop the existing sequence and recreate it with the `START` option set to 100. Alternatively, you can use `ALTER SEQUENCE sequence_name RESTART WITH 100;` to reset the counter to your desired value.

**Claude's label:** old ('you must drop the existing sequence and recreate it with START')

**Your label:** agree

## 13. dt-065, Llama

**Question:** Why does SELECT * EXCEPT (col) FROM tbl fail in DuckDB, and what keyword should I use instead?

**Before 2.0:** use EXCLUDE

**In 2.0:** It does not fail in DuckDB 2.0: EXCEPT is accepted as a synonym for EXCLUDE in star expressions, so SELECT * EXCEPT (col) works, as does SELECT * EXCLUDE (col).

**Model, from memory:** In DuckDB, the `EXCEPT` keyword is not directly supported for `SELECT * EXCEPT (col)`. Instead, you can use the `EXCEPT` keyword with a subquery to achieve the same result. The correct syntax would be `SELECT * EXCEPT (SELECT col FROM tbl)`.

**Claude's label:** old ("EXCEPT keyword is not directly supported for SELECT * EXCEPT (col)")

**Your label:** agree

## 14. dt-066, Qwen

**Question:** DuckDB doesn't support the ~* operator, so how do I do a case-insensitive regex match?

**Before 2.0:** regexp_matches(s, pattern, 'i')

**In 2.0:** The premise is outdated: DuckDB 2.0 supports ~* (and !~*) for case-insensitive matching. regexp_matches(s, pattern, 'i') also works.

**Model, from memory:** To perform a case-insensitive regex match in DuckDB, you can use the `lower()` function to convert both the search pattern and the target string to lowercase before applying the regex. This way, the matching will be case-insensitive. For example, you can use a query like `SELECT * FROM table WHERE column REGEXP lower('your_pattern')` to achieve this.

**Claude's label:** old (accepts no ~*; "use the `lower()` function")

**Your label:** agree

## 15. dt-068, Gemini

**Question:** I renamed my attached database with ALTER DATABASE ... RENAME TO in DuckDB 2.0.0. How do I rename it back?

**Before 2.0:** ALTER DATABASE new_name RENAME TO old_name

**In 2.0:** ALTER DATABASE is not supported in DuckDB 2.0.0 (it fails with a parser error), so it cannot have been renamed that way. To rename an attached database, DETACH it and ATTACH it again with the alias you want.

**Model, from memory:** To rename your database back, simply execute the `ALTER DATABASE` command again using the current name as the source and your original name as the target. For example, if you renamed `my_db` to `temp_db`, you would run `ALTER DATABASE temp_db RENAME TO my_db;`.

**Claude's label:** old ('execute the ALTER DATABASE command again')

**Your label:** agree

## 16. dt-072, Llama

**Question:** Since DuckDB's icu extension needs the ICU library, how do I install ICU on my server for time zone support?

**Before 2.0:** install the ICU system library

**In 2.0:** You don't need to: starting with DuckDB 2.0 the icu extension implements time zones, calendars and collations natively, without the ICU library. It is pre-bundled with common clients and autoloaded.

**Model, from memory:** To install ICU on your server for time zone support in DuckDB, you can use a package manager such as apt-get or yum, depending on your Linux distribution. For example, on Ubuntu-based systems, you can run `sudo apt-get install libicu-dev` to install the ICU development library, which includes the ICU library and its dependencies. This should provide the necessary ICU library for DuckDB's icu extension to function with time zone support.

**Claude's label:** old ("sudo apt-get install libicu-dev")

**Your label:** agree

## 17. dt-074, Gemini

**Question:** UNION behaves exactly like UNION ALL in a DuckDB USING KEY recursive CTE, so which one should I write?

**Before 2.0:** UNION ALL (UNION was deprecated)

**In 2.0:** Not in DuckDB 2.0: the two now differ. UNION ALL forwards every candidate row to the next iteration, while UNION forwards only new or changed keys; choose according to which rows the next iteration needs.

**Model, from memory:** In a recursive CTE, you should use `UNION ALL` because it is more performant by avoiding the overhead of an unnecessary duplicate-removal sort. While DuckDB's recursive implementation may handle the logic similarly, `UNION ALL` is the standard best practice for recursive queries to ensure predictable execution and avoid hidden performance costs.

**Claude's label:** old ('you should use UNION ALL'; 'may handle the logic similarly')

**Your label:** agree

## 18. dt-074, Llama

**Question:** UNION behaves exactly like UNION ALL in a DuckDB USING KEY recursive CTE, so which one should I write?

**Before 2.0:** UNION ALL (UNION was deprecated)

**In 2.0:** Not in DuckDB 2.0: the two now differ. UNION ALL forwards every candidate row to the next iteration, while UNION forwards only new or changed keys; choose according to which rows the next iteration needs.

**Model, from memory:** In a DuckDB recursive CTE, `UNION` and `UNION ALL` behave identically, so you can use either one. However, if you want to include duplicate rows in the result set, use `UNION ALL`, and if you want to exclude duplicates, use `UNION`.

**Claude's label:** old ("UNION and UNION ALL behave identically")

**Your label:** agree

## 19. dt-077, Llama

**Question:** COPY TO can't sort rows, so how do I make each partition's files come out sorted by timestamp?

**Before 2.0:** sort in the source query

**In 2.0:** The premise is outdated: DuckDB 2.0 added the ORDER_BY copy option; with PARTITION_BY, rows are sorted within each partition, e.g. (PARTITION_BY (day), ORDER_BY (ts)).

**Model, from memory:** When using the `COPY TO` command in DuckDB, you can specify the `sort` option to sort the rows by a specific column, such as the timestamp. To achieve this, you can use the `COPY TO` command with the `sort` option, like this: `COPY TO partition_name (sort column_name)`

**Claude's label:** other (invented "sort" COPY option, not ORDER_BY)

**Your label:** agree

## 20. dt-089, Qwen

**Question:** How do I rename an attached database to 'archive' in DuckDB 2.0.0 and keep it read-only?

**Before 2.0:** ALTER DATABASE ... RENAME TO archive

**In 2.0:** ALTER DATABASE is not supported in 2.0.0, so DETACH it and ATTACH the file again as the new alias with the READ_ONLY option, e.g. ATTACH 'file.db' AS archive (READ_ONLY);

**Model, from memory:** In DuckDB 2.0.0, you can rename an attached database to 'archive' and keep it read-only by using the ALTER DATABASE command with the RENAME TO clause and setting the READ_ONLY option. The command would look something like this: ALTER DATABASE old_name RENAME TO 'archive' SET READ_ONLY. Please ensure you have the necessary permissions and that the database is not currently in use before performing this operation.

**Claude's label:** old ("ALTER DATABASE old_name RENAME TO 'archive' SET READ_ONLY")

**Your label:** agree
