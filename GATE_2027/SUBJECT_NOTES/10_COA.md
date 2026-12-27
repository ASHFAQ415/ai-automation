# 10 - Computer Organization and Architecture (GATE 2027 CS) - REWORDED SYLLABUS

**Weight:** about 9 marks (roughly 5-6 questions). Pipelining, cache and addressing/instruction-format questions dominate.
**Official 2027 text (Section 3):**
> *Instruction set and addressing modes. Design of the arithmetic and logic unit. Design of the control unit - hardwired and microprogrammed. Memory interfacing and hierarchy: performance, cache memory mapping. I/O interface, interrupt and DMA. Instruction pipelining and pipeline hazards.*

## What changed from 2026
| 2026 wording | 2027 wording | Effect |
|---|---|---|
| Machine instructions and addressing modes | Instruction set and addressing modes | renamed |
| ALU and data-path, CPU control design | design of the ALU; **design of the control unit: hardwired and microprogrammed** | control unit design now explicit |
| Memory hierarchy: cache, **main memory and secondary storage** | **memory interfacing** and hierarchy: **performance**, **cache memory mapping** | interfacing, performance and mapping named; **secondary storage dropped** |
| I/O interface (interrupt and DMA) | I/O interface, interrupt and DMA | same |
| Instruction pipelining, hazards | same | same |
Sources:. Because "main memory and secondary storage" is gone, **magnetic disk geometry and access-time questions are low priority for COA** (disk scheduling remains under "CPU and I/O scheduling" in Operating Systems).

## Contents
0. Textbooks and resources
1. Machine organization and performance basics
2. Instruction set and addressing modes
3. ALU design
4. Control unit: hardwired and microprogrammed
5. Memory interfacing and hierarchy
6. Cache memory mapping and performance
7. I/O interface, interrupts and DMA
8. Instruction pipelining and hazards
9. Formula sheet and traps
10. Practice problems with solutions
11. Study plan

---

# 0. Textbooks and resources

| Purpose | Resource |
|---|---|
| Most recommended for GATE | *Computer Organization* - Carl Hamacher, Zvonko Vranesic, Safwat Zaky (cache and pipelining are explained well) |
| Modern, widely used | *Computer Organization and Design: The Hardware/Software Interface* - Patterson and Hennessy (NPTEL IIT Delhi lectures are based on it) |
| Advanced | *Computer Architecture: A Quantitative Approach* - Hennessy and Patterson (NPTEL course reference) |
| Classic | *Computer System Architecture* and *Digital Logic and Computer Design* - Morris Mano |
| Alternative | *Computer Organization and Architecture* - William Stallings |
| Free video | NPTEL Computer Architecture and Organization; NPTEL Computer Organization (IIT Kharagpur) |
| Notes and formulas | PrepWiser COA notes, GATEiit COA formula sheet, IAE Academy COA formula sheet and PYQs, GATEguide 2027 COA article, ML Hub |

---

# 1. MACHINE ORGANIZATION AND PERFORMANCE BASICS

## 1.1 Basic organization
- **Von Neumann architecture:** a single memory for instructions and data (stored-program concept); **Harvard architecture:** separate instruction and data memories (modern CPUs use split L1 caches).
- **Main CPU registers:** **PC** (program counter), **IR** (instruction register), **MAR** (memory address register), **MDR/MBR** (memory data register), **accumulator**, general-purpose registers, **SP** (stack pointer), **status/flag register** (zero, sign, carry, overflow).
- **Buses:** address bus (width determines addressable memory, \( 2^{w} \) locations), data bus (width = word transferred), control bus.
- **Addressable memory:** with an address of \( k \) bits and byte-addressable memory: \( 2^k \) bytes. The **MAR** has \( k \) bits; the **MDR** has the word-size bits.

## 1.2 Instruction cycle
1. **Fetch:** MAR <- PC; read memory; IR <- MDR; PC <- PC + (instruction length).
2. **Decode.**
3. **Execute** (operand fetch, ALU operation, memory access, write-back).
4. **Interrupt check** at the end of an instruction.
- Micro-operations of the fetch: \( t_1:MAR\leftarrow PC \); \( t_2:MDR\leftarrow M[MAR],\ PC\leftarrow PC+1 \); \( t_3:IR\leftarrow MDR \).
- **Single-bus datapath:** one transfer per clock; **multi-bus** datapaths allow parallel transfers (fewer clocks per instruction).

## 1.3 CPU performance
- **CPU time** \( =IC\times CPI\times T_{clock}=\frac{IC\times CPI}{f} \) (IC = instruction count, CPI = average cycles per instruction).
- **Average CPI** \( =\sum_i f_i\cdot CPI_i \) (weighted by instruction class frequency).
- **MIPS** \( =\frac{f}{CPI\times10^6}=\frac{IC}{\text{time}\times10^6} \). MIPS can mislead across different ISAs.
- **Amdahl's law:** \( \text{Speedup}=\frac1{(1-f)+\frac fs} \) (f = fraction enhanced, s = speedup of that fraction). Upper bound as \( s\to\infty \): \( \frac1{1-f} \).
- Example: \( IC=10^9 \), CPI = 2, clock 2 GHz: time \( =\frac{10^9\times2}{2\times10^9}=1 \) s. Amdahl with \( f=0.8,\ s=4 \): speedup \( =\frac1{0.2+0.2}=2.5 \).
- **Execution time** is the true performance measure; compare machines by time, not clock speed or MIPS alone.
- **RISC vs CISC:**
| | RISC | CISC |
|---|---|---|
| Instructions | few, simple, fixed length | many, complex, variable length |
| Addressing modes | few | many |
| Memory access | only load/store | many instructions access memory |
| Registers | many (large register file) | fewer |
| Control unit | mostly **hardwired** | often **microprogrammed** |
| CPI | about 1 (pipelines easily) | higher, variable |
| Code size | larger | smaller |

---

# 2. INSTRUCTION SET AND ADDRESSING MODES

## 2.1 Instruction types and formats
- Categories: data transfer (load, store, move), arithmetic/logic, shift/rotate, control transfer (jump, branch, call, return), I/O, system.
- **Instruction format:** opcode + operand specifiers (registers, memory addresses, immediates), possibly mode bits.
- **Number of addresses per instruction:**
  - **3-address:** `ADD R1, R2, R3` (R1 <- R2 + R3).
  - **2-address:** `ADD R1, R2` (R1 <- R1 + R2).
  - **1-address (accumulator):** `ADD X` (ACC <- ACC + M[X]).
  - **0-address (stack machine):** `ADD` pops two operands, pushes the sum (postfix evaluation).
- **Evaluating** \( X=(A+B)*(C+D) \): 3-address: `ADD T1,A,B; ADD T2,C,D; MUL X,T1,T2` (3 instructions). 1-address (accumulator): `LOAD A; ADD B; STORE T; LOAD C; ADD D; MUL T; STORE X` (7 instructions). 0-address: `PUSH A; PUSH B; ADD; PUSH C; PUSH D; ADD; MUL; POP X` (8).
- **Instruction length** is fixed (RISC, usually 32 bits) or variable.
- **Field-size questions:** with a word of \( w \) bits, an opcode of \( o \) bits and registers of \( r \) bits each, an immediate field has \( w-o-\text{(register fields)} \) bits. Example: 32-bit instruction, 6-bit opcode, two 5-bit registers: 16-bit immediate (range \( -2^{15}\ldots2^{15}-1 \) in 2's complement). **Number of registers** with r-bit field: \( 2^r \). **Number of opcodes** with o bits: \( 2^o \).

## 2.2 Expanding opcodes
Using unused opcode space to encode instructions with fewer operands.
**Example:** 16-bit instruction, 4-bit address fields, 4-bit opcode.
- 3-address instructions use all 4-bit opcodes except some: say 14 three-address instructions (opcodes 0000-1101). The 2 spare codes (1110 and 1111) are extended by the next 4 bits: \( 2\times16=32 \) codes for 2-address instructions; if 30 are used, 2 spare codes remain, extended by 4 more bits: \( 2\times16=32 \) one-address instructions.
- Maximum: **14 three-address + 30 two-address + 32 one-address** (or other splits trading one type for another: each unused code at one level gives 16 codes at the next).

## 2.3 Addressing modes
| Mode | Effective address (EA) / operand | Memory accesses for the operand | Use |
|---|---|---|---|
| **Implied (implicit)** | operand implied by opcode (e.g. accumulator, stack) | 0 | `CLC`, stack ops |
| **Immediate** | operand is in the instruction | 0 | constants |
| **Register direct** | operand in register R | 0 | fast |
| **Register indirect** | EA = (R) | 1 | pointers |
| **Direct (absolute)** | EA = address field | 1 | globals |
| **Indirect (memory indirect)** | EA = M[address field] | 2 | pointers in memory |
| **Indexed** | EA = address field + (index register) | 1 | arrays |
| **Base-register** | EA = (base register) + displacement | 1 | relocation, segments |
| **Relative (PC-relative)** | EA = (PC) + offset | 1 (or 0 for branch target) | branches, position-independent code |
| **Auto-increment / auto-decrement** | EA = (R), then R <- R + d (or R <- R - d first) | 1 | array traversal, stack push/pop |
- Memory accesses per instruction = 1 (fetch) + operand accesses (+1 for a store/destination in memory).
- **Indexed vs base:** indexed (array element: constant base address, variable index); base-register (relocation: variable base, constant displacement).
- **PC-relative branch computation:** target = **PC (already incremented to the next instruction)** + offset (offset is in bytes or words, sign extended, often shifted left). Example: branch at address 2000, 4-byte instructions, offset field = +10 words: PC after fetch = 2004; target \( =2004+10\times4=2044 \). **Range** of an n-bit signed offset in words: \( -2^{n-1} \) to \( 2^{n-1}-1 \) words.
- **Advantages:** PC-relative and base-register modes make code **relocatable**; indirect addressing gives flexible pointers; auto-increment suits loops.
- **Stack:** SP-based; `PUSH`: SP <- SP - 1 (or decrement by word size), then store (grows downward); `POP` reverses.
- **Subroutine call:** push the return address (PC) onto the stack and jump; `RET` pops it. Nested calls use the stack (recursion depth d uses d frames).
- **Endianness:** **big-endian** stores the most significant byte at the lowest address; **little-endian** the least significant byte first. Example: 0x12345678 at address 100: big-endian `12 34 56 78`; little-endian `78 56 34 12`.
- **Alignment:** a word of size w should start at an address divisible by w (aligned access is faster).
- **Condition codes (flags):** Z, N (S), C, V set by ALU operations; branches test them.
- **Instruction set design:** orthogonality, completeness, regularity.

---

# 3. ALU DESIGN

(Circuits in detail are in the Digital Logic notes; here is the architectural view.)
- **ALU** performs arithmetic (add, subtract, multiply, divide), logical (AND, OR, XOR, NOT) and shift operations; inputs: two operands + a **function-select** code; outputs: result + **flags**.
- **1-bit ALU slice:** AND, OR, and a full adder, with a multiplexer selecting the operation; **n slices** form an n-bit ALU; subtraction via inverting B and \( C_{in}=1 \); comparison via subtraction and flag testing.
- **Adders:** ripple-carry (delay \( \propto n \)), carry-lookahead (\( G_i=A_iB_i \), \( P_i=A_i\oplus B_i \), \( C_{i+1}=G_i+P_iC_i \)), carry-select, carry-skip. **Delay of an n-bit CLA** is much smaller than that of a ripple adder (hierarchical lookahead: \( O(\log n) \)).
- **Shifter:** a **barrel shifter** shifts by any amount in one step using multiplexers (\( \log_2n \) mux layers for an n-bit word); logical, arithmetic and rotate shifts.
- **Multiplier hardware:** sequential shift-and-add uses a multiplicand register, an accumulator and a multiplier register (n cycles for n bits); **Booth's algorithm** handles signed 2's complement; **array multiplier** (combinational): about \( n^2 \) AND gates and \( n(n-1) \) full adders; **Wallace tree** reduces delay to \( O(\log n) \). Product of n-bit numbers needs \( 2n \) bits.
- **Division:** restoring and non-restoring (n cycles).
- **Overflow detection:** \( C_{in,MSB}\oplus C_{out,MSB} \).
- **Floating-point unit:** exponent comparison/alignment, significand add, normalize, round (see Digital Logic notes).
- **Latency of ALU operations** determines the clock period of a single-cycle design (the slowest instruction sets the clock: **single-cycle CPU** clock = longest instruction path; **multi-cycle** clock = longest step; **pipelined** clock = longest stage).

### Single-cycle vs multi-cycle vs pipelined
| Design | Clock period | CPI | Note |
|---|---|---|---|
| Single-cycle | longest instruction (e.g. load) | 1 | wasteful for short instructions |
| Multi-cycle | longest step | 3-5 (varies by instruction) | reuses hardware |
| Pipelined | longest stage + latch | about 1 (plus stalls) | needs hazard handling |

---

# 4. CONTROL UNIT: HARDWIRED AND MICROPROGRAMMED

The control unit generates the **control signals** that drive the datapath (register loads, ALU function, memory read/write, bus gating) in the correct sequence, based on the opcode, flags and timing.

## 4.1 Hardwired control
- Implemented as a **fixed combinational/sequential logic circuit**: **instruction decoder** + **timing (step) counter/ring counter** + control-signal logic (gates, PLA). Signals are Boolean functions of the opcode bits, step number, flags: e.g. \( PC_{out}=T_1+T_4\cdot BR\ldots \).
- **Fast** (no memory lookup), **expensive** and **inflexible** (changing the instruction set means redesign); suited to **RISC**. Design difficulty grows with the number of instructions.

## 4.2 Microprogrammed control
- Each machine instruction is implemented by a **microprogram**: a sequence of **microinstructions** stored in a **control memory (control store, ROM)**. A microinstruction specifies the control signals active in one clock cycle (a **microoperation**) plus **next-address** information.
- **Components:** control memory, **control address register (CAR, also microprogram counter, \( \mu PC \))**, **control data register (microinstruction register, \( \mu IR \))**, **sequencing logic** (increment, branch, map from opcode, subroutine support), **mapping logic** (opcode to starting microaddress: e.g. opcode \( \times \) k or opcode padded with zeros).
- **Execution:** fetch the microinstruction at CAR; place its control bits on the control lines; compute the next address (CAR + 1, a branch address in the microinstruction, or the mapped opcode address, or a return address).
- **Advantages:** flexible (change by rewriting the control store), easy to design complex CISC instruction sets, emulation, systematic. **Disadvantages:** **slower** (extra memory access per micro-step), control-store size.
- **Microinstruction formats:**
  - **Horizontal:** **wide**; one bit (or few) per control signal; many signals can be active in one microinstruction (high parallelism); **no or little decoding**; **fast**, but large control store width.
  - **Vertical:** **narrow**; signals grouped and **encoded** into fields (decoders needed); **less parallelism**, **slower** (decoding) but **smaller control store**.
  - **Control store size** = (number of microinstructions) x (microinstruction width). **Width** = (control-signal field bits) + (next-address field bits) [+ condition/branch select bits].
- **Encoding computation:** a group of \( m \) **mutually exclusive** signals needs \( \lceil\log_2(m+1)\rceil \) bits (the +1 is for "no signal active" in that group), or \( \lceil\log_2m\rceil \) if one signal is always active.
  Example: control signals divided into groups of 5, 3, 7 and 12 mutually exclusive signals: vertical encoding needs \( \lceil\log_26\rceil+\lceil\log_24\rceil+\lceil\log_28\rceil+\lceil\log_213\rceil=3+2+3+4=12 \) bits, versus **27** bits (5 + 3 + 7 + 12) in a horizontal format.
- **Next-address field** width = \( \lceil\log_2(\text{control store words})\rceil \) bits. Example: 1024-word control store -> 10-bit next-address field.
- **Nanoprogramming:** a two-level control store: a small **microstore** of pointers refers to a **nanostore** of nanoinstructions; reduces total storage when many microinstructions repeat.
- **Microprogram sequencing:** conditional branches use **condition flags** with a select field; microsubroutines; **dispatch** tables for opcode mapping.
- **Writable control store (WCS)** allows microprogram changes.
- **Cycles per instruction in microprogrammed designs** = (fetch microinstructions) + (execute microinstructions), each taking one control-store access time.

## 4.3 Hardwired vs microprogrammed
| | Hardwired | Microprogrammed |
|---|---|---|
| Speed | **faster** | slower |
| Flexibility | low (fixed logic) | **high** (change the ROM) |
| Design cost / complexity | high for large ISAs | simpler, systematic |
| Cost for complex ISA | high | lower |
| Typical use | RISC | CISC |
| Implementation | gates, PLA | control memory + sequencer |
| Modification | redesign | rewrite microprogram |

## 4.4 Datapath and control for a simple instruction
For `ADD R1, R2, R3` (3-address, register-register) on a single-bus datapath: fetch (3 steps) then: \( R2_{out}\to Y \); \( R3_{out}\), ALU add, \( \to Z \); \( Z_{out}\to R1_{in} \). The control unit issues, in each clock step, the listed signals. Number of **control steps** is a typical exam target.

---

# 5. MEMORY INTERFACING AND HIERARCHY

## 5.1 The memory hierarchy
- Registers -> L1 cache -> L2/L3 cache -> main memory (DRAM) -> secondary storage (disk/SSD; no longer named in 2027). Going down: **larger, slower, cheaper per bit**. Goal: speed of the fastest level, capacity of the largest.
- **Principle of locality:** **temporal** (recently used items are used again) and **spatial** (nearby items are used soon). Caches exploit both (spatial via blocks).
- **Memory technologies:** **SRAM** (flip-flop cells; fast, expensive, no refresh; caches); **DRAM** (capacitor + transistor; dense, cheap, needs periodic **refresh**; main memory); **ROM, PROM, EPROM, EEPROM, flash**.
- **DRAM addressing:** the address is **multiplexed** into a **row** address and a **column** address (RAS and CAS) to halve the number of address pins: a DRAM chip of \( 2^{2k} \) cells needs \( k \) address pins. **Refresh** overhead = (refresh time per row x number of rows) / refresh interval. **Synchronous DRAM (SDRAM), DDR** transfer on both clock edges.
- **Access time** (time from request to data) vs **cycle time** (minimum time between successive accesses; cycle time \( \ge \) access time, especially in DRAM). **Bandwidth** = word width / cycle time.

## 5.2 Memory interfacing (building memory from chips)
A memory chip of \( 2^a\times d \) bits has **\( a \) address lines**, **\( d \) data lines**, a **chip-select (CS)** pin and read/write controls.
- **Extending word width (parallel chips):** to build a memory of \( W \)-bit words from \( d \)-bit chips, place \( W/d \) chips side by side sharing the address lines; all are enabled together.
- **Extending depth (address space):** to build a memory with more words, place chips in groups; the **higher-order address bits** go to a **decoder** that generates the chip-selects; the low-order bits go to the chips' address pins.
- **Number of chips** \( =\frac{\text{total memory capacity (bits)}}{\text{chip capacity (bits)}} \) \( =\frac{\text{words}}{\text{chip words}}\times\frac{\text{word width}}{\text{chip width}} \).
- **Example:** build a \( 64K\times16 \) memory from \( 16K\times8 \) chips: width: 16/8 = 2 chips per row; depth: 64K/16K = 4 rows; **total 8 chips**. Address bus: 16 bits (A15-A0). Chips need 14 address lines (A13-A0); **A15 and A14 go to a 2-to-4 decoder** producing the four chip-select signals.
- **Example 2:** \( 4M\times32 \) from \( 1M\times8 \) chips: \( 4\times4=16 \) chips; address lines 22 (A21-A0), chips 20 (A19-A0), decoder takes A21, A20 (2-to-4).
- **Address ranges:** if the decoder uses the top address bits, chip group \( i \) covers \( i\times(\text{group size}) \) to \( (i+1)\times(\text{group size})-1 \). **Memory map** questions: given chip sizes and decoding, find which addresses select which chip, or which addresses are mapped twice (**partial decoding** causes aliasing/mirroring: unused address bits ignored).
- **Memory-mapped I/O:** I/O device registers share the memory address space (decoded like memory); **isolated (port) I/O** uses a separate address space with `IN`/`OUT` instructions.
- **Interleaved memory:** memory split into \( m \) **banks** so consecutive accesses can overlap.
  - **Low-order interleaving:** the **low address bits** select the bank, so consecutive addresses lie in different banks (good for sequential access; the usual choice).
  - **High-order interleaving:** the high bits select the bank (consecutive addresses in the same bank; helps modularity/fault isolation, not bandwidth).
  - With \( m \) banks each of access time \( t \), sequential accesses deliver up to \( m \) words per \( t \) (ideal); time to read \( n \) consecutive words with low-order interleaving: about \( t+(n-1)\frac tm \) (when pipelined). Bandwidth gain up to \( m \).
- **Memory capacity vs addressing:** a 32-bit address bus with byte addressing addresses 4 GB; with a 32-bit word and word addressing, 16 GB.
- **Number of address lines** \( =\log_2(\text{number of addressable locations}) \). **Data lines** = bits transferred per access.
- **ROM size with n address lines and m data lines:** \( 2^n\times m \) bits.

---

# 6. CACHE MEMORY MAPPING AND PERFORMANCE

## 6.1 Basics
- A **cache** is a small, fast memory between the CPU and main memory holding recently used **blocks (lines)**. Main memory and cache are divided into **blocks** of equal size (**block size = line size**); data moves between them one block at a time.
- **Hit:** the requested block is in the cache; **miss:** it is not (the block is fetched from the next level). **Hit ratio** \( h=\frac{\text{hits}}{\text{accesses}} \); miss ratio \( 1-h \).
- **Types of misses (the 3 Cs):** **compulsory** (first reference), **capacity** (cache too small), **conflict** (too many blocks mapping to the same set; absent in fully associative caches).
- **Physical address split** (byte-addressable memory): **tag | index (set) | block offset**.

## 6.2 Mapping functions
| Mapping | Where a block may go | Address fields | Pros / cons |
|---|---|---|---|
| **Direct-mapped** | exactly one line: \( \text{line}=\text{block number}\bmod\text{number of lines} \) | tag, **line index**, offset | simplest, fastest; **conflict misses** |
| **Fully associative** | **any** line | tag, offset (no index) | fewest conflict misses; **expensive** (compare all tags in parallel); needs a replacement policy |
| **k-way set associative** | any of the \( k \) lines in one set: \( \text{set}=\text{block number}\bmod\text{number of sets} \) | tag, **set index**, offset | compromise; common in practice |
- **Field widths** for physical address of \( A \) bits, cache size \( C \) bytes, block size \( B \) bytes, associativity \( k \):
  - **Offset bits** \( =\log_2B \).
  - **Number of lines** \( =C/B \); **number of sets** \( S=\frac{C}{B\cdot k} \).
  - **Index bits** \( =\log_2S \) (direct mapped: \( \log_2(C/B) \); fully associative: 0).
  - **Tag bits** \( =A-\text{index}-\text{offset} \).
- Direct-mapped is the special case \( k=1 \); fully associative is \( k=\) number of lines (\( S=1 \)).
- **Tag directory (tag store) size** \( =\text{number of lines}\times(\text{tag bits}+\text{valid bit}+\text{dirty bit if write-back}+\text{replacement/LRU bits}) \). **Total cache storage** = data + tag overhead.
- **Number of comparators** = \( k \) (set associative); number of lines (fully associative); 1 (direct mapped).

### Worked examples (32-bit physical address)
| Cache | Block | Associativity | Lines | Sets | Index | Offset | Tag |
|---|---|---|---|---|---|---|---|
| 64 KB | 64 B | direct (1-way) | 1024 | 1024 | 10 | 6 | **16** |
| 64 KB | 64 B | 4-way | 1024 | 256 | 8 | 6 | **18** |
| 32 KB | 64 B | 8-way | 512 | 64 | 6 | 6 | **20** |
| 64 KB | 64 B | fully assoc. | 1024 | 1 | 0 | 6 | **26** |
- Direct-mapped 64 KB, 64-byte blocks: tag store \( =1024\times(16+1)=17{,}408 \) bits (with a valid bit).
- **Which line does address 0x12345678 map to?** (64 KB direct, 64-byte blocks): block number = address / 64; line = block number mod 1024 (use the 10 index bits, bits 15-6).
- **Mapping trace:** direct-mapped cache with 8 lines; block references 0, 8, 16, 0 map to line 0 each time (all conflict): 4 misses even though the cache is mostly empty.
- **Associativity effect:** larger associativity lowers conflict misses but raises hit time and tag-comparison hardware.

## 6.3 Replacement and write policies
- **Replacement (for associative caches):** **LRU** (least recently used; best locality-based), **FIFO**, **random**, pseudo-LRU. **Optimal** is unrealizable. LRU hardware for k-way: \( \lceil\log_2(k!)\rceil \) bits per set (exact) or approximations.
- **Write hit policies:** **write-through** (write to both cache and memory; simple, consistent; slow without a **write buffer**) vs **write-back** (write only the cache; set the **dirty bit**; write the block to memory on replacement; fewer memory writes; more complex).
- **Write miss policies:** **write-allocate** (fetch the block, then write; usually with write-back) vs **no-write-allocate** (write directly to memory; usually with write-through).
- **Memory write traffic:** write-through writes every store to memory; write-back writes dirty blocks only on eviction.
- **Cache coherence** in multiprocessors (snooping, MESI): conceptual.
- **Virtually vs physically indexed caches:** to index in parallel with TLB lookup (VIPT) without aliasing, **cache size / associativity \( \le \) page size** (the index+offset bits must fit within the page offset).

## 6.4 Performance of the memory hierarchy
- **Average memory access time (AMAT)** with hit time \( t_c \) and miss penalty \( t_m \) (the time to bring the block):
\[ AMAT=t_c+(1-h)\,t_m \]
- If the hit time and miss handling are given as separate access times (**simultaneous/parallel** access of cache and memory): \( T_{avg}=h\,t_c+(1-h)\,t_m \). (**Hierarchical/sequential** access: a miss costs \( t_c+t_m \): \( T_{avg}=h\,t_c+(1-h)(t_c+t_m)=t_c+(1-h)t_m \).) Check which model the question uses.
- **Two-level cache:** \( AMAT=t_{L1}+m_{L1}\left(t_{L2}+m_{L2}\,t_{mem}\right) \), where \( m \) are **local** miss rates. **Global miss rate** of L2 \( =m_{L1}\times m_{L2} \).
- **CPI with memory stalls:** \( CPI=CPI_{base}+\text{(memory accesses per instruction)}\times\text{miss rate}\times\text{miss penalty (cycles)} \).
- **Miss penalty of a block:** \( t_{access}+(\text{words per block}-1)\times t_{transfer} \) (or with interleaving, fewer cycles).
- **Effective access time with a TLB and cache** combine multiplicatively (see the OS notes for paging).
- **Effect of block size:** larger blocks reduce compulsory misses (spatial locality) but increase the miss penalty and conflict/capacity misses beyond an optimum.

### Worked examples
- Hit time 1 ns, miss ratio 5%, miss penalty 100 ns: \( AMAT=1+0.05\times100=6 \) ns.
- Two levels: \( t_{L1}=1 \), \( m_{L1}=0.1 \); \( t_{L2}=10 \), \( m_{L2}=0.2 \) (local); memory 100: \( AMAT=1+0.1(10+0.2\times100)=1+0.1\times30=4 \) ns.
- **CPI with caches:** base CPI = 1; 30% of instructions are loads/stores; I-cache miss rate 2%, D-cache miss rate 5%, miss penalty 100 cycles: \( CPI=1+0.02\times100+0.3\times0.05\times100=1+2+1.5=4.5 \).
- **Cache-line transfer:** block of 4 words; first word 20 ns, subsequent 5 ns each: miss penalty \( =20+3\times5=35 \) ns.

---

# 7. I/O INTERFACE, INTERRUPTS AND DMA

## 7.1 I/O interface
- An **I/O interface (controller)** connects a peripheral to the bus: **data register**, **status register** (busy, ready, error), **control register**; handles data format and speed conversion, and device address decoding.
- **I/O addressing:** **memory-mapped I/O** (device registers in the memory address space; ordinary load/store instructions; reduces the memory space) vs **isolated (port-mapped) I/O** (separate I/O space, special `IN/OUT` instructions).
- **Data transfer modes:** programmed I/O (polling), interrupt-driven I/O, DMA.
- **Synchronous vs asynchronous transfer:** a common clock vs **handshaking** (request/acknowledge: **strobe** and **handshake** signalling). **Bus arbitration:** daisy chain, centralized parallel, distributed.
- **Bus bandwidth** \( =\text{bus width}\times\text{transfer rate}\) (e.g. 32-bit bus at 100 MHz: 400 MB/s). Device speed vs CPU speed mismatch motivates buffering.

## 7.2 Programmed I/O (polling)
- The CPU repeatedly **tests the status register** until the device is ready, then transfers the data: **busy waiting** wastes CPU time. For a device with rate \( R \) bytes/s and a poll that costs \( p \) cycles, the CPU needs to poll at least at rate \( R/\text{bytes per transfer} \).
- **CPU fraction spent polling** \( =\frac{\text{polls per second}\times\text{cycles per poll}}{\text{clock rate}} \).

## 7.3 Interrupt-driven I/O
- The device signals the CPU with an **interrupt request (IRQ)** when ready; the CPU finishes the **current instruction**, **saves the context** (PC, flags; registers by the ISR), identifies the source, executes the **interrupt service routine (ISR)**, restores the context and returns (`IRET`). No busy waiting.
- **Interrupt overhead per interrupt** \( =t_{context\ switch}+t_{service}+t_{return} \). **CPU fraction** \( =\frac{\text{interrupts per second}\times(\text{cycles per interrupt})}{\text{clock rate}} \). For \( n \) interrupts: \( T_{ISR,total}=n\,(t_{cs}+t_{svc}+t_{cr}) \).
- **Types:** hardware (maskable via INTR; non-maskable NMI), software (traps/exceptions: divide by zero, page fault, system call); **vectored** (the device supplies the ISR address/vector number; a vector table maps it) vs **non-vectored** (fixed address; the ISR polls to find the source).
- **Priority handling:** **daisy chain** (devices connected in series on an interrupt-acknowledge line; the closest device has the highest priority); **parallel priority** (a priority encoder with a mask register); **polling** (software).
- **Nested interrupts:** a higher-priority interrupt may interrupt a lower-priority ISR (needs a stack for contexts); **masking** and **interrupt enable/disable** (`EI/DI`) control this.
- **Interrupt latency** = time from the request to the first instruction of the ISR (includes finishing the current instruction).
- **Precise interrupts** in pipelines: the state must look as if all earlier instructions completed and none after started.
- The CPU checks for interrupts **at the end of each instruction** (not mid-instruction), except for exceptions that arise in an instruction.

## 7.4 Direct Memory Access (DMA)
- A **DMA controller (DMAC)** transfers a block between a device and main memory **without per-word CPU involvement**. The CPU **initializes** the DMAC with: memory start address, **word count**, direction, device; the DMAC then becomes **bus master**, transfers the words, and finally sends one **interrupt** at completion.
- **DMA registers:** address register, word-count register, control/status register.
- **DMA transfer modes:**
  - **Burst (block) mode:** the DMAC holds the bus for the whole block; the CPU is blocked for the duration (fast transfer, CPU stalled): CPU fraction blocked \( =\frac{y}{x+y} \) when the DMAC takes \( y \) cycles after \( x \) free cycles.
  - **Cycle stealing:** the DMAC takes the bus for **one cycle per word** and gives it back; the CPU is slowed slightly but not blocked for long.
  - **Transparent (hidden):** the DMAC uses the bus only when the CPU is not using it (no CPU slowdown; more complex).
- **Priority:** DMA requests normally have **higher priority** than CPU bus requests (and than interrupts, for bus access) because devices cannot wait.
- **Total CPU involvement for a block of size N words with DMA:** programming the DMAC (\( t_{setup} \)) + completion interrupt (\( t_{int} \)), independent of N (apart from stolen cycles). Without DMA (interrupt-driven): \( N\times(\text{interrupt overhead per word}) \).
- **When DMA beats interrupts:** large, fast transfers (disks, network); for **slow, small** transfers, interrupt/polled I/O is simpler.
- **I/O processors/channels:** selector and multiplexer channels.

### Worked examples
- **Cycle stealing:** a device transfers at 4 MB/s over a 32-bit bus; a memory cycle is 100 ns. Words per second \( =\frac{4\times10^6}{4}=10^6 \). Bus time stolen \( =10^6\times100\text{ ns}=0.1 \) s per second = **10%** of memory cycles.
- **Interrupt load:** a device interrupts 1000 times per second; each ISR takes 2000 cycles; CPU clock 1 GHz: CPU fraction \( =\frac{1000\times2000}{10^9}=0.2\% \).
- **Polling vs DMA:** a disk delivers a 4 KB block; DMA setup 1000 cycles + completion interrupt 500 cycles = 1500 cycles of CPU time for the whole block; polling would use CPU cycles for each of the 1024 words.

---

# 8. INSTRUCTION PIPELINING AND HAZARDS

## 8.1 Pipeline basics
- **Pipelining** overlaps the execution of multiple instructions by splitting execution into **stages**, each handled by a dedicated hardware unit; **throughput** rises, but the **latency** of a single instruction does not fall (it may rise slightly).
- **Classic 5-stage RISC pipeline:** **IF** (instruction fetch), **ID** (decode, register read), **EX** (execute/address calculation), **MEM** (memory access), **WB** (write-back).
- **Stage registers (latches)** between stages hold intermediate values; each adds a **latch delay**.
- **Pipeline clock period** \( \tau=\max_i(t_i)+t_{latch} \) (the slowest stage plus the latch overhead).

## 8.2 Timing formulas
For \( k \) stages and \( n \) instructions, with stage period \( \tau \) and ideal conditions (no stalls):
- **Pipelined time:** \( T_{pipe}=(k+n-1)\,\tau \): the first instruction takes \( k \) cycles; each subsequent instruction completes one cycle later.
- **Non-pipelined time:** \( T_{non-pipe}=n\cdot k\cdot\tau_{np} \) (with \( \tau_{np}=\sum t_i \) as the total instruction latency if each instruction takes the sum of the stage times).
- **Speedup** \( S=\frac{n\,k\,t_{stage}}{(k+n-1)\,\tau}\ \xrightarrow{n\to\infty}\ \frac{t_{non-pipe}}{\tau}\ \to k \) for equal stages.
- **Efficiency** \( =\frac{S}{k} \); **throughput** \( =\frac{n}{(k+n-1)\tau}\to\frac1\tau \).
- **With stalls:** \( CPI_{pipe}=1+\text{average stall cycles per instruction} \); \( \text{Speedup}=\frac{CPI_{non-pipe}\times\tau_{np}}{CPI_{pipe}\times\tau} \).
- **Unbalanced stages** limit speedup: the slowest stage sets \( \tau \).

### Worked example
Five stages with delays 200, 150, 200, 250 and 150 ps; latch delay 20 ps. \( \tau=250+20=270 \) ps. For \( n=100 \) instructions: \( T_{pipe}=(5+99)\times270=28{,}080 \) ps. Non-pipelined time (each instruction takes the total 950 ps): \( 100\times950=95{,}000 \) ps. **Speedup** \( =\frac{95{,}000}{28{,}080}\approx3.38 \), well below the ideal 5, because of the unbalanced stages and the latch overhead.

## 8.3 Pipeline hazards
A **hazard** prevents the next instruction from executing in its clock cycle; resolved by **stalling (bubbles)** or hardware tricks.

### Structural hazards
- Two instructions need the **same hardware resource** in the same cycle (e.g. a single memory port for instruction fetch and data access). Fixes: **replicate** the resource (separate instruction and data caches/memories; a register file with two read ports and one write port), or stall.

### Data hazards (dependences)
For instruction \( i \) followed by \( j \):
| Type | Condition | Occurs in simple in-order pipeline? |
|---|---|---|
| **RAW** (read after write, true dependence) | \( j \) reads a register that \( i \) writes | **yes** |
| **WAR** (write after read, anti-dependence) | \( j \) writes a register that \( i \) reads | only with out-of-order execution |
| **WAW** (write after write, output dependence) | both write the same register | only with out-of-order/multi-latency |
- **Solutions:** **forwarding (bypassing)** passes the ALU/MEM result directly to the input of the next instruction's EX stage; **stalls (bubbles)** insert no-ops; **compiler scheduling** reorders instructions; **register renaming** (dynamic scheduling) removes WAR/WAW.
- **Load-use hazard:** a load's data is available only at the end of MEM, so even with forwarding an instruction using it **immediately next** needs **1 stall cycle**. Without forwarding a dependent instruction right after needs **2 stalls** (if the register file writes in the first half of the cycle and reads in the second half) or 3 (if not). The number of stalls depends on the **distance** between the dependent instructions and the register file convention: always check the question's assumptions.
- **Example (5-stage, with full forwarding):** `LW R1,0(R2)` followed by `ADD R3,R1,R4` -> **1 stall**; `ADD R1,R2,R3` followed by `SUB R4,R1,R5` -> **0 stalls** (forwarding from EX/MEM).
- **Example (no forwarding, register write in the first half):** `ADD R1,R2,R3; SUB R4,R1,R5` -> the SUB's ID must follow the ADD's WB: **2 stalls**.

### Control hazards (branches)
- The next instruction address is unknown until the branch is resolved (in EX or ID), so fetched instructions may be wrong. **Branch penalty** = number of cycles lost.
- **Solutions:** **stall** until the branch resolves; **predict not taken**/predict taken (static); **delayed branch** (the compiler fills the **branch delay slot(s)** with useful instructions); **dynamic branch prediction** (branch history table with 1-bit or 2-bit saturating counters; branch target buffer); resolve branches **early** (in ID) to cut the penalty; **speculative execution** with flush on misprediction.
- **CPI with branches:** \( CPI=1+f_{branch}\times P(\text{taken or mispredicted})\times\text{penalty} \). Example: 20% branches, penalty 2 cycles on every branch: \( CPI=1+0.2\times2=1.4 \).
- **2-bit predictor:** needs two consecutive mispredictions to change the prediction; better for loops (one misprediction per loop exit instead of two).

### Total cycles with hazards
\( \text{cycles}=(k+n-1)+\text{(total stall cycles)} \).
Example: 5-stage pipeline, 10 instructions, 3 stall cycles in total: \( (5+10-1)+3=17 \) cycles.

## 8.4 Beyond the basic pipeline (conceptual)
- **Superpipelining** (deeper pipelines, shorter stages), **superscalar** (issue several instructions per cycle; ideal CPI < 1; dynamic scheduling, out-of-order execution, reorder buffer, reservation stations (Tomasulo)), **VLIW** (the compiler packs independent operations into long words), **multicore/SMT**.
- **Pipeline depth trade-off:** deeper pipelines raise the clock rate but increase the penalty of hazards and the latch overhead.
- **Instruction-level parallelism (ILP)** limits: data dependences, control dependences, resource conflicts.

---

# 9. Formula sheet and traps

## Formulas
| Topic | Formula |
|---|---|
| CPU time | \( IC\times CPI/f \) |
| MIPS | \( f/(CPI\times10^6) \) |
| Amdahl | \( 1/((1-f)+f/s) \) |
| Cache sets | \( C/(B\cdot k) \) |
| Tag bits | \( A-\log_2(\text{sets})-\log_2B \) |
| AMAT | \( t_c+(1-h)t_m \) |
| 2-level AMAT | \( t_1+m_1(t_2+m_2t_{mem}) \) |
| Pipelined time | \( (k+n-1)\tau \) |
| Pipeline clock | \( \max(t_i)+t_{latch} \) |
| Speedup (ideal) | \( \to k \) |
| CPI with stalls | \( 1+\text{stalls/instr} \) |
| Memory chips needed | total bits / chip bits |
| Address lines | \( \log_2(\text{locations}) \) |
| Microinstruction group bits | \( \lceil\log_2(m+1)\rceil \) |
| DMA cycle stealing | words/s \( \times \) cycle time |
| Interrupt CPU fraction | rate \( \times \) cycles / clock |
| Branch CPI | \( 1+f_b\times\text{penalty} \) |

## Common traps
1. **Tag bits:** subtract index **and** offset from the address length; fully associative has no index.
2. **Direct-mapped has 1 comparator**; fully associative has as many as there are lines.
3. **Hit time vs access time models** (parallel vs sequential cache/memory access) give different AMAT formulas.
4. **Write-back needs a dirty bit; write-through does not**; tag-store size includes valid/dirty/LRU bits only when stated.
5. **PC-relative:** the offset is added to the **incremented** PC.
6. **Indexed vs base-register** addressing differ in what is constant.
7. **Pipelined time** is \( (k+n-1)\tau \), not \( nk\tau \); **speedup never exceeds k**.
8. **Stalls depend on forwarding and register-file timing assumptions**; read the question.
9. **Microprogram width** includes the next-address field; **horizontal** is wide and fast, **vertical** is narrow and slower.
10. **Hardwired** is faster; **microprogrammed** is more flexible.
11. **DMA burst mode blocks the CPU; cycle stealing does not block it for long.**
12. Interrupts are recognized **between instructions**; DMA requests may be serviced **between bus cycles**.
13. **Low-order interleaving** puts consecutive addresses in different banks.
14. Secondary storage and disk geometry are **no longer named** in 2027 COA; do not spend time on them here.

---

# 10. Practice problems with solutions

1. **CPU time.** \( IC=2\times10^9 \), average CPI 1.5, clock 3 GHz: time \( =\frac{2\times10^9\times1.5}{3\times10^9}=1 \) s.
2. **Amdahl.** 40% of a program is sped up 10x: \( S=\frac1{0.6+0.04}=1.5625 \).
3. **Instruction field.** 32-bit instruction, 6-bit opcode, three 5-bit register fields: bits used 21; remaining 11 bits (function/shift field). With only two registers: 16-bit immediate.
4. **Expanding opcode.** 16-bit instructions, 4-bit fields: 14 three-address instructions leave 2 codes -> up to 30 two-address instructions (32 minus 2 spares) -> up to 32 one-address instructions.
5. **Addressing.** An instruction at 3000 (4 bytes) with PC-relative offset -5 words: PC after fetch 3004; target \( =3004-20=2984 \).
6. **Memory accesses.** `ADD R1, @X` (indirect, 2 accesses for the operand) with the instruction fetch: 3 memory accesses.
7. **Chips.** A \( 256K\times16 \) memory from \( 64K\times8 \) chips: \( \frac{256K}{64K}\times\frac{16}8=4\times2=8 \) chips. Address lines 18; each chip uses 16; the 2 high bits feed a 2-to-4 decoder.
8. **Cache fields.** 32-bit address, 16 KB, 4-way, 32-byte blocks: lines 512, sets 128, index 7, offset 5, tag \( 32-7-5=20 \).
9. **Tag store.** Direct-mapped 64 KB, 64-byte blocks, 32-bit address, 1 valid bit: \( 1024\times17 \) bits = 17,408 bits = 2176 bytes.
10. **Conflict.** Direct-mapped cache with 16 lines; blocks 3, 19, 35, 3 map to line 3 each (\( 19\bmod16=3,\ 35\bmod16=3 \)): 4 misses.
11. **AMAT.** Hit time 2 ns, miss rate 4%, miss penalty 60 ns: \( 2+0.04\times60=4.4 \) ns.
12. **CPI.** Base CPI 1.2; 35% memory references; miss rate 3%; miss penalty 50 cycles: \( 1.2+0.35\times0.03\times50=1.725 \) (counting data accesses only).
13. **Microprogram.** Signal groups of sizes 3, 7, 15 (mutually exclusive each): vertical bits \( 2+3+4=9 \) vs horizontal 25.
14. **Control store.** 512 microinstructions, each 40 bits: store size \( =512\times40=20{,}480 \) bits; next-address field 9 bits.
15. **DMA.** Cycle stealing: 1 MB/s device, 16-bit words, memory cycle 200 ns: \( 0.5\times10^6 \) words/s, bus time \( =0.5\times10^6\times200\text{ ns}=10\% \).
16. **Interrupts.** 5000 interrupts/s, 400 cycles each, 500 MHz CPU: \( \frac{5000\times400}{5\times10^8}=0.4\% \).
17. **Pipeline time.** 4 stages, \( \tau=10 \) ns, 50 instructions: \( (4+49)\times10=530 \) ns.
18. **Pipeline speedup.** Same, non-pipelined instruction latency 40 ns: \( \frac{50\times40}{530}\approx3.77 \).
19. **Stalls.** `LW R1,0(R2); ADD R3,R1,R5; SUB R6,R3,R7` (5-stage, forwarding): LW->ADD needs 1 stall; ADD->SUB needs 0: total 1 stall; for 3 instructions: \( (5+3-1)+1=8 \) cycles.
20. **Branch CPI.** 25% branches, 40% of them taken, penalty 3 cycles on taken branches only: \( CPI=1+0.25\times0.4\times3=1.3 \).

---

# 11. Study plan (about 3 weeks)

| Week | Focus | Practice |
|---|---|---|
| 1 | Performance, instruction formats, addressing modes, expanding opcodes, ALU and control unit (hardwired and microprogrammed) | 40 PYQs |
| 2 | Memory interfacing, interleaving, cache mapping, AMAT and CPI with caches | 40 PYQs (cache is the most frequent topic) |
| 3 | I/O, interrupts, DMA, pipelining and hazards, mock | 40 PYQs |

**Tips:** practise the cache address split and the pipeline-time formula until they take under a minute; for hazard questions, draw the stage diagram; for 2027 specifically, add one worked example each of microinstruction width computation and chip-based memory interfacing, which are newly explicit.

## Sources used
- Official GATE 2027 CS text for COA (IIT Madras): gate2027.iitm.ac.in
- 2027 wording changes: GATEguide, ML Hub
- Books and notes: GATE Overflow book lists (Hamacher/Zaky, Patterson/Hennessy, Mano), NPTEL, PrepWiser, GATEiit and IAE Academy formula sheets
(Notes are written in original wording; verify uncertain details against Hamacher or Patterson-Hennessy.)
