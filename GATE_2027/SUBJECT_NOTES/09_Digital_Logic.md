# 09 - Digital Logic (GATE 2027 CS)

**Weight:** about 5 marks (roughly 3 questions); a high-scoring section because the questions are short and mechanical.
**Official 2027 wording (reworded from 2026, nothing removed):**
> *Boolean algebra and minimization - algebraic technique, Karnaugh map, tabular method. Design of combinational and sequential circuits. Number representation and arithmetic (fixed and floating point).*

## What changed from 2026
The 2026 text said "Boolean algebra. Combinational and sequential circuits. Minimization. Number representations and computer arithmetic (fixed and floating point)". The 2027 text now **names the three minimization methods** (algebraic technique, Karnaugh map, tabular method) and says "**design of**" combinational and sequential circuits. GATE Overflow and other trackers treat this as a wording change, not a scope change. The tabular method (**Quine-McCluskey**) is therefore worth a short revision even though it is rarely asked directly.

## Contents
0. Textbooks and resources
1. Number systems and codes
2. Fixed-point arithmetic
3. Floating point (IEEE 754)
4. Boolean algebra
5. Minimization: algebraic, K-map, tabular
6. Combinational circuit design
7. Sequential circuits: latches and flip-flops
8. Counters and registers
9. Finite state machine design and timing
10. Formula sheet and traps
11. Practice problems with solutions
12. Study plan

---

# 0. Textbooks and resources

| Purpose | Resource |
|---|---|
| Standard GATE reference | *Digital Design* - M. Morris Mano (and Ciletti) |
| Deeper | *Switching and Finite Automata Theory* - Zvi Kohavi; *Digital Logic and Computer Design* - Mano |
| Indian-style | *Modern Digital Electronics* - R.P. Jain |
| Floating point / arithmetic | *Computer Organization and Design* - Patterson and Hennessy (arithmetic chapter) |
| Free video | NPTEL Digital Circuits and Systems (IIT Madras, IIT Kharagpur); Neso Academy digital electronics |
| Notes and formula sheets | PrepWiser digital logic notes (K-map topics are 13 official questions) and formula sheet, A2Z Prep, ML Hub, GATEguide 2027 DL article, GATE Overflow DL section |
| Tools | Logisim / Digital (free circuit simulators), online K-map solvers |

---

# 1. NUMBER SYSTEMS AND CODES

## 1.1 Positional number systems
- Base (radix) \( r \): digits \( 0\ldots r-1 \). Value of \( d_nd_{n-1}\ldots d_0.d_{-1}d_{-2}\ldots \) is \( \sum d_ir^i \).
- **Conversions:** decimal to base r: repeatedly divide by r (integer part, read remainders upward) and multiply the fraction by r (read integer parts downward). **Binary <-> octal:** group 3 bits; **binary <-> hex:** group 4 bits from the binary point.
- Number of digits needed for N in base r: \( \lfloor\log_rN\rfloor+1 \). **n bits represent** \( 2^n \) distinct values. To represent \( M \) distinct values you need \( \lceil\log_2M\rceil \) bits.
- A value is divisible by 2 iff the last bit is 0; by 4 iff the last two bits are 00.
- Example: \( (1101.101)_2=8+4+1+0.5+0.125=13.625 \). \( (255)_{10}=(FF)_{16}=(377)_8 \).
- Base trick: \( (x)_r\) with unknown base: set up the equation using place values (e.g. \( (31)_r=(25)_{10}\Rightarrow3r+1=25\Rightarrow r=8 \)).

## 1.2 Signed number representations (n bits)
| Representation | Range | Zeros | Negation |
|---|---|---|---|
| **Sign-magnitude** | \( -(2^{n-1}-1)\) to \( 2^{n-1}-1 \) | two (+0, -0) | flip the sign bit |
| **1's complement** | \( -(2^{n-1}-1)\) to \( 2^{n-1}-1 \) | two | flip all bits |
| **2's complement** | \( -2^{n-1}\) to \( 2^{n-1}-1 \) | one | flip all bits and add 1 |
| **Excess-K (biased)** | e.g. excess-\( 2^{n-1} \): \( -2^{n-1}\) to \( 2^{n-1}-1 \) | one | |
- **2's complement** is the standard: addition and subtraction use the same hardware; the value of an n-bit pattern is \( -b_{n-1}2^{n-1}+\sum_{i<n-1}b_i2^i \).
- **Range asymmetry:** in 2's complement there is one more negative number than positive; the most negative value (\( 1000\ldots0 \)) has no positive counterpart (negating it gives itself).
- **Sign extension:** replicate the sign bit to widen a number (2's complement and 1's complement).
- **Numbers of negative and positive values:** for n bits in 2's complement: \( 2^{n-1} \) negative numbers, zero, \( 2^{n-1}-1 \) positive.
- **Decimal value of an 8-bit 2's complement pattern:** `11110110` = \( -128+64+32+16+4+2=-10 \).
- Left shift multiplies by 2; **arithmetic right shift** (replicate the sign) divides by 2 (rounds toward minus infinity).

## 1.3 Codes
- **BCD (8421):** each decimal digit in 4 bits (only 0000-1001 valid). A byte holds two BCD digits (packed BCD). **BCD addition:** add the 4-bit groups; if the sum is above 9 or a carry came out, add 6 (0110) to that digit.
- **Excess-3:** BCD digit + 3; **self-complementing** (the 9's complement is obtained by inverting bits); 2421 is also self-complementing.
- **Gray code:** successive values differ in exactly one bit. **Binary to Gray:** \( g_{n-1}=b_{n-1} \), \( g_i=b_{i+1}\oplus b_i \) (i.e. \( g=b\oplus(b\gg1) \)). **Gray to binary:** \( b_{n-1}=g_{n-1} \), \( b_i=b_{i+1}\oplus g_i \). The 4-bit Gray sequence: 0000, 0001, 0011, 0010, 0110, 0111, 0101, 0100, 1100, ...
- **ASCII:** 7-bit (128 characters; 'A' = 65, 'a' = 97, '0' = 48); extended 8-bit; Unicode.
- **Parity bit** for error detection (see Computer Networks).
- Weighted vs non-weighted codes (Gray and excess-3 are non-weighted).

---

# 2. FIXED-POINT ARITHMETIC

## 2.1 Binary addition and subtraction
- **Unsigned addition:** overflow = carry out of the MSB.
- **2's complement addition:** the carry out of the MSB is discarded. **Overflow** occurs iff **both operands have the same sign and the result has the opposite sign**; equivalently, \( \text{carry into MSB}\ \oplus\ \text{carry out of MSB}=1 \). Adding operands of opposite signs **never** overflows.
- **Subtraction** \( A-B=A+(\text{2's complement of }B) \). Using 1's complement: end-around carry (add the carry back).
- A single adder with XOR gates on the B input and carry-in = 1 for subtraction implements an **adder-subtractor**: \( B\oplus M \) and \( C_{in}=M \) (M = 0 add, 1 subtract).
- **Examples (4-bit 2's complement):** \( 0111+0001=1000 \): positive + positive = negative: overflow (7 + 1 = 8 out of range). \( 1000-0001=1000+1111=10111 \): drop the carry, result \( 0111 \): negative - positive = positive: overflow (-8 - 1 = -9).
- **Flags:** Z (zero), N (negative/sign), C (carry), V (overflow).

## 2.2 Multiplication and division
- **Shift-and-add multiplication:** n-bit x n-bit product needs \( 2n \) bits.
- **Booth's algorithm:** examine multiplier bit pairs \( (q_i,q_{i-1}) \): 00 or 11: shift only; 01: add the multiplicand then shift; 10: subtract then shift. Handles signed 2's complement; efficient for runs of 1s. **Radix-4 (modified) Booth** halves the number of partial products.
- **Division:** restoring and non-restoring algorithms (n steps).
- Multiplying by \( 2^k \) = left shift by k; dividing = right shift.
- Product of an m-bit and an n-bit unsigned number needs \( m+n \) bits. Sum of n-bit numbers needs \( n+1 \) bits.

## 2.3 Fixed-point representation
- A fixed-point number with \( m \) integer bits and \( f \) fractional bits (a Qm.f format) has resolution \( 2^{-f} \). Unsigned range \( 0 \) to \( 2^m-2^{-f} \). 2's complement range \( -2^{m-1} \) to \( 2^{m-1}-2^{-f} \) (m includes the sign bit).
- Example: 8 bits as Q4.4 unsigned: resolution 1/16 = 0.0625, max \( 15.9375 \).
- Fixed point has uniform spacing; floating point has relative precision.

---

# 3. FLOATING POINT (IEEE 754)

## 3.1 Formats
\[ \text{value}=(-1)^s\times1.f\times2^{(e-\text{bias})}\quad(\text{normalized}) \]
| Format | Total | Sign | Exponent | Fraction (mantissa) | Bias |
|---|---|---|---|---|---|
| **Single (float)** | 32 | 1 | 8 | 23 | 127 |
| **Double** | 64 | 1 | 11 | 52 | 1023 |
- **Normalized:** exponent field \( 1\le e\le254 \) (single), implied leading 1 (the **hidden bit**) -> 24 bits of precision (single), 53 (double). Actual exponent range \( -126\ldots+127 \) (single).
- **Special cases (single):**
| Exponent field | Fraction | Meaning |
|---|---|---|
| 0 | 0 | \( \pm0 \) |
| 0 | non-zero | **denormal (subnormal):** \( (-1)^s\times0.f\times2^{-126} \) (no hidden bit) |
| 255 | 0 | \( \pm\infty \) |
| 255 | non-zero | **NaN** |
- **Largest finite single** \( \approx(2-2^{-23})\times2^{127}\approx3.4\times10^{38} \). **Smallest normalized** \( 2^{-126}\approx1.18\times10^{-38} \). **Smallest denormal** \( 2^{-149} \). Machine epsilon (relative spacing) \( 2^{-23}\approx1.19\times10^{-7} \) (single), \( 2^{-52} \) (double). About 7 decimal digits (single), 15-16 (double).
- **Number of normalized positive single-precision numbers:** \( 254\times2^{23} \).
- **Spacing** between adjacent floats near \( 2^E \) is \( 2^{E-23} \) (single): gaps double each time the exponent increases, so **absolute error grows with magnitude** and **relative error stays about constant**. Not every decimal fraction (e.g. 0.1) is exactly representable.
- **Comparison:** positive floats compare like integers (the layout sorts them), which is why the exponent is biased.
- **Older/other formats** (as GATE questions define them): a custom format with k exponent bits, m fraction bits and bias \( 2^{k-1}-1 \) follows the same rules.

## 3.2 Conversion examples
- **Decimal to IEEE single:** \( 12.375=1100.011_2=1.100011\times2^3 \). Exponent \( 3+127=130=10000010_2 \); fraction `10001100000000000000000`; sign 0. Hex **0x41460000**.
- **Decimal \( -0.15625 \):** \( -0.00101_2=-1.01\times2^{-3} \): exponent \( -3+127=124=01111100 \); fraction `0100...0`; sign 1; hex **0xBE200000**.
- **Hex to decimal:** 0xC0A00000: sign 1; exponent `10000001` = 129 -> \( 2^{2} \); fraction `0100...` -> 1.25; value \( -1.25\times4=-5.0 \).
- **Precision lost:** converting a 32-bit integer larger than \( 2^{24} \) to single precision may lose low bits (24-bit significand).

## 3.3 Floating-point arithmetic
- **Addition/subtraction:** (1) align the exponents (shift the smaller number's significand right by the exponent difference); (2) add/subtract significands; (3) **normalize** (shift and adjust the exponent); (4) round; (5) check for overflow/underflow.
- **Multiplication:** add the exponents (subtract one bias), multiply the significands, normalize, round, set the sign by XOR.
- **Guard, round and sticky bits** keep accuracy during alignment. **Rounding modes:** round to nearest even (default), toward zero, toward \( +\infty \), toward \( -\infty \).
- **Floating-point addition is not associative:** \( (a+b)+c\ne a+(b+c) \) (e.g. adding a tiny number to a huge one loses it). Adding a very small number to a very large one gives the large number unchanged.
- **Overflow** -> \( \infty \); **underflow** -> denormal or 0; \( 0/0 \) -> NaN; \( x/0 \) -> \( \infty \).
- **Cancellation:** subtracting nearly equal numbers loses significant digits.

---

# 4. BOOLEAN ALGEBRA

## 4.1 Postulates and theorems
| Law | AND form | OR form |
|---|---|---|
| Identity | \( A\cdot1=A \) | \( A+0=A \) |
| Null (dominance) | \( A\cdot0=0 \) | \( A+1=1 \) |
| Idempotent | \( A\cdot A=A \) | \( A+A=A \) |
| Complement | \( A\cdot A'=0 \) | \( A+A'=1 \) |
| Involution | \( (A')'=A \) | |
| Commutative, associative | yes | yes |
| Distributive | \( A(B+C)=AB+AC \) | \( A+BC=(A+B)(A+C) \) |
| Absorption | \( A(A+B)=A \) | \( A+AB=A \) |
| **Redundancy / simplification** | \( A(A'+B)=AB \) | \( A+A'B=A+B \) |
| **De Morgan** | \( (AB)'=A'+B' \) | \( (A+B)'=A'B' \) |
| Adjacency (combining) | \( (A+B)(A+B')=A \) | \( AB+AB'=A \) |
| **Consensus** | \( (A+B)(A'+C)(B+C)=(A+B)(A'+C) \) | \( AB+A'C+BC=AB+A'C \) |
- **Duality:** swap AND with OR and 0 with 1 in an identity to get another valid identity. The **dual** of a function \( f \): \( f^d(x)=\overline{f(\bar x)} \). A function is **self-dual** if \( f=f^d \).
- **De Morgan generalized:** \( \overline{f(x_1,\ldots,x_n,+,\cdot)}=f(\bar x_1,\ldots,\bar x_n,\cdot,+) \).
- **XOR properties:** \( A\oplus B=AB'+A'B \); \( A\oplus A=0 \); \( A\oplus A'=1 \); \( A\oplus0=A \); \( A\oplus1=A' \); commutative and associative; \( A\oplus B\oplus C \) = 1 iff an **odd** number of inputs are 1 (odd parity); XNOR \( A\odot B=(A\oplus B)'=AB+A'B' \). \( A(B\oplus C)=AB\oplus AC \).
- \( A+A'B=A+B \) and \( A(A'+B)=AB \) cut many questions short.

## 4.2 Canonical forms
- **Minterm** \( m_i \): product (AND) of all variables, each in true or complemented form, equal to 1 for exactly one input combination. **Maxterm** \( M_i \): sum (OR) of all variables, equal to 0 for exactly one combination. \( M_i=\overline{m_i} \).
- **Canonical SOP** (sum of minterms) \( F=\sum m(\ldots) \); **canonical POS** (product of maxterms) \( F=\prod M(\ldots) \) over the **remaining** indices. \( \sum m(\text{set})=\prod M(\text{complement set}) \).
- **Counts:** n variables: \( 2^n \) minterms; **\( 2^{2^n} \) distinct Boolean functions**; **\( 2^{2^{n-1}} \) self-dual functions** (for n = 2: 4); number of functions that depend on exactly... (inclusion-exclusion). Number of **monotone** (unate) functions grows quickly (Dedekind numbers: 3, 6, 20, 168 for n = 1..4).
- A function of n variables has a minimum SOP with at most \( 2^{n-1} \) terms (parity function needs all \( 2^{n-1} \) minterms: no simplification).
- **Functionally complete sets:** {NAND}, {NOR}, {AND, NOT}, {OR, NOT}, {AND, XOR with constant 1 ...} (XOR with 1 gives NOT, so {AND, XOR, 1}). {AND, OR} and {XOR, AND without 1} are not complete.

## 4.3 Logic gates
| Gate | Output | Universal? |
|---|---|---|
| AND, OR, NOT | basic | |
| **NAND** | \( (AB)' \) | **yes** |
| **NOR** | \( (A+B)' \) | **yes** |
| XOR | \( A\oplus B \) | no |
| XNOR | \( (A\oplus B)' \) | no |
- **NAND-only implementations:** NOT: 1 NAND (tie inputs); AND: 2 NANDs; OR: 3 NANDs; XOR: 4 NANDs; XNOR: 5 NANDs.
- **NOR-only implementations:** NOT: 1 NOR; OR: 2 NORs; AND: 3 NORs; XOR: 5 NORs.
- SOP maps naturally to a **two-level NAND-NAND** circuit; POS to **NOR-NOR**.
- **Fan-in and fan-out;** noise margin; propagation delay (gate delay), and **a circuit's critical path delay** = longest sum of gate delays from input to output.
- **Gate counts:** a 2-input gate count for an n-input AND/OR tree: \( n-1 \) gates, depth \( \lceil\log_2n\rceil \).

### Examples
- \( F=AB+A'C+BC=AB+A'C \) (consensus removes BC).
- \( (A+B)(A+C)=A+BC \).
- \( A+A'B+A'B'C=A+B+C \): \( A+A'B=A+B \); then \( A+B+A'B'C\) -> \( (A+B)+(A+B)'C=A+B+C \) (since \( A'B'=(A+B)' \)).

---

# 5. MINIMIZATION

## 5.1 Algebraic technique
Apply the laws of section 4: combine adjacent terms, absorb, use consensus, and factor. Fast for small expressions; no guarantee of minimality.
- Steps: expand to SOP, remove duplicates, use \( AB+AB'=A \), \( A+A'B=A+B \), consensus; check redundancy.
- **Literal count** and **number of terms** measure cost. A **prime implicant** cannot be reduced further (no literal can be removed).

## 5.2 Karnaugh map (K-map)
- A grid with cells for minterms, arranged in **Gray code order** so that **adjacent cells differ in one variable** (including wrap-around edges: left-right and top-bottom, and the four corners).
- Grids: 2 variables 2x2, 3 variables 2x4, 4 variables 4x4, 5 variables two 4x4 maps (also mirror adjacency), 6 variables four 4x4.
- **Grouping rules:** group 1s (for SOP) in rectangles of size \( 1,2,4,8,16\ldots=2^k \); **a group of \( 2^k \) cells removes k variables**; make groups as large as possible; groups may overlap; every 1 must be covered by at least one group; use the fewest groups.
- Reading a group: keep the variables that are constant across the group (as true or complemented literal); drop those that change.
- **POS:** group the **0s** to get \( F' \) in SOP, then complement (or read each group as a sum term with inverted literals).
- **Don't-care** conditions (X): may be used as 1 to enlarge groups but need not be covered.
- **Terms:**
  - **Implicant:** any group of 1s (a product term implying F).
  - **Prime implicant (PI):** a group that cannot be enlarged.
  - **Essential prime implicant (EPI):** a PI that covers at least one 1 not covered by any other PI; it must be in every minimal cover.
  - **Minimal SOP:** all EPIs plus the fewest PIs for the remaining 1s (may have more than one solution).
- **Number of PIs / EPIs** are common GATE asks.
- **K-map facts:** a map with all 1s gives F = 1; single isolated 1s need full minterms; the **checkerboard** (XOR/XNOR) pattern has no adjacent 1s, so no simplification (parity functions: minimal SOP has \( 2^{n-1} \) terms).

### Worked example
\( F(A,B,C,D)=\sum m(0,1,2,5,8,9,10) \).
| AB \ CD | 00 | 01 | 11 | 10 |
|---|---|---|---|---|
| 00 | 1 (m0) | 1 (m1) | 0 | 1 (m2) |
| 01 | 0 | 1 (m5) | 0 | 0 |
| 11 | 0 | 0 | 0 | 0 |
| 10 | 1 (m8) | 1 (m9) | 0 | 1 (m10) |
- Group of 4 (corners and edges): m0, m1, m8, m9 -> \( B'C' \).
- Group of 4: m0, m2, m8, m10 -> \( B'D' \).
- Group of 2: m1, m5 -> \( A'C'D \).
- **Minimal SOP:** \( F=B'C'+B'D'+A'C'D \) (3 prime implicants; verified against the truth table).

### Example with don't cares
\( F=\sum m(1,3,7,11,15)+d(0,2,5) \): group \( m_3,m_7,m_{11},m_{15} \) -> \( CD \); group \( m_1,m_3,m_5(d),m_7 \) -> \( A'D \); result \( F=A'D+CD \).

## 5.3 Tabular method (Quine-McCluskey)
A systematic, programmable algorithm that finds all prime implicants and then a minimal cover. Works for any number of variables.
1. List all **minterms (and don't cares)** in binary and group them by the **number of 1s**.
2. Compare each group with the next one; combine two terms that differ in **exactly one bit**, replacing that bit with a dash (-). Mark the combined terms as used.
3. Repeat on the new terms until no more combining is possible. **Unmarked terms are the prime implicants.**
4. Build a **prime implicant chart** (rows = PIs, columns = minterms **excluding don't cares**). Select **essential PIs** (columns covered by a single PI); then cover the remaining minterms with the fewest PIs (**Petrick's method** for cyclic cases).
- Worked sketch for \( \sum m(0,1,2,5,8,9,10) \): size-2 combos: (0,1)=000-, (0,2)=00-0, (0,8)=-000, (1,5)=0-01, (1,9)=-001, (2,10)=-010, (8,9)=100-, (8,10)=10-0. Size-4: (0,1,8,9)=-00-, (0,2,8,10)=-0-0. Unused: (1,5) = 0-01. Prime implicants: \( B'C' \), \( B'D' \), \( A'C'D \); m5 is covered only by (1,5), so \( A'C'D \) is essential; the other two cover the remaining minterms. Same answer as the K-map.
- Complexity grows exponentially with the number of variables; the number of prime implicants of an n-variable function can be as large as \( 3^n/n \).

## 5.4 Choosing a method
| Method | Best for |
|---|---|
| Algebraic | quick manipulation, proofs, small expressions |
| K-map | up to 4-5 variables, by hand |
| Tabular (QM) | many variables, algorithmic/computer implementation |

---

# 6. COMBINATIONAL CIRCUIT DESIGN

Output depends **only on the present inputs** (no memory). Steps: specify -> truth table -> minimize -> draw.

## 6.1 Adders and subtractors
- **Half adder (HA):** \( S=A\oplus B \), \( C=AB \). 1 XOR + 1 AND.
- **Full adder (FA):** \( S=A\oplus B\oplus C_{in} \); \( C_{out}=AB+C_{in}(A\oplus B)=AB+BC_{in}+AC_{in} \). Built from **2 half adders + 1 OR gate**. A full adder is a **majority function** for the carry.
- **Ripple-carry adder (n-bit):** n full adders chained; delay \( \approx n\times t_{carry} \) (grows linearly: \( 2n \) gate delays for the carry chain in the usual model, with the sum available shortly after). Cheap but slow.
- **Carry-lookahead adder (CLA):** define **generate** \( G_i=A_iB_i \) and **propagate** \( P_i=A_i\oplus B_i \) (or \( A_i+B_i \)). Then \( C_{i+1}=G_i+P_iC_i \). Unrolling: \( C_1=G_0+P_0C_0 \); \( C_2=G_1+P_1G_0+P_1P_0C_0 \); \( C_3=G_2+P_2G_1+P_2P_1G_0+P_2P_1P_0C_0 \). All carries are computed in **parallel** (two-level logic), so the delay is almost independent of n for a block, but the gate fan-in grows; large adders use **hierarchical lookahead** (delay \( O(\log n) \)).
- **Half subtractor:** \( D=A\oplus B \), \( B_{out}=A'B \). **Full subtractor:** \( D=A\oplus B\oplus B_{in} \); \( B_{out}=A'B+(A\oplus B)'B_{in} \).
- **Adder/subtractor:** XOR on B and \( C_{in}=M \).
- **BCD adder:** binary adder + correction (add 6 if sum > 9 or carry).
- **Carry-select, carry-skip** adders reduce delay.
- **Delay computations:** with gate delay \( \tau \) for each gate, a full adder's carry delay is \( 2\tau \) (AND then OR) in the usual model; an n-bit ripple adder total delay \( \approx2n\tau \) for the final carry.

## 6.2 Multiplexers (MUX) and demultiplexers
- **\( 2^n \):1 MUX:** \( 2^n \) data inputs, **n select lines**, 1 output; output = \( \sum m_iD_i \). A 2:1 MUX: \( Y=S'I_0+SI_1 \).
- **Implementing functions with a MUX:** an n-variable function with a \( 2^n \):1 MUX (inputs tied to 0/1 per truth table); **a \( 2^{n-1} \):1 MUX** suffices for an n-variable function (use one variable as data input: \( 0,1,X,X' \)).
- **MUX trees:** a \( 2^n \):1 MUX built from 2:1 MUXes needs \( 2^n-1 \) of them; a 4:1 from 2:1: 3; 8:1 from 4:1: 2 + ... (8:1 from 4:1 MUXes: 2 for data + 1 for combining via a 2:1, i.e., 2 x 4:1 + 1 x 2:1).
- **DEMUX:** 1 input to \( 2^n \) outputs selected by n lines. A DEMUX with the data input tied to 1 acts as a **decoder**.
- A MUX with k data inputs implements any function of \( \log_2k \) variables (a universal logic block); the **MUX is a universal** circuit (with constants and inverters).

## 6.3 Decoders and encoders
- **n-to-\( 2^n \) decoder:** exactly one output is 1 (minterm generator), with an optional enable input. **Implementing functions:** a decoder plus OR gates (sum of minterms), or NAND gates for active-low outputs.
- **Cascading decoders:** a 4-to-16 decoder from 2-to-4 decoders: 4 decoders for the outputs + 1 for selecting = **5**; a 3-to-8 from 2-to-4 decoders: 2 (using enable) + a NOT gate (or 2 decoders and inverter on the third input). 5-to-32 from 3-to-8: \( 4+1 \) = 5.
- **Encoder:** \( 2^n \) inputs -> n outputs (one input active). **Priority encoder:** handles multiple active inputs, outputs the highest priority's index plus a valid bit.
- **Comparator:** \( A>B \), \( A=B \), \( A<B \) outputs; a 1-bit equality is XNOR; n-bit equality is the AND of n XNORs.
- **Parity generator/checker:** XOR tree; even parity bit \( P=D_0\oplus D_1\oplus\cdots \).
- **Code converters:** BCD to excess-3, binary to Gray (XOR of adjacent bits).
- **Seven-segment decoders.**
- **Programmable logic:** **ROM** (fixed AND plane = full decoder, programmable OR plane; size \( 2^n\times m \) bits implements m functions of n variables); **PLA** (programmable AND and OR planes; only needed product terms); **PAL** (programmable AND, fixed OR); FPGA (lookup tables).
- **Number of ROM bits** for an n-input, m-output function: \( 2^n\times m \).

## 6.4 Hazards (glitches)
- **Static-1 hazard:** output should stay 1 but momentarily drops to 0 on a single input change; in SOP circuits it arises when adjacent 1s on the K-map are covered by **different** product terms. **Static-0 hazard** (in POS circuits). **Dynamic hazard:** multiple output transitions on a single input change.
- **Removing static-1 hazards:** add **redundant (consensus) product terms** covering the transition (a group spanning the boundary). Example: \( F=AB+A'C \) has a hazard when A changes with \( B=C=1 \); adding \( BC \) removes it: \( F=AB+A'C+BC \).
- A **hazard-free** two-level SOP implementation requires **all prime implicants** (sum of all PIs).
- Hazards matter for asynchronous circuits; synchronous (clocked) circuits ignore glitches if outputs are sampled after settling.

---

# 7. SEQUENTIAL CIRCUITS: LATCHES AND FLIP-FLOPS

Output depends on **present inputs and past state** (memory). **Synchronous** sequential circuits change state on a **clock**; asynchronous ones depend on input changes directly.

## 7.1 Latches (level-sensitive)
- **SR latch (NOR gates):** \( S=R=1 \) is **forbidden/invalid** (both outputs 0, then indeterminate); \( S=R=0 \) holds; \( S=1 \) sets (Q = 1); \( R=1 \) resets. **SR latch (NAND gates):** inputs active low; \( \bar S=\bar R=0 \) is invalid.
- **Gated SR latch:** an enable (clock) input. **D latch:** \( S=D,\ R=D' \); transparent when the enable is high, so output follows D (no invalid state).
- Latches are **level triggered**: they pass changes during the whole clock-high interval.

## 7.2 Flip-flops (edge-triggered)
A flip-flop samples inputs only at the **clock edge** (rising or falling), so the output changes once per clock. A **master-slave** flip-flop is two latches in series with opposite clock phases.

| Flip-flop | Characteristic equation | Excitation (to get \( Q\to Q^+ \)) |
|---|---|---|
| **SR** | \( Q^+=S+R'Q \) with \( SR=0 \) | 0->0: S=0, R=X; 0->1: S=1, R=0; 1->0: S=0, R=1; 1->1: S=X, R=0 |
| **D** | \( Q^+=D \) | D = \( Q^+ \) |
| **JK** | \( Q^+=JQ'+K'Q \) | 0->0: J=0, K=X; 0->1: J=1, K=X; 1->0: J=X, K=1; 1->1: J=X, K=0 |
| **T** | \( Q^+=T\oplus Q \) | 0->0: T=0; 0->1: T=1; 1->0: T=1; 1->1: T=0 |
- **JK** truth table: \( J,K=00 \) hold; \( 01 \) reset; \( 10 \) set; \( 11 \) toggle. The invalid SR state is replaced by **toggle**.
- **Race-around condition:** in a **level-triggered** JK latch with \( J=K=1 \), the output toggles repeatedly during one clock-high period if the pulse is longer than the propagation delay. Solved by **edge triggering** or **master-slave** construction (or a clock pulse shorter than the delay).
- **Conversions:** D from JK: \( J=D,\ K=D' \); T from JK: \( J=K=T \); T from D: \( D=T\oplus Q \); D from T: \( T=D\oplus Q \); JK from D: \( D=JQ'+K'Q \).
- A **T flip-flop with T = 1** divides the clock frequency by 2 (**toggle**); a JK with \( J=K=1 \) also toggles. A D flip-flop with \( D=Q' \) toggles.
- **Preset/clear (asynchronous set/reset)** override the clock.
- **Number of flip-flops** needed for \( N \) states: \( \lceil\log_2N\rceil \).

## 7.3 Timing parameters
- **Setup time** \( t_{su} \): data must be stable **before** the clock edge. **Hold time** \( t_h \): data must stay stable **after** the edge. **Clock-to-Q delay** \( t_{cq} \) (also \( t_{pd} \)).
- For two flip-flops with combinational logic between: **maximum clock frequency** \( f_{max}=\frac1{t_{cq}+t_{comb,max}+t_{su}} \) (so the **minimum clock period** \( T\ge t_{cq}+t_{comb}+t_{su} \)); with **clock skew** \( t_{skew} \): \( T\ge t_{cq}+t_{comb}+t_{su}+t_{skew} \).
- **Hold requirement:** \( t_{cq}+t_{comb,min}\ge t_h+t_{skew} \); hold violations cannot be fixed by slowing the clock.
- **Metastability** if setup/hold are violated.
- **Example:** \( t_{cq}=2 \) ns, combinational delay 8 ns, \( t_{su}=1 \) ns: \( T_{min}=11 \) ns; \( f_{max}\approx90.9 \) MHz.

---

# 8. COUNTERS AND REGISTERS

## 8.1 Registers
- A **register** stores n bits in n flip-flops sharing a clock; **parallel load** via MUX.
- **Shift registers:** SISO, SIPO, PISO, PIPO; each clock shifts the data by one position. Shifting left multiplies by 2. **Serial adder:** shift registers + one full adder + a carry flip-flop. An n-bit shift register delays data by n clocks. Time to shift in/out n bits: n clock cycles.
- **Universal shift register:** hold, shift left, shift right, parallel load.

## 8.2 Asynchronous (ripple) counters
- The clock drives only the first flip-flop; each later stage is clocked by the **previous stage's output**. Simple but **slow**: delays accumulate. **Total settling time** \( =n\times t_{pd} \) (n flip-flops). **Maximum clock frequency** \( f_{max}\approx\frac1{n\,t_{pd}} \) (the clock period must exceed the total settling time).
- **Up counter** from T/JK flip-flops: each stage toggles on the falling edge of the previous output (Q); a **down counter** uses \( \bar Q \).
- An n-bit binary counter has \( 2^n \) states (**mod-\( 2^n \)**) and divides the clock frequency by \( 2^n \) at the MSB (frequency at stage k is \( f/2^k \)).
- **Mod-N counter** (N not a power of 2): use \( \lceil\log_2N\rceil \) flip-flops and **reset** (asynchronous clear) through a NAND gate when the count reaches N (the count N appears for a brief glitch). Examples: mod-10 (decade) with 4 FFs; mod-6 with 3 FFs.

## 8.3 Synchronous counters
- All flip-flops share the same clock; the next-state logic decides which toggles. **Faster**: delay independent of n (one flip-flop delay plus one gate delay), though it needs more gates.
- **Binary up counter with T flip-flops:** \( T_i=Q_{i-1}Q_{i-2}\cdots Q_0 \) (stage i toggles when all lower bits are 1). **Down counter:** \( T_i=\bar Q_{i-1}\cdots\bar Q_0 \).
- **Design steps:** state diagram -> state table -> flip-flop excitation (excitation tables) -> K-map minimization for each flip-flop input -> circuit. Unused states: treat as **don't cares** (check **self-starting**: an unused state should lead to a valid state).
- **Ring counter:** a circular shift register with a single 1 circulating; **n flip-flops give n states** (mod-n); no decoding needed; must be preset to one-hot (not self-starting unless modified).
- **Johnson (twisted-ring / switch-tail) counter:** inverted output of the last stage fed back; **n flip-flops give 2n states** (mod-2n); each state is decoded with a 2-input AND gate; only one bit changes per state (glitch-free decoding).
- **Number of states of a counter with n flip-flops:** binary \( 2^n \); ring \( n \); Johnson \( 2n \); a general synchronous design up to \( 2^n \). Maximum modulus possible with n flip-flops: \( 2^n \).

| Counter | Flip-flops for modulus N | States with n FFs |
|---|---|---|
| Binary | \( \lceil\log_2N\rceil \) | \( 2^n \) |
| Ring | N | n |
| Johnson | \( \lceil N/2\rceil \) | 2n |
- **Sequence generators:** ring/Johnson counters with feedback produce sequences; **LFSR** (linear feedback shift register) generates pseudo-random sequences of length up to \( 2^n-1 \).

### Worked example (counter frequency)
A 4-bit ripple counter with each flip-flop's propagation delay 10 ns: total delay 40 ns, so the maximum clock frequency is about 25 MHz (period at least 40 ns). A synchronous counter of the same size, with 10 ns FF delay plus a 5 ns gate delay: period 15 ns, i.e. about 66 MHz.
The output of the last flip-flop of a 4-bit counter driven by a 16 MHz clock has frequency \( 16/2^4=1 \) MHz.

---

# 9. FINITE STATE MACHINE (FSM) DESIGN AND TIMING

## 9.1 Moore and Mealy machines
- **Moore:** outputs depend only on the **present state**; output is associated with states; the output changes after the clock edge. **Mealy:** outputs depend on the **present state and the current input**; output on transitions; can respond one cycle earlier; generally needs **fewer states**; outputs may glitch if inputs change asynchronously.
- For the same behaviour, a Moore machine may need up to **one more state per distinct output** than the Mealy machine (a Mealy to Moore conversion can increase states).
- **Representation:** state diagram, **state table** (next state and output for each state-input combination), **excitation table** for the chosen flip-flops.

## 9.2 Design procedure
1. Understand the spec; draw the **state diagram**.
2. Minimize the states (merge **equivalent states**: same outputs and equivalent next states; partition refinement as for DFAs).
3. **State assignment** (binary, Gray, one-hot). Number of flip-flops \( =\lceil\log_2(\text{states})\rceil \); one-hot uses one flip-flop per state.
4. Derive the flip-flop **input equations** and output equations using K-maps (unused states are don't cares).
5. Draw the circuit; check **timing** (setup/hold, max frequency).

### Worked example: sequence detector "101" (overlapping, Mealy)
States: S0 (no progress), S1 (seen "1"), S2 (seen "10"). Transitions: S0 --1/0--> S1; S0 --0/0--> S0; S1 --0/0--> S2; S1 --1/0--> S1; S2 --1/1--> S1 (overlap: the final 1 starts a new match); S2 --0/0--> S0. Three states need \( \lceil\log_23\rceil=2 \) flip-flops. The input stream 1101011 produces outputs 0,0,0,1,0,1,0... (a detection at each completed "101": at positions where the pattern ends). The Moore version needs 4 states (an extra state S3 whose output is 1), and 2 flip-flops.

## 9.3 Synchronous vs asynchronous
- **Synchronous:** a global clock; simple timing analysis. **Asynchronous:** state changes with inputs; faster but prone to **hazards and races**; used rarely.
- **Clock gating, skew, jitter.**
- **Memory elements** (SRAM, DRAM) are covered in the Computer Organization notes.

---

# 10. Formula sheet and traps

## Quick formulas
| Topic | Formula |
|---|---|
| Boolean functions of n variables | \( 2^{2^n} \) |
| Self-dual functions | \( 2^{2^{n-1}} \) |
| 2's complement range | \( -2^{n-1}\ldots2^{n-1}-1 \) |
| Overflow | \( C_{in,MSB}\oplus C_{out,MSB} \) |
| IEEE single | \( (-1)^s1.f\,2^{e-127} \) |
| IEEE double | \( (-1)^s1.f\,2^{e-1023} \) |
| K-map group of \( 2^k \) cells | removes k variables |
| Full adder | \( S=A\oplus B\oplus C_{in} \), \( C_{out}=AB+C_{in}(A\oplus B) \) |
| CLA | \( C_{i+1}=G_i+P_iC_i \) |
| MUX | \( 2^n \):1 needs n selects; n-var function with \( 2^{n-1} \):1 |
| Flip-flops for N states | \( \lceil\log_2N\rceil \) |
| Ripple counter | \( f_{max}=1/(nt_{pd}) \) |
| Ring / Johnson | n / 2n states |
| \( f_{max} \) | \( 1/(t_{cq}+t_{comb}+t_{su}) \) |
| JK | \( Q^+=JQ'+K'Q \) |
| T | \( Q^+=T\oplus Q \) |
| ROM bits | \( 2^n\times m \) |

## Common traps
1. **2's complement:** the range is asymmetric; overflow is not the same as carry-out.
2. **Overflow** never happens when adding numbers of opposite signs.
3. **IEEE 754:** hidden 1 for normalized numbers only; exponent 0 means denormal/zero; 255 means inf/NaN; bias 127 (single).
4. **K-map:** wrap-around adjacency; groups must be powers of 2; don't cares are optional.
5. **EPI vs PI:** an EPI covers a 1 no other PI covers.
6. **Minimal SOP is not always unique.**
7. **SR latch** \( S=R=1 \) (NOR) is invalid; in NAND latches the invalid input is \( \bar S=\bar R=0 \).
8. **Race-around** occurs in level-triggered JK with \( J=K=1 \).
9. **Mealy vs Moore:** the Mealy machine reacts in the same cycle; the Moore output depends on the state only.
10. **Ripple counter** speed is limited by cumulative delay; synchronous counters are faster.
11. **Ring counter** has n states, **Johnson** 2n; counters with unused states may not be self-starting.
12. **Setup violation** can be cured by slowing the clock; **hold violation** cannot.
13. XOR of n variables is 1 for an **odd** number of 1s.
14. **Number of NAND gates** for XOR is 4, for OR 3, AND 2.

---

# 11. Practice problems with solutions

1. **Conversion.** \( (1011.01)_2 \): \( 8+2+1+0.25=11.25 \).
2. **Complement.** 8-bit 2's complement of 00101100 (44): `11010100` = -44.
3. **Range.** 6-bit 2's complement: -32 to 31.
4. **Overflow.** 8-bit: \( 01111111+00000001 \) = `10000000`: positive + positive = negative -> overflow.
5. **IEEE.** Single-precision hex `0x41460000` = \( +12.375 \). `0xC0A00000` = \( -5.0 \).
6. **IEEE range.** Number of distinct positive normalized single-precision values: \( 254\times2^{23} \).
7. **Gray.** Binary 1011 -> Gray: \( 1,\ 1\oplus0=1,\ 0\oplus1=1,\ 1\oplus1=0 \) = `1110`.
8. **Boolean.** Simplify \( AB+A'C+BC \): \( =AB+A'C \) (consensus).
9. **Boolean.** Number of Boolean functions of 3 variables: \( 2^8=256 \). Self-dual functions of 3 variables: \( 2^4=16 \).
10. **K-map.** \( F=\sum m(0,1,2,5,8,9,10) \): \( B'C'+B'D'+A'C'D \).
11. **K-map.** \( F=\sum m(0,2,8,10,5,7,13,15) \) (4 variables): corner group m0, m2, m8, m10 -> \( B'D' \); middle group m5, m7, m13, m15 -> \( BD \); \( F=B'D'+BD=(B\oplus D)' \) (XNOR of B and D).
12. **NAND count.** \( F=AB+CD \) in NAND-NAND form: 3 NAND gates (two 2-input for the products, one 2-input for the output).
13. **MUX.** Implement a 3-variable function with a 4:1 MUX using 2 variables as select lines and the third (or its complement, 0, 1) as data inputs.
14. **MUX count.** 16:1 MUX from 4:1 MUXes: \( 4+1=5 \). 8:1 from 2:1: 7.
15. **Decoder.** A 4-to-16 decoder from 2-to-4 decoders needs 5 decoders.
16. **Adder.** A 16-bit ripple-carry adder with 2 gate delays per full adder's carry: carry delay \( 16\times2=32 \) gate delays.
17. **ROM.** A ROM implementing a 4-bit by 4-bit multiplier (8 input bits, 8 output bits): \( 2^8\times8=2048 \) bits.
18. **Flip-flop.** A JK flip-flop with J = K = 1 and a 1 MHz clock gives a 500 kHz output.
19. **Counter.** A mod-12 counter needs 4 flip-flops; a 4-bit Johnson counter has 8 states; a 4-bit ring counter has 4 states.
20. **Timing.** \( t_{cq}=1.5 \) ns, \( t_{comb}=6.5 \) ns, \( t_{su}=1 \) ns: \( T_{min}=9 \) ns; \( f_{max}\approx111 \) MHz.

---

# 12. Study plan (about 2 weeks)

| Day | Focus | Practice |
|---|---|---|
| 1 | Number systems, 2's complement, overflow, Gray, BCD | 15 PYQs |
| 2 | IEEE 754 conversion and arithmetic | 15 PYQs |
| 3-4 | Boolean algebra, K-map (including don't cares, PIs/EPIs), tabular method | 30 PYQs (K-map is the most-tested topic) |
| 5-6 | Adders, MUX, decoders, ROM/PLA, hazards | 20 PYQs |
| 7-8 | Latches, flip-flops, excitation tables, conversions, timing | 15 PYQs |
| 9-10 | Counters (ripple, synchronous, ring, Johnson), FSM design, mock | 25 PYQs |

**Tips:** memorize the characteristic and excitation tables; practise IEEE 754 in both directions until it takes under 2 minutes; since 2027 names the tabular method, do one worked Quine-McCluskey example by hand.

## Sources used
- Official GATE 2027 CS Digital Logic text (IIT Madras): gate2027.iitm.ac.in
- 2027 wording comparison: GATEguide Digital Logic article, ML Hub, ProSyllabus, GATE Overflow
- Notes and formula sheets: A2Z Prep, PrepWiser, GATE Overflow
(Notes are written in original wording; verify uncertain details against Morris Mano.)
