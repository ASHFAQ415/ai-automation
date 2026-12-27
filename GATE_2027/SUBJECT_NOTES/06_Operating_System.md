# 06 - Operating System (GATE 2027 CS)

**Weight:** about 9 marks (roughly 5-6 questions); memory management and virtual memory alone have produced 17 questions (30 marks) over 7 years on one tracker.
**Official 2027 syllabus (unchanged from 2026):** *System calls, processes, threads, inter-process communication, concurrency and synchronization. Deadlock. CPU and I/O scheduling. Memory management and virtual memory. File systems.*

## Contents
0. Textbooks and resources
1. OS basics and system calls
2. Processes and threads
3. CPU scheduling
4. Inter-process communication, concurrency and synchronization
5. Classic synchronization problems
6. Deadlock
7. Memory management
8. Virtual memory
9. File systems
10. I/O and disk scheduling
11. Formula sheet and traps
12. Practice problems with solutions
13. Study plan

---

# 0. Textbooks and resources

| Purpose | Resource |
|---|---|
| Standard text | *Operating System Concepts* - Silberschatz, Galvin, Gagne (the "dinosaur book"); also the NPTEL reference text |
| Alternative | *Modern Operating Systems* - Andrew Tanenbaum; *Operating Systems: Internals and Design Principles* - William Stallings |
| Free text | *Operating Systems: Three Easy Pieces* (OSTEP) - Arpaci-Dusseau (free online) |
| Free video | NPTEL Introduction to Operating Systems (IIT Madras; built on Silberschatz) |
| Notes and PYQs | Gate Vidyalay OS notes (many solved scheduling/paging problems), PrepWiser OS revision notes, GATE CS Mastery short notes (20 notes), GATEiit OS PYQs, Gyanastra, IAE Academy |

NPTEL's course weeks run scheduling, then synchronization, then deadlocks, matching the order here. Gate Vidyalay's notes cover FCFS, SJF/SRTF, semaphores, Banker's algorithm, paging and page-replacement results with practice problems. What gets asked most: address splits, page table size, multilevel and inverted page tables, TLB reach and effective access time, page faults under FIFO/LRU/optimal, demand paging, and variable partitions.

---

# 1. OS BASICS AND SYSTEM CALLS

- **OS roles:** resource manager, extended machine, control program. Goals: convenience and efficiency.
- **Kernel mode vs user mode:** privileged instructions (I/O, memory-management registers, halt, interrupt control) run only in kernel mode; the **mode bit** records the mode.
- **System call:** the interface through which a user program requests kernel services (`fork`, `exec`, `read`, `write`, `open`, `wait`, `exit`, `pipe`). Triggered by a **trap/software interrupt**; the CPU switches to kernel mode, jumps to the handler through a table, then returns via a return-from-trap instruction. Parameters are passed in registers, on the stack, or in a memory block.
- **Interrupts:** hardware (asynchronous: timer, I/O) vs software (traps, exceptions such as page fault, divide by zero). Handling: save state, find the vector in the interrupt vector table, run the ISR, restore. **Maskable vs non-maskable** interrupts.
- **Kernel types:** monolithic (Linux), microkernel (Mach, QNX; only IPC/scheduling/memory basics in the kernel; more context switches), hybrid, exokernel, layered. **Dual-mode** protects the OS.
- **Boot process:** BIOS/UEFI -> bootloader -> kernel -> init.
- **Types of OS:** batch, multiprogramming (CPU utilization), time-sharing (response time), real-time (hard/soft deadlines), distributed, embedded.
- **Degree of multiprogramming:** number of processes in memory. **Long-term scheduler** (job scheduler: admits processes), **short-term** (CPU scheduler), **medium-term** (swapping).
- `fork()` returns 0 in the child, the child's PID in the parent, -1 on failure. After n successive `fork()` calls (no conditionals) there are \( 2^n \) processes in total, so \( 2^n-1 \) new child processes. `exec()` replaces the process image; `wait()` lets the parent wait for a child; an exited child not yet waited on is a **zombie**; a child whose parent exited is an **orphan** (adopted by init).

### Fork counting
```c
fork(); fork(); fork();   /* 8 processes total, 7 children */
if (fork()) fork();       /* 3 processes total */
```
- Number of times "hello" prints in `fork(); fork(); printf("hello");`: 4.
- `fork() && fork()`: the second `fork` runs only in the parent: 3 processes in total. `fork() || fork()` also gives 3.

---

# 2. PROCESSES AND THREADS

## 2.1 Process
- A program in execution: code (text), data, heap, stack, plus the **process control block (PCB)**: PID, state, program counter, registers, scheduling info, memory info (page-table pointer), open files, accounting.
- **States:** new, ready, running, waiting (blocked), terminated; plus suspended-ready and suspended-blocked (swapped out). Transitions: admit (new->ready), dispatch (ready->running), timeout/preempt (running->ready), I/O or event wait (running->waiting), I/O completion (waiting->ready), exit (running->terminated).
- **Context switch:** save the state of the old process into its PCB and load the new one's; pure **overhead**, no useful work; cost depends on the hardware (registers, TLB flush, cache pollution).
- **Process vs program:** program is passive; a process is active.
- **CPU-bound** vs **I/O-bound** processes; good scheduling mixes them.

## 2.2 Threads
- A thread is a lightweight unit of execution inside a process. **Shared** among threads of a process: code, data, heap, open files, signals. **Private** to each thread: program counter, registers, stack, thread ID.
- Benefits: responsiveness, resource sharing, economy (thread creation and switching are cheaper than for processes), scalability on multicore.
- **User-level threads (ULT):** managed by a library; kernel unaware; fast switch; one blocking system call blocks the **whole** process; cannot use multiple CPUs.
- **Kernel-level threads (KLT):** managed by the OS; blocking one does not block others; can run in parallel; slower to create/switch.
- **Models:** many-to-one (ULT), one-to-one (KLT; Linux, Windows), many-to-many (hybrid).
- Thread switching within the same process doesn't need a memory-map change (no TLB flush).
- A multithreaded server avoids creating a process per request.
- **fork() in a multithreaded process** copies only the calling thread (POSIX).

---

# 3. CPU SCHEDULING

## 3.1 Terms
- **Arrival time (AT)**, **burst time (BT)**, **completion time (CT)**, **turnaround time** \( TAT=CT-AT \), **waiting time** \( WT=TAT-BT \) (for CPU-only processes), **response time** = first CPU time - AT.
- **Throughput:** processes completed per unit time. **CPU utilization.**
- **Preemptive** (CPU can be taken away) vs **non-preemptive** (until burst finishes or process blocks).
- **Dispatcher:** gives control to the selected process; **dispatch latency**.
- **Convoy effect:** short processes stuck behind a long one (FCFS). **Starvation:** indefinite waiting (SJF, priority). **Aging** solves starvation.

## 3.2 Algorithms
| Algorithm | Type | Selection rule | Notes |
|---|---|---|---|
| **FCFS** | non-preemptive | earliest arrival | simple, convoy effect, poor average WT |
| **SJF** | non-preemptive | shortest burst | **minimum average waiting time** (optimal among non-preemptive); starvation; burst must be predicted (exponential averaging \( \tau_{n+1}=\alpha t_n+(1-\alpha)\tau_n \)) |
| **SRTF** (SJF preemptive) | preemptive | shortest remaining time | optimal average WT overall; starvation |
| **Round Robin (RR)** | preemptive | FIFO with time quantum q | fair, good response; large q becomes FCFS; very small q means huge context-switch overhead; average WT is not minimal |
| **Priority** | both | highest priority | starvation; use aging; priority inversion |
| **HRRN** | non-preemptive | highest \( \frac{W+S}{S} \) | avoids starvation; response ratio \( =1+\frac WS \) |
| **Multilevel queue** | | fixed queues per class | no movement between queues |
| **Multilevel feedback queue (MLFQ)** | preemptive | processes move between queues based on behaviour | most general; used in practice |
| **Lottery / stride, CFS** | | proportional share | |

- With RR, if there are n processes and quantum q, each process waits at most \( (n-1)q \) before its next turn.
- RR with q = infinity is FCFS. RR with q -> 0 approximates processor sharing but with infinite switching cost.
- Average turnaround time and waiting time are minimized by SJF/SRTF; **SRTF is optimal for average waiting time**.
- Preemptive priority scheduling can cause **priority inversion** (a low-priority process holds a lock needed by a high-priority one); fixed by **priority inheritance** (Mars Pathfinder).
- **Context-switch overhead** adds to the total: with \( s \) = switch time, CPU efficiency \( =\frac{q}{q+s} \) for RR.

## 3.3 Worked examples
**FCFS:** P1(AT0,BT24), P2(0,3), P3(0,3). Order P1,P2,P3: WT = 0, 24, 27, average 17. Order P2,P3,P1: WT = 0, 3, 6, average 3.

**SJF (non-preemptive):** P1(AT0,BT7), P2(2,4), P3(4,1), P4(5,4). Gantt: P1 0-7, P3 7-8, P2 8-12, P4 12-16. WT: P1 0, P3 3, P2 6, P4 7: average 4.

**SRTF** on the same: P1 0-2 (remaining 5), P2 2-4 (arrives at 2 with 4; compare 5 vs 4: P2 runs) ... At t=4 P3 (1) arrives; P2 remaining 2 vs 1: P3 runs 4-5; at 5 P2 (2), P4 (4), P1 (5): P2 5-7; P4 7-11; P1 11-16. WT: P1 = 16-0-7 = 9; P2 = 7-2-4 = 1; P3 = 5-4-1 = 0; P4 = 11-5-4 = 2: average 3.

**Round Robin** q = 4: P1(BT24), P2(3), P3(3) all AT0: P1 0-4, P2 4-7, P3 7-10, P1 10-14 ... P1 finishes at 30. WT: P1 = 30-24 = 6; P2 = 4; P3 = 7: average 5.67.

**Number of context switches** in RR for a single process of burst B with quantum q: \( \lceil B/q\rceil-1 \).

## 3.4 Real-time scheduling
- **Rate monotonic (RM):** static priority, shorter period = higher priority. Schedulable if \( U=\sum\frac{C_i}{T_i}\le n(2^{1/n}-1) \) (about 0.693 as n grows). **Earliest deadline first (EDF):** dynamic; schedulable iff \( U\le1 \) (for implicit deadlines).
- Hard vs soft real-time.

## 3.5 Multiprocessor scheduling
- Symmetric vs asymmetric multiprocessing; processor affinity; load balancing (push/pull migration).

---

# 4. IPC, CONCURRENCY AND SYNCHRONIZATION

## 4.1 IPC mechanisms
- **Shared memory:** fast (no kernel after setup); needs synchronization. **Message passing:** `send`/`receive`; direct or indirect (mailboxes); blocking/non-blocking; good for distributed systems.
- **Pipes** (unnamed: parent-child; named FIFOs), sockets, signals, message queues, RPC.

## 4.2 Race condition and the critical section
- **Race condition:** result depends on the interleaving of accesses to shared data. Example: `counter++` compiles to load, add, store; two threads can lose an update.
- **Critical-section solution requirements:** (1) **mutual exclusion**, (2) **progress** (no process outside the critical section blocks others from entering; the choice cannot be postponed indefinitely), (3) **bounded waiting** (no starvation). No assumptions about speed or number of CPUs.

## 4.3 Software solutions (two processes)
- **Strict alternation (turn variable):** ensures mutual exclusion, **violates progress** (a process outside the critical section can block the other).
- **Flag only (flag[i] = true; while flag[j]);** ensures mutual exclusion but can **deadlock** (both set flags, both wait).
- **Peterson's algorithm:**
```
flag[i] = true; turn = j;
while (flag[j] && turn == j);   // busy wait
   critical section
flag[i] = false;
```
Satisfies mutual exclusion, progress and bounded waiting (for 2 processes). Works under sequential consistency; may fail with out-of-order execution without memory barriers.
- **Dekker's algorithm** (first correct), **bakery algorithm** (n processes).

## 4.4 Hardware support
- **Disable interrupts** (only on uniprocessors; kernel use).
- **Test-and-Set (TSL):** atomically returns the old value of a lock and sets it to true. Spin lock: `while (TestAndSet(&lock));`. Provides mutual exclusion and progress, but **not bounded waiting** (starvation possible).
- **Swap (exchange)**, **compare-and-swap (CAS)**, **fetch-and-add**.
- **Spinlock** wastes CPU but is good for short waits on multiprocessors; **mutex** blocks the thread.

## 4.5 Semaphores
- A **semaphore** S is an integer variable accessed only through atomic `wait(S)` (P, down) and `signal(S)` (V, up):
```
wait(S):   S = S - 1; if (S < 0) block the process on S's queue
signal(S): S = S + 1; if (S <= 0) wake one process from the queue
```
(In the busy-waiting definition: `while (S <= 0); S--;`.)
- **Counting semaphore:** unrestricted range; initial value = number of available resource instances. **Binary semaphore (mutex):** 0 or 1, initial 1 for mutual exclusion.
- With the blocking definition, a **negative value of S** = number of blocked processes.
- If semaphore S is initialized to n and `x` P operations and `y` V operations complete, its value is \( n-x+y \).
- **Counting trick:** to allow at most k processes in a region, initialize the semaphore to k.
- **Ordering with semaphores:** to force S1 before S2, use a semaphore initialized to 0 (P2 waits on it; P1 signals after S1).
- **Deadlock with semaphores:** two processes acquiring semaphores A and B in opposite order.
- Misuse: `signal` before `wait` breaks mutual exclusion; omitting `signal` causes deadlock.
- **Monitors:** a language construct with automatic mutual exclusion and **condition variables** (`wait`, `signal`/`notify`); Hoare vs Mesa semantics.
- **Priority inversion** and **busy waiting** are concerns.

## 4.6 Mutual-exclusion examples
- **n processes sharing a counting semaphore initialized to 1** must follow P ... V pairs.
- **Barrier synchronization** with semaphores: a counter and two semaphores.
- **Maximum/minimum values of a shared variable** after interleaved increments (commonly asked): two processes each executing `x = x + 1` ten times with an unprotected variable: final x ranges from 2 to 20 (minimum 2 is possible with adversarial interleaving).

---

# 5. CLASSIC SYNCHRONIZATION PROBLEMS

## 5.1 Producer-consumer (bounded buffer)
Semaphores: `mutex = 1`, `empty = N`, `full = 0`.
```
Producer:             Consumer:
 wait(empty);          wait(full);
 wait(mutex);          wait(mutex);
   add item              remove item
 signal(mutex);        signal(mutex);
 signal(full);         signal(empty);
```
- Swapping `wait(empty)` and `wait(mutex)` in the producer can **deadlock** (a producer holds mutex while waiting for empty, so consumers can never run).

## 5.2 Readers-writers
- First readers-writers problem (reader preference): `mutex = 1`, `wrt = 1`, `readcount = 0`. The first reader locks `wrt`; the last reader unlocks it. Writers may starve.
- Second: writer preference; readers may starve.

## 5.3 Dining philosophers
- 5 philosophers, 5 chopsticks (semaphores). Everyone picks left, then right: **deadlock** if all pick up the left one.
- Fixes: allow at most 4 at the table; pick up both only if both are free (critical section); asymmetric (odd left-first, even right-first); resource ordering.

## 5.4 Others
- **Sleeping barber**, **cigarette smokers**, **bounded-buffer with monitors**, **barrier**, **reusable barrier**.
- Typical question: "which of the given semaphore codes can deadlock or violate mutual exclusion?"; trace interleavings carefully.

---

# 6. DEADLOCK

## 6.1 Definition and conditions
A set of processes is **deadlocked** when each is waiting for an event (typically a resource release) that only another process in the set can cause.
**Four necessary conditions (Coffman), all must hold:**
1. **Mutual exclusion:** some resources are non-sharable.
2. **Hold and wait:** a process holds resources while waiting for others.
3. **No preemption:** resources cannot be forcibly taken.
4. **Circular wait:** a cycle of processes, each waiting for a resource held by the next.

## 6.2 Resource-allocation graph (RAG)
- Vertices: processes P and resources R (each resource box shows its instances). Request edge \( P\to R \); assignment edge \( R\to P \).
- **No cycle -> no deadlock.**
- **Cycle with single-instance resources -> deadlock** (necessary and sufficient).
- **Cycle with multiple-instance resources -> possible deadlock** (necessary, not sufficient).
- Claim edges (dashed) used in avoidance for single instances.

## 6.3 Handling strategies
| Strategy | Idea |
|---|---|
| **Prevention** | break at least one condition (mutual exclusion usually cannot be broken; hold-and-wait: request all resources at once; no preemption: allow preemption; circular wait: impose a **total ordering** on resource types, request in increasing order) |
| **Avoidance** | the OS needs advance information (maximum demand); grants a request only if the system stays in a **safe state** (Banker's algorithm) |
| **Detection and recovery** | allow deadlock, detect it (wait-for graph, detection algorithm), recover by process termination or resource preemption |
| **Ignore (ostrich algorithm)** | used by Unix/Windows for rare deadlocks |

- **Wait-for graph:** for single-instance resources, collapse the RAG: edge \( P_i\to P_j \) if \( P_i \) waits for a resource held by \( P_j \). A cycle means deadlock. Cycle detection takes \( O(n^2) \).
- **Recovery:** terminate all deadlocked processes, or one at a time; choose the victim by priority, work done, resources held; **rollback**; avoid starvation of the victim.

## 6.4 Safe state and Banker's algorithm
- **Safe state:** there exists a **safe sequence** \( \langle P_1,\dots,P_n\rangle \) such that for each \( P_i \), its remaining need can be met with currently available resources plus those held by earlier processes. Safe -> no deadlock; unsafe -> deadlock **possible** (not certain). Deadlocked states are a subset of unsafe states.
- Data: Available (vector of m), Max (n x m), Allocation (n x m), **Need = Max - Allocation**.
- **Safety algorithm:** Work = Available; Finish[i] = false. Find i with Finish[i] false and Need[i] <= Work; set Work += Allocation[i], Finish[i] = true; repeat. Safe iff all Finish are true. Complexity \( O(mn^2) \).
- **Resource-request algorithm:** if Request <= Need and Request <= Available, **pretend** to allocate (Available -= Request, Allocation += Request, Need -= Request) and run the safety test; grant if safe, otherwise roll back and make the process wait.

### Worked example
5 processes, resources A, B, C. Available = (3,3,2).
| Process | Allocation | Max | Need |
|---|---|---|---|
| P0 | 0 1 0 | 7 5 3 | 7 4 3 |
| P1 | 2 0 0 | 3 2 2 | 1 2 2 |
| P2 | 3 0 2 | 9 0 2 | 6 0 0 |
| P3 | 2 1 1 | 2 2 2 | 0 1 1 |
| P4 | 0 0 2 | 4 3 3 | 4 3 1 |
Work = (3,3,2). P1 (1,2,2) <= Work: run, Work = (5,3,2). P3 (0,1,1): Work = (7,4,3). P4 (4,3,1): Work = (7,4,5). P2 (6,0,0): Work = (10,4,7). P0 (7,4,3): Work = (10,5,7). Safe sequence: P1, P3, P4, P2, P0.

## 6.5 Standard counting results
- **n processes, each needing at most \( m \) units of a single resource type with total R units: deadlock-free if \( R\ge n(m-1)+1 \).** Equivalently, the minimum resources guaranteeing no deadlock is \( \sum(m_i-1)+1 \). Examples: 3 processes each needing 2 units: need at least 4 resources; 4 processes each needing 3 units: 9.
- **Maximum number of processes** for deadlock-freedom with R resources and each needing m: \( n\le\frac{R-1}{m-1} \).
- Resource-ordering prevents circular wait.
- Starvation vs deadlock: starvation can occur even without deadlock.
- **Livelock:** processes keep changing state without progress.

---

# 7. MEMORY MANAGEMENT

## 7.1 Basics
- **Logical (virtual) address** generated by the CPU; **physical address** seen by memory. The **MMU** translates. **Relocation (base) register + limit register** for contiguous allocation: physical = logical + base; trap if logical >= limit.
- **Address binding:** compile time (absolute), load time, **execution time** (needs MMU).
- **Swapping:** moves processes between memory and a backing store. **Dynamic loading, dynamic linking** and shared libraries.
- **Overlays**: manually loaded program parts.

## 7.2 Contiguous allocation
- **Fixed partitions:** internal fragmentation; limit on degree of multiprogramming.
- **Variable partitions:** **external fragmentation**; solved by **compaction** (needs dynamic relocation).
- **Placement strategies:** **first fit** (first hole large enough; fast), **next fit**, **best fit** (smallest hole that fits; leaves tiny holes, slow), **worst fit** (largest hole). First fit and best fit are usually better than worst fit in utilization. The **50-percent rule:** with first fit, about one-third of memory may be unusable due to fragmentation.
- Worked example: holes 100K, 500K, 200K, 300K, 600K; requests 212K, 417K, 112K, 426K. First fit: 212 -> 500 (leaves 288), 417 -> 600 (leaves 183), 112 -> 288, 426 -> no hole fits (waits). Best fit: 212 -> 300, 417 -> 500, 112 -> 200, 426 -> 600: all served.
- **Buddy system:** allocate in powers of 2; internal fragmentation; fast merge of buddies.

## 7.3 Paging
- Physical memory divided into **frames**, logical memory into **pages** of the same size (power of 2). No external fragmentation; internal fragmentation in the last page (average half a page per process).
- **Address split:** logical address of \( m \) bits with page size \( 2^n \): the high \( m-n \) bits are the page number \( p \); the low \( n \) bits are the offset \( d \). Physical address = frame number \( f \) x page size + \( d \).
- **Number of pages** = logical address space / page size; **number of frames** = physical memory / page size.
- **Page table size** = (number of pages) x (page-table entry size). The entry holds the frame number plus bits: valid/invalid, protection (R/W/X), reference, dirty (modified), caching.
- Page tables sit in memory; the **PTBR** (page-table base register) points to the current table; the **PTLR** gives its length.

### Worked example
Logical address 32 bits, page size 4 KB (\( 2^{12} \)), physical memory 1 GB (\( 2^{30} \)), PTE 4 bytes.
- Pages \( =2^{32}/2^{12}=2^{20} \). Page table size \( =2^{20}\times4=4\text{ MB} \).
- Frames \( =2^{30}/2^{12}=2^{18} \) -> frame number needs 18 bits.
- Offset 12 bits; page number 20 bits.

### Choosing the page size
- Optimal page size minimizing (page-table overhead + internal fragmentation): \( p=\sqrt{2se} \), where s = average process size and e = bytes per page table entry; overhead \( =\frac{se}{p}+\frac p2 \).

## 7.4 TLB and effective access time
- The **TLB** (translation lookaside buffer) is a small associative cache of page-table entries. TLB hit: page number found -> only one memory access (plus TLB lookup). TLB miss: read the page table, then the data.
- **EAT (effective memory access time)** with TLB hit ratio \( h \), TLB access time \( t \), memory time \( m \), single-level paging:
\[ EAT=h(t+m)+(1-h)(t+2m) \]
- For k-level paging, a miss costs \( t+(k+1)m \).
- **TLB reach** = (number of TLB entries) x (page size).
- On a context switch, the TLB is flushed unless entries have **address-space IDs (ASIDs)**.
- Example: \( h=0.9,\ t=20\text{ ns},\ m=100\text{ ns} \): \( EAT=0.9\cdot120+0.1\cdot220=108+22=130\text{ ns} \).

## 7.5 Multilevel, hashed and inverted page tables
- **Multilevel (hierarchical) paging:** page the page table so each level fits in one page. Number of entries per table page \( =\) page size / PTE size. For a 32-bit address with 4 KB pages and 4-byte PTEs: offset 12 bits, 1024 entries per table, so 10 + 10 bits (2 levels). A 64-bit address needs more levels.
- Number of memory accesses on a TLB miss with k levels: \( k+1 \).
- **Inverted page table:** one entry per physical frame (not per page); entry = (process ID, page number); size \( \propto \) physical memory; lookup via a hash; slower search; hard to share pages.
- **Hashed page table:** hash of the page number with chaining.
- **Shared pages** (re-entrant code), **copy-on-write** (COW; used by `fork`).

## 7.6 Segmentation
- Logical address \( (s,d) \): segment number and offset. Segment table: base and limit. Trap if \( d\ge limit \). Matches the user's view (code, data, stack). **External fragmentation**, no internal fragmentation. Sharing and protection are easy.
- **Segmentation with paging** (Intel x86 and others): segment -> linear address -> page translation.

## 7.7 Fragmentation summary
| Scheme | Internal | External |
|---|---|---|
| Fixed partitions | yes | no |
| Variable partitions | no | **yes** |
| Paging | **yes** (last page) | no |
| Segmentation | no | **yes** |

---

# 8. VIRTUAL MEMORY

## 8.1 Demand paging
- Pages are loaded only when referenced. The **valid-invalid bit** in the PTE marks resident pages. A reference to a non-resident page raises a **page fault** (trap): the OS finds a free frame (or a victim), reads the page from disk, updates the tables, and restarts the instruction.
- **Page-fault service steps:** trap to the OS, check validity, find a frame, schedule the disk read, update the page table, restart the instruction.
- **Effective access time with page faults** (fault rate \( p \), memory time \( m \), fault service time \( s \)):
\[ EAT=(1-p)\,m+p\,s \]
Example: \( m=200\text{ ns} \), \( s=8\text{ ms} \): \( EAT=200+p\cdot7{,}999{,}800\text{ ns} \). For a 10% slowdown: \( p<2.5\times10^{-6} \).
- If the victim page is **dirty**, an extra write-back is needed; the **dirty (modified) bit** avoids writing clean pages. Service time \( \approx \) read (+ write if dirty).
- **Pure demand paging:** start with no pages in memory. **Prepaging** loads pages in advance.
- **Locality of reference** (temporal, spatial) makes virtual memory effective.

## 8.2 Page replacement algorithms
| Algorithm | Rule | Notes |
|---|---|---|
| **FIFO** | evict the oldest page | simple; **Belady's anomaly** possible (more frames, more faults) |
| **Optimal (OPT/MIN)** | evict the page used farthest in the future | lowest possible fault rate; not implementable; benchmark |
| **LRU** | evict the least recently used | good approximation of OPT; needs hardware support (counter or stack) |
| **Second chance (clock)** | FIFO plus a reference bit | cheap LRU approximation |
| **Enhanced second chance (NRU)** | uses (reference, modify) bit pairs | prefers pages not referenced and clean |
| **LFU / MFU** | count references | |
| **Working set** | keeps the pages in the last \( \Delta \) references | prevents thrashing |

- **Stack algorithms** (OPT, LRU, LFU) never show Belady's anomaly; **FIFO does**. The classic reference string `1 2 3 4 1 2 5 1 2 3 4 5` gives 9 faults with 3 frames and 10 with 4 frames under FIFO.
- **Number of page faults:** a page fault occurs when the page is not in a frame. The minimum number of faults for a reference string = number of **distinct pages** (compulsory misses).
- Number of frames \( \ge \) the number of distinct pages makes the faults equal to the distinct count.

### Worked example
Reference string `7 0 1 2 0 3 0 4 2 3 0 3 2 1 2 0 1 7 0 1`, 3 frames.
- FIFO: 15 faults. LRU: 12 faults. OPT: 9 faults.
(Standard textbook example; recompute by hand to practise.)

## 8.3 Frame allocation and thrashing
- Minimum frames per process set by the instruction set. **Equal**, **proportional** allocation \( a_i=\frac{s_i}{\sum s}\times m \), or priority-based. **Global** vs **local** replacement.
- **Thrashing:** a process spends more time paging than executing, because it has fewer frames than its working set. Symptoms: high page-fault rate, low CPU utilization (the OS may wrongly add more processes). Fixes: working-set model, page-fault-frequency control, reduce multiprogramming, locality-aware allocation.
- **Working set** \( WSS_i \): number of distinct pages referenced in the last \( \Delta \) references; thrashing if \( \sum WSS_i>m \).
- **Page size trade-off:** large pages -> smaller page table, fewer TLB misses, more internal fragmentation, more disk transfer per fault; small pages -> the opposite.
- **Memory-mapped files, copy-on-write, kernel memory allocation (slab allocator)**.

---

# 9. FILE SYSTEMS

## 9.1 Concepts
- **File:** named collection of related information. Attributes: name, type, location, size, protection, timestamps. Operations: create, open, read, write, seek, delete, truncate. The **open-file table** (system-wide and per-process) keeps the file pointer and count.
- **Access methods:** sequential, direct (random), indexed.
- **Directory structures:** single-level, two-level, tree, acyclic graph (links), general graph. **Hard link** (another directory entry for the same inode; the file is freed when the link count reaches 0; cannot cross file systems) vs **soft (symbolic) link** (a file containing a path; can dangle).
- **Mounting.** **Access control:** access lists, Unix permission bits (rwx for owner, group, others; 9 bits), ACLs.
- **Layers:** application -> logical file system -> file-organization module -> basic file system -> I/O control (drivers) -> devices.

## 9.2 Allocation methods
| Method | Idea | Pros | Cons |
|---|---|---|---|
| **Contiguous** | file occupies consecutive blocks | fast sequential and direct access; simple | external fragmentation, hard to grow; need to know the size |
| **Linked** | each block points to the next | no external fragmentation, can grow | slow direct access; pointer space; reliability |
| **FAT** (linked via a table in memory) | the pointers are collected in a File Allocation Table | fast random access once the FAT is cached | FAT size: number of blocks x entry size |
| **Indexed** | an index block lists all blocks | direct access, no external fragmentation | index overhead; large files need multi-level index |
| **Unix inode** | direct blocks + single, double and triple indirect pointers | efficient for both small and large files | |

- **Maximum file size with an inode:** with d direct pointers, block size B, pointer size p: \( \text{blocks}=d+\frac Bp+\left(\frac Bp\right)^2+\left(\frac Bp\right)^3 \), times B for bytes.
  Example: B = 4 KB, p = 4 bytes, d = 12: pointers per block = 1024; max blocks \( =12+1024+1024^2+1024^3\approx2^{30} \) blocks; size \( \approx4\text{ TB} \).
- **Disk accesses to read a block** at byte offset x through the inode: 1 (direct), 2 (single indirect), 3 (double), 4 (triple) data-related accesses (plus the inode if not cached).
- **FAT size:** for a disk of \( N \) blocks and entry of \( e \) bytes: \( N\cdot e \) bytes. FAT-16 has 16-bit entries (max \( 2^{16} \) clusters); FAT-32 uses 28 bits for cluster numbers.
- **Index block** with block size B and pointer size p holds \( B/p \) pointers; the maximum file size with a single-level index is \( (B/p)\times B \).

## 9.3 Free-space management
- **Bit vector (bitmap):** 1 bit per block; size \( \frac{\text{disk size}}{\text{block size}} \) bits. Fast to find contiguous free blocks. **Linked list** of free blocks, **grouping**, **counting** (address + count), **space maps**.
- Bitmap size example: 1 TB disk, 4 KB blocks: \( 2^{40}/2^{12}=2^{28} \) bits = 32 MB.

## 9.4 Directory implementation and file-system performance
- Linear list vs hash table directory. **Disk cache / buffer cache**, read-ahead, free-behind, write-behind.
- **Journaling** (log-structured) file systems for crash consistency. **Consistency checking** (fsck). Backup and recovery.
- Typical **inode** fields: mode, owner, size, timestamps, link count, block pointers (not the file name; the name is in the directory entry).
- Real systems: FAT, NTFS, ext2/3/4, ZFS, ReiserFS, XFS.

---

# 10. I/O AND DISK SCHEDULING

## 10.1 I/O hardware and software
- **Device controller**, **registers**, **device driver**.
- **I/O methods:** (1) **programmed I/O (polling)**: CPU busy-waits, (2) **interrupt-driven I/O**: CPU interrupted when the device is ready, (3) **DMA (direct memory access)**: a DMA controller transfers a block between device and memory without CPU involvement per byte, interrupting at the end. **Cycle stealing:** DMA takes bus cycles from the CPU. Burst mode transfers a block.
- **DMA steps:** CPU programs the controller (address, count, direction); the device transfers; the controller interrupts on completion.
- **Memory-mapped I/O** vs port-mapped (isolated) I/O.
- **Buffering** (single, double, circular), **caching**, **spooling** (printers spool), **device reservation**.
- **I/O software layers:** user-level I/O library, device-independent OS software, drivers, interrupt handlers, hardware.

## 10.2 Disk structure and timing
- Disk: platters, surfaces, tracks, cylinders, sectors. **Seek time** (move the arm to the track), **rotational latency** (average = half a rotation \( =\frac{1}{2}\cdot\frac{60}{\text{RPM}} \) seconds), **transfer time** \( =\frac{\text{bytes to transfer}}{\text{transfer rate}} \).
- **Disk access time** = seek + rotational latency + transfer time.
- **Disk capacity** = surfaces x tracks per surface x sectors per track x bytes per sector.
- Example: 7200 RPM -> one rotation = 8.33 ms, average rotational latency 4.17 ms.
- **Data transfer rate** = (bytes per track) x (rotations per second) for a full-track read.

## 10.3 Disk scheduling
Requests for cylinders; the head is at a known position.
| Algorithm | Rule | Notes |
|---|---|---|
| **FCFS** | in arrival order | fair, long seeks |
| **SSTF** | closest cylinder next | starvation possible; good throughput |
| **SCAN (elevator)** | sweep in one direction to the end, then reverse | no starvation; edge cylinders favoured |
| **C-SCAN** | sweep one way only, jump back, continue | uniform wait time |
| **LOOK** | like SCAN, but turn back at the last request | avoids the empty trip to the end |
| **C-LOOK** | like C-SCAN, turn back at the last request | |

### Worked example
Queue: 98, 183, 37, 122, 14, 124, 65, 67. Head at 53; cylinders 0-199.
- FCFS: 53->98 (45), 98->183 (85), 183->37 (146), 37->122 (85), 122->14 (108), 14->124 (110), 124->65 (59), 65->67 (2): total **640**.
- SSTF: 53->65 (12), 67 (2), 37 (30), 14 (23), 98 (84), 122 (24), 124 (2), 183 (59): total **236**.
- SCAN (moving toward 0 first): 53->37 (16), ->14 (23), ->0 (14), then ->65 (65), 67 (2), 98 (31), 122 (24), 124 (2), 183 (59): total **236**.
- LOOK (toward 0 first): 53->37 (16), 14 (23), then 65 (51), 67 (2), 98 (31), 122 (24), 124 (2), 183 (59): total **208**.
- C-LOOK (upward first): 53->65 (12), 67 (2), 98 (31), 122 (24), 124 (2), 183 (59), then jump to 14 (169), 37 (23): total counting the return jump \( =322 \); excluding the 169-cylinder jump it is 153. Check the question's convention.

## 10.4 RAID (brief)
- RAID 0: striping (no redundancy). RAID 1: mirroring. RAID 5: striping with distributed parity (tolerates one disk failure; capacity \( (n-1) \) disks). RAID 6: double parity. RAID 10: mirrored stripes.
- Disk **formatting**, **boot block**, **bad-block** handling, **swap space management**.

---

# 11. Formula sheet and traps

## Formulas
| Topic | Formula |
|---|---|
| Turnaround | \( TAT=CT-AT \) |
| Waiting | \( WT=TAT-BT \) |
| Response ratio (HRRN) | \( \frac{W+S}{S} \) |
| Deadlock-free resources | \( R\ge\sum(m_i-1)+1 \) |
| Need matrix | \( Need=Max-Allocation \) |
| Pages | \( \frac{\text{logical space}}{\text{page size}} \) |
| Page-table size | \( \text{pages}\times\text{PTE size} \) |
| EAT (TLB, 1-level) | \( h(t+m)+(1-h)(t+2m) \) |
| EAT (page faults) | \( (1-p)m+ps \) |
| Optimal page size | \( \sqrt{2se} \) |
| Average rotational latency | \( \frac12\cdot\frac{60}{RPM} \) |
| Disk access time | seek + rotation + transfer |
| Fork count | \( 2^n \) processes |
| Bitmap size | \( \frac{\text{disk size}}{\text{block size}} \) bits |

## Common traps
1. **Waiting time** counts only time in the ready queue; I/O time is not waiting time.
2. SRTF/SJF tie-breaking and arrival-time handling: re-evaluate at each arrival (SRTF).
3. A cycle in a RAG means deadlock only for **single-instance** resources.
4. **Unsafe is not the same as deadlocked.**
5. Belady's anomaly occurs for FIFO only (among the common ones); stack algorithms never show it.
6. Strict alternation violates **progress**, TSL violates **bounded waiting**.
7. For a semaphore, a negative value counts blocked processes only in the blocking implementation.
8. Page-table size depends on the **logical** address space; the frame-number width depends on the **physical** memory size.
9. Inverted page table size depends on physical memory.
10. With user-level threads, a blocking system call blocks the **entire** process.
11. Compaction needs execution-time binding.
12. Dirty-page replacement costs two disk operations.
13. The file name is not stored in the inode; link count is.
14. Disk scheduling: read whether the question counts the arm's return jump and whether SCAN goes to the physical end (SCAN) or the last request (LOOK).

---

# 12. Practice problems with solutions

1. **Fork.** `fork(); fork(); fork();` -> 8 processes total (7 new).
2. **FCFS.** P1(BT 5), P2(3), P3(8), all arrive at 0: WT = 0, 5, 8; average 4.33.
3. **SJF.** Same processes by SJF: order P2(3), P1(5), P3(8): WT = 0, 3, 8; average 3.67.
4. **RR.** Same, q = 2: P1 0-2, P2 2-4, P3 4-6, P1 6-8, P2 8-9, P3 9-11, P1 11-12, P3 12-16. CT: P1 = 12, P2 = 9, P3 = 16; WT: P1 = 7, P2 = 6, P3 = 8; average 7.
5. **Deadlock.** 4 processes each needing 3 units of a resource: minimum units to be deadlock-free \( =4\cdot2+1=9 \).
6. **Banker's.** In the worked example, can P1 request (1,0,2)? Request <= Need (1,2,2) and <= Available (3,3,2). After pretending: Available (2,3,0); the system is still safe (sequence P1, P3, P4, P0, P2), so grant.
7. **Paging.** 32-bit logical address, 8 KB pages, 4-byte PTE: pages \( =2^{32}/2^{13}=2^{19} \); page-table size \( =2^{19}\times4=2\text{ MB} \).
8. **Two-level.** 32-bit address, 4 KB pages, 4-byte PTE: 12-bit offset; 10 + 10 bits for two levels; each table exactly one page.
9. **TLB.** TLB lookup 10 ns, memory 100 ns, hit ratio 80%: \( EAT=0.8\cdot110+0.2\cdot210=88+42=130\text{ ns} \).
10. **TLB reach.** 64 entries, 4 KB pages: \( 256\text{ KB} \).
11. **Page fault.** Memory access 100 ns, fault service 10 ms, fault rate 1 in 100,000: \( EAT\approx100+10^{-5}\cdot10^7=200\text{ ns} \) (exactly \( 99.999+100 \approx 200 \)).
12. **Belady.** FIFO on `1 2 3 4 1 2 5 1 2 3 4 5`: 9 faults (3 frames), 10 faults (4 frames).
13. **LRU.** String `1 2 3 4 2 1 5 6 2 1 2 3 7 6 3 2 1 2 3 6` with 4 frames: 10 faults (recompute to verify your method).
14. **Frames.** Reference string with 7 distinct pages: any algorithm has at least 7 faults.
15. **Disk.** 7200 RPM, 200 sectors per track, 512 bytes per sector: rotation time 8.33 ms; time to transfer one sector \( =8.33/200\approx0.042\text{ ms} \).
16. **Inode.** 10 direct pointers, 1 single, 1 double indirect, block 1 KB, pointer 4 bytes (256 per block): maximum blocks \( =10+256+256^2=65{,}802 \); size \( \approx64.26\text{ MB} \).
17. **Bitmap.** 1 TB disk with 8 KB blocks: \( 2^{40}/2^{13}=2^{27} \) bits = 16 MB.
18. **Semaphore.** Semaphore initialized to 3; 5 `wait()` and 2 `signal()` calls complete: value \( =3-5+2=0 \) (with the busy-wait definition, the last wait blocks).
19. **Mutual exclusion.** Peterson's algorithm satisfies mutual exclusion, progress and bounded waiting; strict alternation fails progress.
20. **Threads.** Which is shared by threads of a process? Heap, global variables, open files. Not shared: stack, registers, program counter.

---

# 13. Study plan (about 3 weeks)

| Week | Focus | Practice |
|---|---|---|
| 1 | System calls, processes, threads, CPU scheduling, synchronization problems | 50 PYQs; hand-simulate Gantt charts |
| 2 | Deadlock (Banker's), memory management, paging, TLB, EAT | 50 PYQs; formula drills |
| 3 | Virtual memory, page replacement, file systems, disk scheduling, one timed mock | 40 PYQs |

**Tips:** memory management and virtual memory carry the most marks, so practise address-split, page-table and EAT calculations until they are automatic; simulate page-replacement strings by hand.

## Sources used
- GATE 2027 CS syllabus (IIT Madras): gate2027.iitm.ac.in
- Topic structure and weights: GATEiit, ML Hub, Careers360 (OS about 9 marks)
- Notes: Gate Vidyalay, PrepWiser, GATE CS Mastery, Gyanastra, IAE Academy, NPTEL (Silberschatz-based)
(Notes are written in original wording; verify uncertain details against Silberschatz.)
