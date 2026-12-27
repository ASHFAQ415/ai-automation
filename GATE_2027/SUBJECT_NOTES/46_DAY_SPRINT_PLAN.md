# GATE 2027 CS — 46-Day Sprint Plan (2026-12-22 → 2027-02-06)

**Exam Date:** Saturday, 6 Feb 2027 (IIT Madras · 3 hours · 65 questions · 100 marks: 15 GA + 13 Engg Maths + 72 Core CS)  
**Start Date:** Tuesday, 22 Dec 2026 (**46 days left**)  
**Goal:** Maximum marks-per-hour using the 10 verified subject notes in `GATE_2027/SUBJECT_NOTES/`, prioritizing high-weight subjects and **2027 syllabus deltas**.

---

## 1. Marks-Weightage Priority Order

| Priority | File | Subject | Approx Marks | 2027 Syllabus Status | Sprint Days |
|---|---|---|---:|---|---|
| **P1** | `01_Engineering_Mathematics.md` | Engineering Mathematics | ~13 | Unchanged *(skip numerical methods & vector calculus; LU decomposition named)* | 6 days |
| **P1** | `02_Programming_and_Data_Structures.md` | Programming & Data Structures | ~10–11 | Unchanged | 5 days |
| **P1** | `06_Operating_System.md` | Operating Systems | ~9 | Unchanged *(Memory/VM highest yield)* | 4 days |
| **P1** | `10_COA.md` | Computer Organization & Architecture | ~9 | **Reworded** *(control unit, cache/memory explicit; secondary storage/disk geometry dropped)* | 4 days |
| **P2** | `03_Algorithms.md` | Algorithms | ~8 | Unchanged *(P/NP appendix only)* | 4 days |
| **P2** | `08_Computer_Networks.md` | Computer Networks | ~7.5–8 | **HEAVILY REVISED** *(focus: layering, switching metrics, CRC/MAC/Ethernet, DV & LS, IPv4 frag/CIDR/NAT, TCP + **socket API**, DNS & HTTP)* | 4 days |
| **P2** | `04_Theory_of_Computation.md` | Theory of Computation | ~7–8 | Unchanged | 3 days |
| **P2** | `07_Databases.md` | Databases (DBMS) | ~7.5 | Unchanged *(normalization, SQL, TX, B+ trees)* | 4 days |
| **P3** | `09_Digital_Logic.md` | Digital Logic | ~5 | **Reworded** *(Quine-McCluskey tabular method explicitly named)* | 2 days |
| **P3** | `05_Compiler_Design.md` | Compiler Design | ~2–3 | Unchanged *(small, predictable, scoring)* | 2 days |
| **Daily** | — | General Aptitude (GA) | 15 | Daily 30–45 min drill (Quant + Verbal + Spatial) | All 46 days |

**Total Core Coverage:** 38 days + **8 Final Mock & Error-Book Days** = **46 days**.

---

## 2. 2027 Syllabus Deltas (Don't Waste Time on Dropped Topics)

- **Computer Networks (`08_Computer_Networks.md`):**
  - **Prioritize:** Principles of Layering, circuit/packet/VC switching + **performance metrics**, CRC/Hamming, sliding window, ALOHA/CSMA-CD, Ethernet, **DV & LS routing only**, IPv4 (fragmentation, CIDR, NAT), TCP (flow/congestion + **socket API**), DNS & HTTP.
  - **Background only (skip standalone drills):** OSI/TCP-IP stack naming, Ethernet bridging, flooding/shortest-path routing, ARP, DHCP, ICMP, UDP, SMTP/FTP/Email.
- **COA (`10_COA.md`):**
  - **Prioritize:** Control unit design (hardwired/microprogrammed), memory interfacing, cache mapping & performance, pipelining & hazards.
  - **Skip:** Secondary storage / disk geometry (moved/dropped in 2027 rewording).
- **Digital Logic (`09_Digital_Logic.md`):**
  - **Add/revise:** Tabular method (**Quine-McCluskey**) alongside K-map and algebraic simplification.
- **Engineering Maths (`01_Engineering_Mathematics.md`):**
  - **Revise:** **LU decomposition** (named in 2027 syllabus).
  - **Skip:** Numerical methods and vector calculus.

---

## 3. Daily Time Template (Sustainable High-Retention Schedule)

| Block | Duration | Activity |
|---|---|---|
| **Block 1 — Deep Core** | 3.0 hrs | Active reading of today's subject note + worked examples |
| **Block 2 — PYQ Drills** | 2.5 hrs | Timed PYQs (no solutions open) + NAT precision practice |
| **Block 3 — GA + Formula Book** | 1.0 hr | 30 min General Aptitude + 30 min formula/table recall |
| **Block 4 — Error Autopsy** | 0.5–1.0 hr | Log every wrong/slow question into `ERROR_BOOK/ERROR_BOOK.md` & update `PERFORMANCE_DB.json` |

*Total:* ~7–7.5 hrs/day. **Build-time cap:** keep F.A.L.T.U / coding work strictly capped so study blocks stay protected.

---

## 4. Day-by-Day 46-Day Schedule

### Phase 1 — High-Weight Core (Days 1–19 | Dec 22 – Jan 9)

| Days | Dates | Focus | Key Output / Checkpoint |
|---|---|---|---|
| **D1** | Tue Dec 22 | **Diagnostic Round 1** + `01_Engineering_Mathematics.md` (Logic, Sets, Relations) | Record baseline score in `PERFORMANCE_DB.json` |
| **D2** | Wed Dec 23 | `01_Engineering_Mathematics.md` (Functions, Posets, Lattices, Groups) | Minimal relation/group counts sheet |
| **D3** | Thu Dec 24 | `01_Engineering_Mathematics.md` (Graph Theory & Combinatorics) | Euler/Planarity/Cayley/Catalan drills |
| **D4** | Fri Dec 25 | `01_Engineering_Mathematics.md` (Linear Algebra + **LU Decomposition**) | Eigenvalues, rank-nullity, LU solves |
| **D5** | Sat Dec 26 | `01_Engineering_Mathematics.md` (Calculus: Limits, MVT, Extrema, Integrals) | 25 PYQs + timed maths mini-test |
| **D6** | Sun Dec 27 | `01_Engineering_Mathematics.md` (Probability & Statistics) | Bayes, distributions, expectation drills |
| **D7** | Mon Dec 28 | `02_Programming_and_Data_Structures.md` (C Basics, Operators, Pointers, Arrays) | 25 output-prediction dry-runs |
| **D8** | Tue Dec 29 | `02_Programming_and_Data_Structures.md` (Recursion, Structs, Memory, Macros) | Call-tree & static variable traces |
| **D9** | Wed Dec 30 | `02_Programming_and_Data_Structures.md` (Stacks, Queues, Linked Lists) | Catalan/stack perms, circular queue |
| **D10** | Thu Dec 31 | `02_Programming_and_Data_Structures.md` (Trees, BST, AVL) | Traversal reconstruction, AVL min-nodes |
| **D11** | Fri Jan 1 | `02_Programming_and_Data_Structures.md` (Binary Heaps, Graphs, Hashing) | Build-heap, open addressing + mini-test |
| **D12** | Sat Jan 2 | `06_Operating_System.md` (Syscalls, `fork`, Processes, Threads, Scheduling) | Gantt charts (FCFS/SJF/SRTF/RR) |
| **D13** | Sun Jan 3 | `06_Operating_System.md` (Sync, Semaphores, Classic Problems, Deadlock) | Peterson/TSL, Banker's, `n(m-1)+1` |
| **D14** | Mon Jan 4 | `06_Operating_System.md` (Paging, TLB, Multilevel/Inverted, EAT) | **Highest-yield OS block:** address splits & EAT |
| **D15** | Tue Jan 5 | `06_Operating_System.md` (Virtual Memory, Page Replacement, File Systems/Inodes) | FIFO/LRU/OPT, Belady, inode max file size |
| **D16** | Wed Jan 6 | `10_COA.md` (Data Rep, IEEE-754, Instructions, Addressing Modes) | Number systems & instruction decoding |
| **D17** | Thu Jan 7 | `10_COA.md` (ALU, Control Unit — Hardwired & Microprogrammed) | Control word & datapath timing |
| **D18** | Fri Jan 8 | `10_COA.md` (Pipelining, Hazards, Speedup, CPI) | Stall cycles, forwarding, branch penalty |
| **D19** | Sat Jan 9 | `10_COA.md` (Cache Mapping, AMAT, Memory Interfacing — *skip disk geometry*) | Direct/set-assoc tag bits + **Full Mock #1** |

### Phase 2 — Remaining Core & 2027 Deltas (Days 20–36 | Jan 10 – Jan 26)

| Days | Dates | Focus | Key Output / Checkpoint |
|---|---|---|---|
| **D20** | Sun Jan 10 | `03_Algorithms.md` (Asymptotics, Recurrences, Master Theorem) | Analyze Mock #1 + recurrence drills |
| **D21** | Mon Jan 11 | `03_Algorithms.md` (Divide & Conquer, Sorting, Searching) | Lower bounds, merge/quick/heap comparisons |
| **D22** | Tue Jan 12 | `03_Algorithms.md` (Greedy: Huffman, MST, Dijkstra; DP: Knapsack, LCS, MCM) | DP table traces & greedy proofs |
| **D23** | Wed Jan 13 | `03_Algorithms.md` (Graph Algos: Bellman-Ford, Floyd-Warshall, SCC, Topo) | Complexity summary sheet |
| **D24** | Thu Jan 14 | `08_Computer_Networks.md` (Layering, Switching, Delays, Pipelining, Performance) | BDP, Nyquist/Shannon, pipelining formula |
| **D25** | Fri Jan 15 | `08_Computer_Networks.md` (CRC/Hamming, Sliding Window, ALOHA, CSMA/CD, Ethernet) | GBN/SR window bits, min frame size |
| **D26** | Sat Jan 16 | `08_Computer_Networks.md` (DV & LS Routing, IPv4 Frag, CIDR, NAT) | Fragment offsets, LPM, NAT port mapping |
| **D27** | Sun Jan 17 | `08_Computer_Networks.md` (TCP Flow/Congestion, **Socket API**, DNS & HTTP) | Reno vs Tahoe, `cwnd`, HTTP RTT + **Mock #2** |
| **D28** | Mon Jan 18 | `07_Databases.md` (ER Mapping, Relational Algebra, TRC) | Analyze Mock #2 + ER table counts |
| **D29** | Tue Jan 19 | `07_Databases.md` (SQL, Joins, NULL 3VL, Division, Subqueries) | Hand-trace `NOT IN`, `HAVING`, `EXISTS` |
| **D30** | Wed Jan 20 | `07_Databases.md` (FDs, Closure, Candidate Keys, 2NF/3NF/BCNF, Lossless) | Standard key-finding & decomposition drills |
| **D31** | Thu Jan 21 | `07_Databases.md` (Serializability, 2PL, Timestamps, Indexing, B+ Trees) | Precedence graphs + B+ order math |
| **D32** | Fri Jan 22 | `04_Theory_of_Computation.md` (DFA/NFA, Minimization, RE, Arden's Lemma) | Minimal-DFA state counting table |
| **D33** | Sat Jan 23 | `04_Theory_of_Computation.md` (CFG, CNF, PDA, Closure & Pumping Lemma) | Closure table memorized cold |
| **D34** | Sun Jan 24 | `04_Theory_of_Computation.md` (TM, Decidability, Rice, Chomsky Hierarchy) | Decidability matrix + **Mock #3** |
| **D35** | Mon Jan 25 | `09_Digital_Logic.md` (Boolean, K-map, **Quine-McCluskey**, Comb. Circuits) | Analyze Mock #3 + tabular minimization |
| **D36** | Tue Jan 26 | `09_Digital_Logic.md` (Flip-Flops, Counters, Registers, Number Systems) | State transitions & ripple/sync counters |

### Phase 3 — Compiler Design + Final Mocks & Revision (Days 37–46 | Jan 27 – Feb 5)

| Days | Dates | Focus | Key Output / Checkpoint |
|---|---|---|---|
| **D37** | Wed Jan 27 | `05_Compiler_Design.md` (Lexical, Tokens, FIRST/FOLLOW, LL(1), LR/SLR/LALR/CLR) | Parser state/conflict comparison |
| **D38** | Thu Jan 28 | `05_Compiler_Design.md` (SDT, Runtime, TAC, Basic Blocks, Data Flow) | Liveness/reaching defs/available exprs |
| **D39** | Fri Jan 29 | **Full-Length Mock #4** (09:30–12:30 exam slot) + full error autopsy | Update `ERROR_BOOK.md` |
| **D40** | Sat Jan 30 | **Weak-Area Repair Day 1** (top 3 lowest-accuracy topics from Mocks #1–#4) | Targeted redo of wrong PYQs |
| **D41** | Sun Jan 31 | **Full-Length Mock #5** (09:30–12:30) + full error autopsy | Track speed + NAT accuracy |
| **D42** | Mon Feb 1 | **Weak-Area Repair Day 2** + 2027 Syllabus Delta Sweep (CN, COA, DL, LU) | Re-verify every changed topic |
| **D43** | Tue Feb 2 | **Full-Length Mock #6** (09:30–12:30) + light review | Final time-management calibration |
| **D44** | Wed Feb 3 | **Formula & Table Marathon** (all 10 notes' Formula Sheet & Traps sections) | Zero new topics; pure recall |
| **D45** | Thu Feb 4 | **Error Book Only** + 20 GA questions + sleep discipline | Stop studying by 19:00 |
| **D46** | Fri Feb 5 | **Light Glance + Exam Logistics** (admit card, ID, virtual calc familiarity) | Rest well for **Sat Feb 6** |

---

## 5. Ground Rules
1. **No fabricated scores:** record every real test score in `GATE_2027/PERFORMANCE_DB.json` and errors in `GATE_2027/ERROR_BOOK/ERROR_BOOK.md`.
2. **Mock timing:** take Mocks #4–#6 in the actual exam window and practice using the **on-screen virtual calculator** only.
3. **Never skip error autopsy:** a 3-hour mock without a 2-hour mistake review wastes 50% of its value.
4. **Prioritize accuracy on NAT & MSQ:** no negative marking — never leave a reasonable NAT blank, never guess randomly on MCQs.
