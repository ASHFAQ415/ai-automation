# 07 - Databases (GATE 2027 CS)

**Weight:** about 7.5 marks (roughly 4-5 questions). Normalization, SQL, transactions and B+ trees give most marks.
**Official 2027 syllabus (unchanged from 2026):** *ER-model. Relational model: relational algebra, tuple calculus, SQL. Integrity constraints, normal forms. File organization, indexing (e.g., B and B+ trees). Transactions and concurrency control.*

## Contents
0. Textbooks and resources
1. Data models and ER model
2. Relational model and integrity constraints
3. Relational algebra
4. Tuple relational calculus
5. SQL
6. Functional dependencies and normalization
7. Transactions and concurrency control
8. Recovery (brief)
9. File organization and indexing
10. Formula sheet and traps
11. Practice problems with solutions
12. Study plan

---

# 0. Textbooks and resources

| Purpose | Resource |
|---|---|
| Standard text | *Database System Concepts* - Silberschatz, Korth, Sudarshan (the "sailboat book"); the main GATE reference |
| Alternative | *Fundamentals of Database Systems* - Elmasri and Navathe; *Database Management Systems* - Raghu Ramakrishnan and Gehrke |
| Free video | NPTEL Database Management Systems (IIT Kharagpur, IIT Madras); Stanford Jennifer Widom DB course; CMU 15-445 |
| Practice | GATE Overflow DBMS section; practise SQL on SQLite or PostgreSQL |
| Notes | PrepWiser DB revision notes, GATEiit DB topics (ER 5 PYQs, relational model/SQL 23 PYQs, indexing 10 PYQs), IAE Academy, GATE CS Mastery normal-form notes, Gyanastra, GATE Smashers class notes |

The five topics listed in 2027 are ER model; relational model with algebra, calculus and SQL; integrity constraints and normal forms; file organization and indexing; transactions and concurrency control. Normalization is the single largest sub-topic by question count, followed by SQL and relational algebra.

---

# 1. DATA MODELS AND THE ER MODEL

## 1.1 DBMS basics
- **Database**, **DBMS**, **data independence:** *physical* (change storage without changing the logical schema) and *logical* (change the logical schema without changing application views).
- **Three-schema architecture:** external (views), conceptual (logical), internal (physical).
- **Schema** (the design, rarely changes) vs **instance** (data at a moment).
- Languages: **DDL** (CREATE, ALTER, DROP), **DML** (SELECT, INSERT, UPDATE, DELETE), **DCL** (GRANT, REVOKE), **TCL** (COMMIT, ROLLBACK, SAVEPOINT).
- Advantages over file systems: reduced redundancy, integrity, concurrency control, security, recovery.

## 1.2 ER model
- **Entity** (distinguishable object), **entity set**; **attribute** types: simple/composite, single-valued/multivalued, derived, key attribute. **Relationship** and relationship set; **degree** (binary, ternary).
- **Weak entity set:** no key of its own; identified by a **strong (owner) entity** plus a **partial key (discriminator)**; connected through an **identifying relationship**; total participation of the weak entity.
- **Cardinality ratios:** 1:1, 1:N, N:1, M:N. **Participation:** total (double line, every entity participates) vs partial.
- **Generalization/specialization**, **aggregation**, ISA hierarchy (disjoint/overlapping, total/partial).

## 1.3 ER to relational mapping (tables count: very common)
| ER element | Relational mapping |
|---|---|
| Strong entity | one table with its attributes; key = primary key |
| Composite attribute | flatten into simple attributes |
| Multivalued attribute | **separate table** (entity key + the attribute) |
| Weak entity | table with partial key + owner's key (composite primary key) and a foreign key to the owner |
| 1:1 relationship | merge into either side (prefer the side with total participation); a separate table is unnecessary |
| 1:N relationship | put the **foreign key on the N side** (no separate table) |
| M:N relationship | **separate table** with both keys (composite primary key) + relationship attributes |
| Ternary relationship | separate table with all three keys |

- **Minimum number of tables** for an ER diagram: entity sets + multivalued attributes + M:N relationships + ternary relationships; 1:1 and 1:N are absorbed (so the count excludes them).
- Example: entities A, B, C; A-B is M:N, B-C is 1:N, and A has one multivalued attribute: tables = 3 (entities) + 1 (M:N) + 1 (multivalued) = 5.
- **Minimum tables with total participation on both sides of a 1:1:** can merge to one table (two entities become one table).

---

# 2. RELATIONAL MODEL AND INTEGRITY CONSTRAINTS

## 2.1 Terminology
- **Relation** = table; **tuple** = row; **attribute** = column; **domain**; **degree** = number of attributes; **cardinality** = number of tuples. A relation is a **set** of tuples (no duplicates, order irrelevant) in the pure model; SQL tables are **multisets (bags)**.
- **Super key:** attribute set that uniquely identifies tuples. **Candidate key:** minimal super key. **Primary key:** chosen candidate key (not null). **Alternate key:** other candidates. **Foreign key:** attribute(s) referencing a primary (or candidate) key in another (or the same) relation.
- **Prime attribute:** member of some candidate key.

## 2.2 Integrity constraints
- **Domain constraints**, **entity integrity** (primary key not NULL), **referential integrity** (a foreign key value must match an existing primary key value or be NULL), **key constraints**, **NOT NULL**, **CHECK**, **UNIQUE** (allows NULLs).
- **Referential actions** when the referenced row is deleted/updated: `NO ACTION/RESTRICT` (reject), `CASCADE` (propagate), `SET NULL`, `SET DEFAULT`.
- A foreign key may reference its own table (e.g. employee -> manager).
- Inserting into the **referenced** table never violates referential integrity; deleting from the **referenced** table and inserting/updating in the **referencing** table can.
- **Number of super keys:** if a relation with n attributes has a single candidate key of k attributes: \( 2^{n-k} \) super keys. If every attribute is a candidate key (n single-attribute candidate keys): \( 2^n-1 \) super keys.
- **Maximum number of super keys** of an n-attribute relation: \( 2^n-1 \) (every non-empty subset is a super key).
- **Number of candidate keys is at most** \( \binom{n}{\lfloor n/2\rfloor} \) (an antichain of subsets).

## 2.3 NULLs and three-valued logic
- NULL means unknown/missing. Comparisons with NULL give **UNKNOWN**: `NULL = NULL` is unknown, not true. Use `IS NULL`.
- Truth tables: `TRUE AND UNKNOWN = UNKNOWN`; `FALSE AND UNKNOWN = FALSE`; `TRUE OR UNKNOWN = TRUE`; `NOT UNKNOWN = UNKNOWN`. A `WHERE` clause keeps only rows where the condition is **TRUE**.
- Aggregates (`SUM`, `AVG`, `MIN`, `MAX`, `COUNT(col)`) **ignore NULLs**; `COUNT(*)` counts all rows. `GROUP BY` treats NULLs as one group. `DISTINCT` treats NULLs as equal.
- `x NOT IN (subquery)` returns no rows if the subquery contains NULL (since the comparison becomes UNKNOWN); a frequent trap.

---

# 3. RELATIONAL ALGEBRA

## 3.1 Operators
| Operator | Symbol | Meaning |
|---|---|---|
| Selection | \( \sigma_{\theta}(R) \) | rows satisfying \( \theta \) |
| Projection | \( \pi_{A}(R) \) | chosen columns; removes duplicates (set semantics) |
| Union | \( R\cup S \) | union-compatible relations |
| Set difference | \( R-S \) | |
| Intersection | \( R\cap S \) | \( R-(R-S) \) |
| Cartesian product | \( R\times S \) | all pairs |
| Rename | \( \rho \) | |
| Natural join | \( R\bowtie S \) | equality on common attributes; common attributes appear once |
| Theta join | \( R\bowtie_\theta S \) | \( \sigma_\theta(R\times S) \) |
| Equi-join | | theta join with equality |
| Division | \( R\div S \) | tuples of R's extra attributes associated with **every** tuple of S |
| Outer joins | left, right, full | keep unmatched tuples, padding with NULL |

- **Basic (fundamental) operators:** select, project, union, difference, Cartesian product, rename. Others (join, intersection, division) can be derived.
- **Division:** \( R(A,B)\div S(B) \) = \( \pi_A(R)-\pi_A((\pi_A(R)\times S)-R) \). Typical use: "students who took **all** courses".
- **Sizes:** for relations with \( m \) and \( n \) tuples:
  - \( |R\times S|=mn \).
  - \( |R\cup S| \) is between \( \max(m,n) \) and \( m+n \).
  - \( |R\cap S| \) is between 0 and \( \min(m,n) \).
  - \( |R-S| \) is between \( 0 \) and \( m \).
  - Natural join: between 0 and \( mn \); if the join attribute is a key of S and a foreign key in R: at most \( m \) tuples (exactly \( m \) when R's foreign key is NOT NULL and referential integrity holds).
  - Selection: at most \( m \); projection: at most \( m \) (fewer with duplicate removal).
- **Equivalences:** \( \sigma_{c_1\wedge c_2}(R)=\sigma_{c_1}(\sigma_{c_2}(R)) \); selections commute; push selections and projections down to reduce intermediate sizes; join is commutative and associative; \( \sigma \) distributes over \( \cup,\cap,- \).
- Query optimization heuristics: apply selections early, projections early, use joins instead of products, order joins by smallest intermediate result.

## 3.2 Typical expressions
- Names of employees with salary over 50000: \( \pi_{name}(\sigma_{salary>50000}(Emp)) \).
- Students enrolled in **all** courses: \( \pi_{sid,cid}(Enroll)\div\pi_{cid}(Course) \).
- Departments with no employee: \( \pi_{did}(Dept)-\pi_{did}(Emp) \).
- Employees earning more than **someone**: use a self-join with rename.
- Relational algebra has **no aggregation or ordering** in the basic form (extended algebra adds \( \gamma \) for group-by).
- Expressive power: relational algebra = safe tuple relational calculus = safe domain relational calculus (Codd's theorem).

---

# 4. TUPLE RELATIONAL CALCULUS (TRC)

- A **declarative** language: \( \{t\mid P(t)\} \): the set of tuples t for which the predicate P is true. Tuple variables range over relations; uses \( \exists,\forall,\wedge,\vee,\neg,\Rightarrow \).
- Example: names of employees earning above 50000: \( \{t.name\mid Emp(t)\wedge t.salary>50000\} \).
- Students who took **all** courses: \( \{s\mid Student(s)\wedge\forall c\,(Course(c)\Rightarrow\exists e\,(Enroll(e)\wedge e.sid=s.sid\wedge e.cid=c.cid))\} \).
- **Safe expressions:** produce a finite result; e.g. \( \{t\mid\neg Emp(t)\} \) is **unsafe** (infinite).
- Domain relational calculus (DRC) uses domain variables instead of tuple variables.
- **Translating** \( \forall x\,P \) as \( \neg\exists x\,\neg P \); "for every" corresponds to relational division.
- **Equivalence:** algebra, safe TRC and safe DRC have the same expressive power. SQL is based mostly on TRC (declarative) with some algebra flavour.
- Typical GATE question: given a TRC expression, choose the equivalent SQL or algebra query, or identify what it computes.

---

# 5. SQL

## 5.1 Basic structure
```sql
SELECT [DISTINCT] columns | aggregates
FROM tables [JOIN ... ON ...]
WHERE row-condition
GROUP BY columns
HAVING group-condition
ORDER BY columns [ASC|DESC];
```
- **Logical execution order:** FROM -> WHERE -> GROUP BY -> HAVING -> SELECT -> DISTINCT -> ORDER BY (-> LIMIT). Aliases defined in SELECT are not visible in WHERE.
- `WHERE` filters rows **before** grouping (cannot use aggregates); `HAVING` filters groups **after** (can use aggregates).
- Columns in SELECT of a grouped query must be grouped columns or aggregates.
- SQL keeps duplicates unless `DISTINCT` is used. `UNION`, `INTERSECT`, `EXCEPT` remove duplicates; `UNION ALL` keeps them.
- `BETWEEN a AND b` is inclusive. `LIKE`: `%` any string, `_` one character. `IN`, `ANY`, `ALL`, `EXISTS`.

## 5.2 Joins
| Join | Result |
|---|---|
| `INNER JOIN` | matching rows only |
| `LEFT [OUTER] JOIN` | all left rows; NULL for unmatched right |
| `RIGHT [OUTER] JOIN` | all right rows |
| `FULL [OUTER] JOIN` | all rows from both |
| `CROSS JOIN` | Cartesian product |
| `NATURAL JOIN` | join on all common column names |
- With R having m rows and S n rows: `R CROSS JOIN S` has mn rows; an inner join at most mn; a left join at least m; a full join at least \( \max(m,n) \).
- Join with a `WHERE` condition on the right table's column turns a left join into an inner join (since NULL fails the condition); put such conditions in the `ON` clause to keep the outer behaviour.

## 5.3 Aggregates and grouping
- `COUNT, SUM, AVG, MIN, MAX`. `COUNT(*)` vs `COUNT(col)` vs `COUNT(DISTINCT col)`.
- An aggregate over an **empty** set: `COUNT` = 0; `SUM/AVG/MIN/MAX` = NULL.
- Without `GROUP BY`, an aggregate query returns exactly one row.
- Example: departments with average salary above 50000:
```sql
SELECT dept, AVG(salary) FROM Emp GROUP BY dept HAVING AVG(salary) > 50000;
```

## 5.4 Subqueries
- **Scalar**, **row**, **table** subqueries; **correlated subquery** (refers to the outer query; re-evaluated per outer row).
- `IN` / `NOT IN`, `EXISTS` / `NOT EXISTS`, `> ANY`, `> ALL`. `x > ALL (empty set)` is **TRUE**; `x > ANY (empty set)` is **FALSE**.
- Second-highest salary: `SELECT MAX(salary) FROM Emp WHERE salary < (SELECT MAX(salary) FROM Emp);`
- Employees earning more than the average of their department: correlated subquery or join with an aggregated derived table.
- **Division in SQL** (students taking all courses):
```sql
SELECT s.sid FROM Student s
WHERE NOT EXISTS (
  SELECT c.cid FROM Course c
  WHERE NOT EXISTS (SELECT 1 FROM Enroll e WHERE e.sid = s.sid AND e.cid = c.cid));
```
(or group by `sid` and `HAVING COUNT(DISTINCT cid) = (SELECT COUNT(*) FROM Course)`).

## 5.5 DDL, constraints, views, triggers
- `CREATE TABLE` with `PRIMARY KEY`, `FOREIGN KEY ... REFERENCES ... ON DELETE CASCADE`, `UNIQUE`, `NOT NULL`, `CHECK`, `DEFAULT`.
- `ALTER TABLE`, `DROP TABLE`, `TRUNCATE` (removes all rows, DDL-like, no per-row logging), `DELETE` (DML, with `WHERE`).
- **Views:** virtual tables defined by a query; **updatable** only if simple (single table, no aggregates/distinct/group by); `WITH CHECK OPTION`. **Materialized view** stores results.
- **Triggers** (event-condition-action), **assertions**, **stored procedures**, **indexes** (`CREATE INDEX`).
- **Embedded SQL, cursors,** JDBC/ODBC (conceptual).
- `GRANT`/`REVOKE` privileges.

## 5.6 Counting query results (common GATE style)
For tables with given rows, compute the output of joins, group-bys, and `NOT IN` queries by hand. Rules of thumb:
- Join output count = sum over matching pairs.
- `SELECT DISTINCT` after a join may collapse many rows.
- With NULLs, check three-valued logic at each predicate.
- For `INTERSECT`/`EXCEPT`, compare entire rows; duplicates are removed.

---

# 6. FUNCTIONAL DEPENDENCIES AND NORMALIZATION

## 6.1 Functional dependencies (FDs)
- \( X\to Y \): whenever two tuples agree on X, they agree on Y. An attribute set that determines every other attribute is a **superkey**.
- **Trivial FD:** \( Y\subseteq X \). **Non-trivial:** \( Y\not\subseteq X \). **Completely non-trivial:** \( X\cap Y=\emptyset \).
- **Armstrong's axioms (sound and complete):**
  - Reflexivity: \( Y\subseteq X\Rightarrow X\to Y \).
  - Augmentation: \( X\to Y\Rightarrow XZ\to YZ \).
  - Transitivity: \( X\to Y,\ Y\to Z\Rightarrow X\to Z \).
  - Derived: union (\( X\to Y,X\to Z\Rightarrow X\to YZ \)), decomposition (\( X\to YZ\Rightarrow X\to Y,\ X\to Z \)), pseudo-transitivity (\( X\to Y,\ WY\to Z\Rightarrow WX\to Z \)).
- **Attribute closure** \( X^+ \): start with X; repeatedly add \( B \) whenever some \( A\to B \) in F has \( A\subseteq X^+ \). \( X\to Y \) is implied by F iff \( Y\subseteq X^+ \). Linear-time algorithm exists.
- **Closure of F** (\( F^+ \)): all implied FDs.
- **Equivalence of FD sets:** F and G are equivalent iff \( F\subseteq G^+ \) and \( G\subseteq F^+ \) (check each FD of one via closure in the other).

## 6.2 Keys
- **Candidate key:** a minimal superkey (no proper subset is a superkey).
- **Finding all candidate keys:**
  1. Attributes that appear on **no right-hand side** must be in every key (essential attributes).
  2. Attributes that appear **only on right-hand sides** are in no key.
  3. Compute the closure of the essential set; if it is all attributes, that is the only key.
  4. Otherwise add other attributes (from those appearing on both sides) one by one (or in combinations), keeping minimality.
- **Prime attribute:** belongs to at least one candidate key. **Non-prime:** in none.
- **Number of candidate keys:** e.g. \( R(A,B,C) \) with \( A\to B,\ B\to C,\ C\to A \): keys A, B, C (3 keys). \( R(A,B,C,D) \) with \( AB\to C,\ C\to D,\ D\to A \): keys AB, BC, BD.
- If all attributes are in the key (no FDs or all prime), the relation is trivially in 3NF.

## 6.3 Anomalies and normal forms
- **Update, insertion and deletion anomalies** result from redundancy.
- **1NF:** attribute values are atomic (no repeating groups or multivalued attributes).
- **2NF:** in 1NF and no **non-prime** attribute is functionally dependent on a **proper subset** of any candidate key (no partial dependency).
- **3NF:** for every non-trivial \( X\to A \): X is a superkey **or** A is a prime attribute.
- **BCNF:** for every non-trivial \( X\to A \): **X is a superkey**.
- **Hierarchy:** BCNF \( \subset \) 3NF \( \subset \) 2NF \( \subset \) 1NF.
- A relation with only **two attributes** is always in BCNF. A relation with **no non-trivial FDs** is in BCNF. A relation with all attributes prime is in 3NF.
- **How to test:** (1) find all candidate keys and prime attributes; (2) for each FD check the conditions: if the left side is a superkey -> fine for BCNF; if not, check whether the right side is prime (3NF fine).
- **Highest normal form:** check BCNF first; if violated, check 3NF; then 2NF (partial dependencies), then 1NF.
- **Partial dependency** needs a candidate key with **more than one** attribute; if all candidate keys are single attributes, the relation is at least in 2NF.
- **Transitive dependency:** \( X\to Y\to Z \) with Y not a superkey and Z non-prime: a violation of 3NF.
- Multivalued dependency \( X\twoheadrightarrow Y \) and **4NF** (no non-trivial MVD with a non-superkey left side); **5NF** (join dependencies). The hierarchy continues as 4NF \( \subset \) BCNF.

### Worked example
\( R(A,B,C,D) \), \( F=\{AB\to C,\ C\to D,\ D\to A\} \).
- B appears on no right side, so B is in every key. \( B^+=B \) is not enough; add A: \( (AB)^+=ABCD \), so AB is a key. Add C: \( (BC)^+=BCDA \), so BC is a key. Add D: \( (BD)^+=BDAC \), so BD is a key.
- Candidate keys: AB, BC, BD. Prime attributes: A, B, C, D (all of them).
- Because every attribute is prime, the relation is in **3NF**. It is not in BCNF, since \( C\to D \) has a left side that is not a superkey.

## 6.4 Minimal (canonical) cover
1. Make right sides **single attributes**.
2. Remove **extraneous attributes** on left sides (A in \( XA\to B \) is extraneous if \( B\in X^+ \) under F).
3. Remove **redundant FDs** (an FD implied by the others).
- The canonical cover is not necessarily unique.

## 6.5 Decomposition properties
- **Lossless-join:** the natural join of the projections reproduces the original relation exactly. For a binary decomposition into \( R_1,R_2 \): lossless iff \( R_1\cap R_2\to R_1 \) or \( R_1\cap R_2\to R_2 \) (the common attributes form a key of one side). General test: the **chase / tableau** method.
- **Dependency-preserving:** the union of the FDs projected on each \( R_i \) implies the original F.
- **Always possible:** a lossless **and** dependency-preserving decomposition into **3NF** (3NF synthesis algorithm). A lossless decomposition into **BCNF** is always possible, but BCNF may **not preserve dependencies**.
- **BCNF decomposition algorithm:** while some \( R_i \) has a violating FD \( X\to Y \) (X not a superkey), replace \( R_i \) by \( (X\cup Y) \) and \( (R_i-(Y-X)) \).
- **3NF synthesis:** find a canonical cover; create a relation for each FD (group by left side); if no relation contains a candidate key, add one; remove redundant relations.
- Projections of FDs may be hard to compute (exponential).
- A decomposition into \( R_1,R_2 \) loses information if \( R_1\bowtie R_2 \) has extra (spurious) tuples.

### Worked example (lossless test)
\( R(A,B,C) \), \( F=\{A\to B\} \), decompose into \( R_1(A,B) \) and \( R_2(A,C) \): common = A; \( A\to B \), so \( A\to R_1 \): **lossless**. Decompose into \( R_1(A,B) \) and \( R_2(B,C) \): common = B; B does not determine A or C: **lossy**.

## 6.6 Quick reference
| Concept | Rule |
|---|---|
| Essential attribute | in no right side -> in every key |
| BCNF | every non-trivial FD has a superkey on the left |
| 3NF | superkey on the left, or right side prime |
| 2NF | no partial dependency on a candidate key |
| 3NF decomposition | always lossless and dependency-preserving |
| BCNF decomposition | lossless, but may lose dependencies |
| Two-attribute relation | always BCNF |

---

# 7. TRANSACTIONS AND CONCURRENCY CONTROL

## 7.1 Transactions and ACID
- A **transaction** is a logical unit of work: a sequence of reads and writes ending in **commit** or **abort**.
- **ACID:** **A**tomicity (all or nothing; recovery manager), **C**onsistency (moves the DB from one consistent state to another), **I**solation (concurrent execution looks serial; concurrency control), **D**urability (committed effects survive failures; recovery manager).
- **States:** active, partially committed, committed, failed, aborted (rollback, then restart or kill).
- **Anomalies** from interleaving: **dirty read** (reading uncommitted data: WR conflict), **non-repeatable read** (RW), **lost update** (WW), **phantom read** (new rows appear).
- **SQL isolation levels:** read uncommitted (allows dirty reads), read committed (no dirty reads), repeatable read (no dirty or non-repeatable reads; phantoms possible), serializable (none).

## 7.2 Schedules and serializability
- A **schedule** interleaves operations of several transactions, preserving the order inside each transaction. **Serial** schedule: transactions run one after another. Number of serial schedules for n transactions: \( n! \).
- **Number of possible interleavings** (all schedules) of transactions with \( n_1,n_2,\dots \) operations: \( \frac{(n_1+n_2+\cdots)!}{n_1!\,n_2!\cdots} \). Example: two transactions with 2 operations each: \( \frac{4!}{2!2!}=6 \).
- **Conflicting operations:** operations on the **same data item** by **different transactions**, at least one a **write** (RW, WR, WW).
- **Conflict equivalent:** same conflicting-operation order. **Conflict serializable:** conflict-equivalent to some serial schedule. **Test:** build the **precedence (serialization) graph**: edge \( T_i\to T_j \) if an operation of \( T_i \) conflicts with a **later** operation of \( T_j \). **Serializable iff the graph is acyclic**; a topological order gives an equivalent serial schedule.
- **View serializability:** same initial reads, same read-from relations (**reads-from**), same final writes. **Every conflict-serializable schedule is view serializable; the converse is false** (view serializable but not conflict serializable schedules contain **blind writes**). Testing view serializability is **NP-complete**.
- **Recoverability:**
  - **Recoverable:** if \( T_j \) reads from \( T_i \), then \( T_i \) commits before \( T_j \) commits.
  - **Cascadeless (ACA):** transactions read only values written by **committed** transactions (no dirty reads) -> no cascading rollbacks.
  - **Strict:** neither read nor overwrite uncommitted data.
  - Containment: **Strict \( \subset \) Cascadeless \( \subset \) Recoverable**; serial schedules are strict.
  - Conflict serializability and recoverability are **independent** properties (a schedule can be one without the other).

## 7.3 Lock-based protocols
- **Lock modes:** shared (S, for reads), exclusive (X, for writes). Compatibility: S-S compatible; S-X, X-S, X-X conflict. **Lock upgrade** (S to X) and downgrade.
- **Two-phase locking (2PL):** each transaction has a **growing phase** (acquire locks only) followed by a **shrinking phase** (release only). **Guarantees conflict serializability** (equivalent to the serial order of **lock points**). **Does not prevent deadlock** or cascading rollbacks.
- **Strict 2PL:** hold all **exclusive** locks until commit/abort -> strict schedules, **cascadeless**. **Rigorous (strong strict) 2PL:** hold **all** locks until commit -> serializable in commit order.
- **Conservative (static) 2PL:** acquire all locks at the start -> **deadlock-free** (but may lack concurrency).
- Not every conflict-serializable schedule can be produced by 2PL.
- **Deadlock handling:** prevention with timestamps (**wait-die** (older waits, younger dies), **wound-wait** (older wounds younger, younger waits)); detection with a **wait-for graph** (cycle = deadlock; abort a victim); timeouts. Both wait-die and wound-wait are starvation-free (a restarted transaction keeps its original timestamp).
- **Multiple granularity locking:** hierarchy database -> table -> page -> record; **intention locks** IS, IX, SIX.

## 7.4 Timestamp ordering
- Each transaction gets a unique timestamp \( TS(T) \). For each item: \( R\_TS \) (largest TS that read it) and \( W\_TS \) (largest TS that wrote it).
- **Read(Q) by T:** if \( TS(T)<W\_TS(Q) \) -> **abort/rollback T** (reads an overwritten value); else allow and set \( R\_TS=\max(R\_TS,TS(T)) \).
- **Write(Q) by T:** if \( TS(T)<R\_TS(Q) \) -> abort; if \( TS(T)<W\_TS(Q) \) -> abort (basic protocol); else allow and set \( W\_TS=TS(T) \).
- **Thomas write rule:** if \( TS(T)<W\_TS(Q) \) (and no later reader conflict), **ignore** the obsolete write instead of aborting; allows view-serializable but not conflict-serializable schedules.
- Timestamp ordering ensures **conflict serializability and is deadlock-free**, but cascading rollbacks and starvation are possible (the basic form).
- **Optimistic (validation) concurrency control:** read phase, validation phase, write phase.
- **Multiversion** concurrency control (MVCC) and **snapshot isolation**.

### Worked example (precedence graph)
Schedule: \( R_1(A)\ W_1(A)\ R_2(A)\ W_2(B)\ R_1(B)\ W_1(B) \). Conflicts: \( W_1(A)\to R_2(A) \) gives \( T_1\to T_2 \); \( W_2(B)\to R_1(B) \) gives \( T_2\to T_1 \). Cycle: **not** conflict serializable.

---

# 8. RECOVERY (brief; "durability and atomicity")

- **Log-based recovery:** write-ahead logging (WAL): log records \( \langle T,X,V_{old},V_{new}\rangle \), \( \langle T\ \text{start}\rangle \), \( \langle T\ \text{commit}\rangle \), written to stable storage **before** the data pages.
- **Deferred modification** (writes applied at commit; **redo** only) vs **immediate modification** (writes before commit; **undo and redo**).
- **Checkpoints** reduce recovery work: after a crash, redo transactions that committed after the checkpoint, undo those uncommitted.
- **Steal / no-steal, force / no-force:** *steal* lets uncommitted pages reach disk (needs undo); *no-force* does not force committed pages to disk at commit (needs redo). **ARIES:** WAL + steal/no-force + analysis, redo, undo phases + CLRs.
- **Shadow paging.**
- Failure classes: transaction failure, system crash, disk failure.

---

# 9. FILE ORGANIZATION AND INDEXING

## 9.1 Storage basics
- Records stored in **blocks (pages)**; costs are measured in **disk block accesses**.
- **Blocking factor** \( bfr=\lfloor B/R\rfloor \) records per block (B = block size, R = record size). **Number of blocks** for r records: \( \lceil r/bfr\rceil \).
- **Spanned** (records may cross blocks, no waste) vs **unspanned** organization (internal waste).

## 9.2 File organizations
| Organization | Search | Insert | Notes |
|---|---|---|---|
| **Heap (unordered)** | linear: \( b/2 \) average, \( b \) worst blocks | append, cheap | |
| **Sorted (sequential)** | binary search: \( \lceil\log_2b\rceil \) blocks on the ordering key | costly (shifting) | good for range queries |
| **Hashed** | about 1 block access | cheap | no range queries |
| **Clustered** | related records stored together | | |

## 9.3 Indexes
- An **index** is a smaller file of (search key, pointer) entries enabling faster search.
- **Primary index:** on the **ordering key field** of a sorted file; **sparse** (one entry per block). **Clustering index:** on a non-key ordering field. **Secondary index:** on a non-ordering field; must be **dense** (one entry per record, or per distinct value with pointer buckets). **Dense index:** an entry for every record. **Sparse index:** an entry per block.
- A file can have **at most one** primary/clustering index (one physical ordering) and **many** secondary indexes.
- **Index-block counts:**
  - Dense index on r records: r entries, entry size \( e \) bytes, block size B: \( \lceil r/\lfloor B/e\rfloor\rceil \) index blocks.
  - Sparse (primary) index: b entries (one per data block).
- **Search cost** with a single-level index in a sorted index file: \( \lceil\log_2(\text{index blocks})\rceil+1 \) block accesses.
- **Multilevel index:** an index on the index until a single block remains; number of levels \( =\lceil\log_{f}(\text{first-level blocks})\rceil+1 \), where \( f \) = **fan-out** (entries per block).
- **Search cost with a multilevel index** = number of levels + 1 (data block).

## 9.4 B-trees and B+ trees
**B+ tree of order p (maximum number of child pointers = p)** [use the convention stated in the question]:
- All data pointers are in the **leaf nodes**; internal nodes hold only keys (**routing**); leaves are **linked** (efficient range scans); all leaves are at the same depth (**balanced**).
- **Internal node:** maximum \( p \) children (\( p-1 \) keys); minimum \( \lceil p/2\rceil \) children (root: at least 2, if not a leaf).
- **Leaf node** (order \( p_{leaf} \), max keys per leaf): at least \( \lceil (p_{leaf})/2\rceil \) keys (convention varies).
- **Determining the order from block size:** internal node holds \( p \) pointers and \( p-1 \) keys: \( p\cdot P+(p-1)\cdot K\le B \), where P = pointer size, K = key size. Example: \( B=1024,\ K=8,\ P=8 \): \( 8p+8(p-1)\le1024\Rightarrow p\le64.5\Rightarrow p=64 \) (order 64, max 63 keys).
- **Leaf node** with a data pointer per key and a next-leaf pointer: \( n(K+P_r)+P_{next}\le B \).
- **Height:** with minimum fan-out \( \lceil p/2\rceil \) and maximum \( p \): for N keys, height \( h \) between \( \log_p N \) and \( \log_{\lceil p/2\rceil}N \).
- **Maximum number of keys** in a B+ tree with height h (root at level 1, leaves at level h), internal order \( p \) and maximum \( n \) keys per leaf: \( p^{h-1}\cdot n \).
- **Insertion:** insert in the leaf; if it overflows, **split** it (copy the middle/smallest key of the right half up; **B+ tree leaf split copies the key up**, an internal split pushes it up). Splits can propagate to the root; the tree grows in height at the **root**.
- **Deletion:** remove from the leaf; if under-full, **borrow** from a sibling or **merge**; propagate.
- **B-tree vs B+ tree:** in a B-tree, keys and data pointers appear in **internal nodes** too (so fewer keys per node, deeper tree, no linked leaves); B+ trees have more fan-out in internal nodes, giving a shallower tree, and better range queries.
- **Search cost:** \( h \) block accesses to reach the leaf + 1 for the data block (if the leaf holds pointers).
- **Minimum / maximum number of nodes** at each level helps count total keys: root min 1 key; non-root min \( \lceil p/2\rceil-1 \) keys.

### Worked example
B+ tree, order p = 4 (max 3 keys per node). Insert keys 1, 2, 3, 4: after inserting 4 the leaf (1,2,3,4) overflows: split into (1,2) and (3,4); copy 3 to the new root. Continue insertion: 5 goes to the right leaf (3,4,5); 6 overflows it: split into (3,4) and (5,6), copy 5 to the root: root keys (3,5) with three leaves.

## 9.5 Hashing (external)
- **Static hashing:** fixed buckets; overflow chains. **Dynamic:** **extendible hashing** (directory of \( 2^d \) pointers, global depth d, local depths) and **linear hashing**.
- Hash index: equality search only; no range or ordering.

## 9.6 When to use which
| Query | Best structure |
|---|---|
| Equality on a key | hash index |
| Range / ordering | B+ tree |
| Multi-attribute prefix | composite B+ tree |
| Full scan | heap |

- Indexes **speed up reads but slow updates** (inserts/deletes also maintain the index) and use space.
- **Query cost estimation:** selection cardinality, join cost (nested-loop \( b_r+b_r\cdot b_s \) block transfers; block nested-loop; index nested loop; sort-merge; hash join \( 3(b_r+b_s) \)), selectivity.

---

# 10. Formula sheet and traps

## Formulas
| Topic | Formula |
|---|---|
| Superkeys with one candidate key of size k (n attributes) | \( 2^{n-k} \) |
| Max superkeys | \( 2^n-1 \) |
| Max candidate keys | \( \binom{n}{\lfloor n/2\rfloor} \) |
| Serial schedules | \( n! \) |
| Total interleavings | \( \frac{(\sum n_i)!}{\prod n_i!} \) |
| Blocking factor | \( \lfloor B/R\rfloor \) |
| Heap search | \( b/2 \) average |
| Binary search on sorted file | \( \lceil\log_2b\rceil \) |
| B+ tree internal order | \( pP+(p-1)K\le B \) |
| Multilevel index levels | \( \lceil\log_f N\rceil \) |
| Nested-loop join | \( b_r+b_rb_s \) |
| Tables from ER | entities + M:N + multivalued + ternary |

## Common traps
1. Check normal forms by finding **all** candidate keys first.
2. A non-prime attribute can only violate 2NF if it depends on part of a key; with single-attribute keys, 2NF holds.
3. 3NF decomposition is always dependency-preserving; BCNF is not.
4. `NOT IN` with NULLs returns nothing; `COUNT(*)` vs `COUNT(col)`.
5. `HAVING` without `GROUP BY` treats the whole table as one group.
6. In a left join, a `WHERE` condition on the right table can eliminate the outer rows.
7. Conflict serializable implies view serializable; the converse is false.
8. 2PL ensures serializability but not deadlock-freedom or cascadelessness; strict 2PL ensures cascadeless.
9. Timestamp ordering has no deadlock, but may have starvation.
10. A sparse index requires a **sorted** data file; secondary indexes are dense.
11. B+ tree: internal nodes hold no data pointers; leaves are linked.
12. Order conventions vary; read what the question calls "order" (max children or max keys).
13. Relational algebra works on sets (no duplicates); SQL on bags.
14. Division returns tuples related to **all** tuples of the divisor.

---

# 11. Practice problems with solutions

1. **Keys.** \( R(A,B,C,D) \), \( F=\{A\to B,\ B\to C,\ C\to D\} \): A appears on no right side; \( A^+=ABCD \): the only candidate key is A.
2. **Normal form.** Same relation: \( B\to C \) has a non-superkey left side and C is non-prime -> not 3NF; partial dependency impossible (key is a single attribute) -> **2NF**.
3. **Closure.** \( F=\{A\to B,\ BC\to D,\ D\to E\} \): \( (AC)^+=A,B,C,D,E \) (via \( A\to B \), \( BC\to D \), \( D\to E \)).
4. **Super keys.** 5 attributes, one candidate key of 2 attributes: \( 2^{5-2}=8 \) superkeys.
5. **BCNF vs 3NF.** \( R(A,B,C) \), \( F=\{AB\to C,\ C\to B\} \): keys AB and AC; all attributes prime -> **3NF**, but \( C\to B \) violates **BCNF** (C is not a superkey).
6. **Lossless.** \( R(A,B,C,D) \) with \( A\to B \): decomposition \( (A,B),(A,C,D) \): lossless (A is a key of \( (A,B) \)).
7. **ER tables.** Entities E1, E2, E3; relationships E1-E2 (M:N), E2-E3 (1:N); E3 has a multivalued attribute: \( 3+1+1=5 \) tables.
8. **Relational algebra size.** R has 100 tuples, S has 50 tuples, and R.a is a foreign key to S's primary key (not null): \( |R\bowtie S|=100 \). \( |R\times S|=5000 \).
9. **SQL.** `SELECT COUNT(*) FROM T` with 5 rows of which 2 have NULL in `c`: `COUNT(*)` = 5, `COUNT(c)` = 3.
10. **SQL.** `SELECT dept FROM Emp GROUP BY dept HAVING COUNT(*) > 2;` returns departments with at least 3 employees.
11. **Precedence graph.** \( R_1(X)\ W_2(X)\ W_1(X) \): edges \( T_1\to T_2 \) (RW) and \( T_2\to T_1 \) (WW): cycle, **not** conflict serializable.
12. **Serializable.** \( R_1(A)\ R_2(A)\ W_1(B)\ W_2(C) \): no conflicts -> serializable, equivalent to both serial orders.
13. **Interleavings.** \( T_1 \) with 3 operations and \( T_2 \) with 2: \( \binom{5}{2}=10 \) schedules.
14. **2PL.** \( T:\ lock(A)\ \ unlock(A)\ \ lock(B) \) violates 2PL (a lock after an unlock).
15. **Recoverable.** \( W_1(X)\ R_2(X)\ commit_2\ commit_1 \): not recoverable (\( T_2 \) read from \( T_1 \) and committed first).
16. **B+ tree order.** Block 512 bytes, key 10 bytes, pointer 6 bytes: \( 6p+10(p-1)\le512\Rightarrow16p\le522\Rightarrow p=32 \).
17. **Blocking factor.** Block 1024 bytes, record 100 bytes, 10,000 records: \( bfr=10 \); blocks = 1000; linear search averages 500 block reads; binary search on a sorted file needs \( \lceil\log_21000\rceil=10 \).
18. **Index.** Primary sparse index on that file (1000 data blocks; each index entry 16 bytes): entries per block = 64; index blocks = \( \lceil1000/64\rceil=16 \); search cost = \( \lceil\log_216\rceil+1=5 \) blocks.
19. **Timestamp.** \( TS(T_1)=5,\ TS(T_2)=10 \), item with \( W\_TS=10 \): \( T_1 \) wants to write: \( 5<10 \) -> rollback (or ignore under the Thomas write rule if no later reads).
20. **Deadlock.** Wait-die with \( T_1 \) older than \( T_2 \): if \( T_1 \) requests a lock held by \( T_2 \), \( T_1 \) waits; if \( T_2 \) requests a lock held by \( T_1 \), \( T_2 \) dies (aborts).

---

# 12. Study plan (about 3 weeks)

| Week | Focus | Practice |
|---|---|---|
| 1 | ER model, relational model, relational algebra, TRC, SQL | 40 PYQs; write SQL by hand |
| 2 | FDs, closure, keys, normal forms, decomposition | 40 PYQs (normalization is the heaviest topic) |
| 3 | Transactions, serializability, 2PL, timestamps, indexing, B+ trees, one timed mock | 40 PYQs |

**Tips:** for normalization, build a routine (find keys -> list prime attributes -> test each FD); for transactions, draw the precedence graph every time; for B+ trees, compute the order from the block size exactly as in the question.

## Sources used
- GATE 2027 CS syllabus (IIT Madras): gate2027.iitm.ac.in (the Databases section, including ER model, relational algebra, tuple calculus, SQL, normal forms, indexing, transactions)
- Topic and weight breakdowns: GATEiit, ML Hub, Engineers Academy
- Notes: PrepWiser, IAE Academy, GATE CS Mastery, GATE CSE normalization article (GateOverflow), Gyanastra, GATE Smashers
(Notes are written in original wording; verify uncertain details against Silberschatz or Elmasri.)
