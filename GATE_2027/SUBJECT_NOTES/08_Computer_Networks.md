# 08 - Computer Networks (GATE 2027 CS) - REVISED SYLLABUS

**Weight:** about 7.5-8 marks (roughly 5 questions).
**This is the section that changed most in 2027.** Official 2027 text (IIT Madras):

> *Principles of Layering; Basics of switching (circuit, packet and virtual circuit) and performance metrics; Data link layer: error detection, Medium Access Control, Ethernet; Distance vector and link state routing; IPv4 - Fragmentation, CIDR Notation, Network Address Translation; TCP - flow control and congestion control, socket API; DNS and HTTP.*

## What changed from 2026
| No longer named in 2027 | New or reworded in 2027 |
|---|---|
| OSI and TCP/IP stacks as named models | "Principles of Layering" |
| Framing; Ethernet bridging | "Ethernet" |
| Shortest-path and flooding routing | distance vector and link state only |
| ARP, DHCP, ICMP (IP support protocols) | IPv4: fragmentation, CIDR notation, NAT |
| UDP | "TCP - flow control and congestion control, **socket API**" |
| SMTP, FTP, Email | "DNS and HTTP" |
| | "**performance metrics**" added to switching |
Sources: several trackers compare the 2026 and 2027 texts and agree on this list; GATE Overflow flags the CN section as changed, with the other sections apart from Digital Logic and COA unchanged.

**How to use this file:** Parts 1-9 cover the named 2027 topics in depth. Part 10 is a short "background only" page for the removed protocols, because concepts like ARP or UDP still appear inside other questions (for example, a numerical problem may mention a UDP datagram), but do not practise them as standalone topics.

## Contents
0. Textbooks and resources
1. Principles of layering
2. Switching and performance metrics
3. Data link layer: error detection
4. Data link layer: flow control and sliding window
5. Medium access control
6. Ethernet
7. Routing: distance vector and link state
8. IPv4: fragmentation, CIDR, NAT
9. TCP, socket API, DNS, HTTP
10. Background only: removed topics
11. Formula sheet and traps
12. Practice problems with solutions
13. Study plan

---

# 0. Textbooks and resources

| Purpose | Resource |
|---|---|
| Top-down, modern | *Computer Networking: A Top-Down Approach* - Kurose and Ross |
| Standard GATE reference | *Computer Networks* - Andrew Tanenbaum (and Wetherall) |
| Beginner-friendly | *Data Communications and Networking* - Behrouz Forouzan |
| Systems view | *Computer Networks: A Systems Approach* - Peterson and Davie (free online) |
| Free video | NPTEL Computer Networks (IIT Madras, IIT Kharagpur); Kurose-Ross lecture videos |
| Notes and formula sheets | GATEiit CN formula sheet, GATEguide CN syllabus-change article, ML Hub, MindSpan, KnowledgeGate (Sanchit Sir) CN lectures, GATE Overflow CN section |

The highest-yield retained topics, per prep guides: sliding window and delay calculations, CSMA/CD, ALOHA, CRC, subnetting and CIDR, fragmentation, distance-vector routing, NAT, TCP congestion control, and counting problems on DNS and HTTP.

---

# 1. PRINCIPLES OF LAYERING

## 1.1 Why layers
- Divide a complex communication task into layers; each layer **offers a service** to the layer above using the services of the layer below and a **protocol** (rules between peer layers on different machines).
- **Interface** (between adjacent layers on one machine) vs **protocol** (between peers).
- Benefits: modularity, independent evolution, interoperability; costs: overhead, duplicated functions.

## 1.2 Reference models
| OSI (7 layers) | TCP/IP (5-layer teaching version) | PDU name | Examples |
|---|---|---|---|
| Application, Presentation, Session | Application | message | HTTP, DNS |
| Transport | Transport | segment | TCP |
| Network | Network | datagram / packet | IP |
| Data link | Data link | frame | Ethernet |
| Physical | Physical | bits | cables, signals |

- Original TCP/IP model has 4 layers (link, internet, transport, application).
- **Encapsulation:** each layer adds its own header (the data link layer also adds a trailer) to the payload from above. **Decapsulation** on receipt. Overhead = headers / total.
- **End-to-end principle:** functions best implemented at the endpoints (TCP reliability).
- **Connection-oriented** (setup, reliable, ordered; TCP) vs **connectionless** (no setup; IP datagrams).
- **Layer responsibilities:**
  - Physical: bit transmission, signalling, medium.
  - Data link: **hop-to-hop** delivery, framing, error detection, MAC addressing, medium access.
  - Network: **host-to-host** delivery across networks, logical (IP) addressing, routing, fragmentation.
  - Transport: **process-to-process** (end-to-end) delivery using **port numbers**, reliability, flow and congestion control.
  - Application: user-level protocols.
- **Addresses:** physical (MAC, 48 bits) at the link layer, logical (IP, 32 bits) at the network layer, port (16 bits) at the transport layer. A frame's MAC addresses change at every hop; IP addresses stay end-to-end (except with NAT).
- **Devices and layers:** repeater/hub (physical), bridge/switch (data link), router (network), gateway (application/any).
- **Services:** reliable vs unreliable, in-order delivery, delay and bandwidth guarantees.

---

# 2. SWITCHING AND PERFORMANCE METRICS

## 2.1 Switching techniques
| | Circuit switching | Packet switching (datagram) | Virtual circuit |
|---|---|---|---|
| Setup | dedicated path reserved before data | none | path set up before data (logical) |
| Resources | reserved for the whole call (even when idle) | shared (statistical multiplexing) | allocated per VC (can be shared) |
| Addressing | circuit identified by channel | full destination address in every packet | short **VC identifier** per link, translated at each switch |
| Routing | at setup | per packet independently | at setup; all packets follow one path |
| Packet ordering | in order | may arrive out of order | in order |
| Delay | setup delay; then constant | variable (queuing) | setup delay; then low |
| Failure | call fails | packets re-routed | VC broken |
| Examples | telephone (FDM/TDM) | IP | ATM, frame relay, MPLS |
| Efficiency | poor for bursty traffic | high | medium |

- Circuit switching multiplexing: **FDM** (frequency), **TDM** (time slots; synchronous). Packet switching uses **statistical multiplexing**.
- **Store-and-forward:** a switch receives the whole packet before forwarding. **Cut-through** begins forwarding once the header is read (lower latency).
- Packet switching supports more users: if each user is active a fraction p of time, a 1 Mbps link shared among users each needing 100 kbps (circuit switching supports 10) can carry many more with packet switching (probability of exceeding capacity is small).
- **Number of VC identifiers** or **table size** questions: with k bits for the VC id, \( 2^k \) circuits per link.

## 2.2 Delays
\[ d_{nodal}=d_{proc}+d_{queue}+d_{trans}+d_{prop} \]
- **Transmission delay** \( d_{trans}=\frac{L}{R} \) (L = packet length in bits, R = link rate in bits/s). Time to push all bits onto the link.
- **Propagation delay** \( d_{prop}=\frac{d}{s} \) (d = link length, s = propagation speed; about \( 2\times10^8 \) m/s in copper/fibre, \( 3\times10^8 \) in free space).
- **Queuing delay:** waiting in the buffer; depends on traffic intensity \( \frac{La}{R} \) (a = arrival rate): near 0 when low; grows without bound as it approaches 1. **Processing delay:** header checks, routing lookup.
- **End-to-end delay over N links** (store-and-forward, no queuing, same rate R): \( N\left(\frac LR+\frac{d}{s}\right) \) for one packet.

### Message split into packets (pipelining)
Message of M bits over k hops (k links), packets of p bits, link rate R, ignoring propagation:
\[ T=\left(k+\frac Mp-1\right)\frac pR \]
Example: \( M=10^6 \) bits, 3 links of 1 Mbps. As one packet: \( 3\times1=3 \) s. With packets of 1000 bits (1000 packets): \( (3+1000-1)\times1\text{ ms}=1.002 \) s: splitting greatly reduces the time through pipelining.
- With headers h per packet: \( p \) includes the header; the number of packets = \( \lceil M/(p-h)\rceil \). Optimal packet size trades header overhead against pipelining.

## 2.3 Performance metrics
- **Bandwidth** (link capacity in bps; or the width of a frequency band in Hz). **Throughput:** actual achieved data rate (\( \le \) bandwidth; end-to-end throughput limited by the **bottleneck link** = minimum link rate along the path).
- **Latency (delay):** time for data to travel; **round-trip time (RTT)**; **jitter** (variation in delay); **packet loss rate**.
- **Bandwidth-delay product (BDP)** = bandwidth x delay (usually RTT, sometimes one-way): the number of bits "in flight" that can fill the pipe. Example: 100 Mbps, RTT 40 ms: \( 10^8\times0.04=4\times10^6 \) bits = 500 KB.
- **Utilization** \( =\frac{\text{throughput}}{\text{bandwidth}} \).
- **Goodput:** useful application data rate (excluding headers and retransmissions).
- **Time to transfer a file of F bits over a link:** \( \frac FR+\text{prop delay (+ setup)} \).
- Link-sharing: n flows over a bottleneck of rate R each get R/n (fair share).
- **Channel capacity:** **Nyquist** (noiseless): \( C=2B\log_2L \) (B = bandwidth in Hz, L = signal levels). **Shannon** (noisy): \( C=B\log_2(1+SNR) \). **SNR in dB** \( =10\log_{10}(SNR) \). Example: 3 kHz and 30 dB (SNR 1000): \( C\approx3000\times9.97\approx30 \) kbps.

---

# 3. DATA LINK LAYER: ERROR DETECTION

## 3.1 Error types
- **Single-bit error**, **burst error** (length measured from the first to the last corrupted bit).

## 3.2 Parity
- **Single (even/odd) parity bit:** detects any **odd** number of bit errors; misses even numbers. Overhead 1 bit.
- **2-D parity:** detects all 1-, 2-, 3-bit errors; can **correct** a single-bit error.

## 3.3 Checksum
- Internet checksum: 1's complement of the 1's-complement sum of 16-bit words; the receiver sums everything including the checksum: result all 1s means no error detected. Weaker than CRC.

## 3.4 CRC (cyclic redundancy check)
- Choose a **generator polynomial** \( G(x) \) of degree r (r+1 bits). Append r zeros to the data, divide by G using **modulo-2 (XOR) division**, and append the r-bit **remainder** to the data. The receiver divides the received frame by G: **zero remainder = no error detected**.
- Frame length sent = data bits + r.
- **Detection capabilities** (with a suitable G): all burst errors of length \( \le r \); all single-bit errors if G has at least two terms (x^r and 1); all **odd** numbers of bit errors if G is divisible by \( (x+1) \); all double errors under conditions on G; bursts longer than r+1 detected with probability \( 1-2^{-r} \) (burst of length exactly r+1: \( 1-2^{-(r-1)} \)).
- Standard generators: CRC-8, CRC-16, **CRC-32** (Ethernet).

### Worked examples
- Data `1101011011`, generator `10011` (\( x^4+x+1 \), r = 4): append 4 zeros: `11010110110000`; remainder `1110`; transmitted frame `11010110111110`.
- Data `100100`, generator `1101` (\( x^3+x^2+1 \), r = 3): remainder `001`; transmitted `100100001`.
- Check: the number of check bits equals the **degree** of G, i.e. length of G minus 1.

## 3.5 Hamming code and distance
- **Hamming distance** between two codewords = number of differing bits. **Minimum distance** \( d_{min} \) of a code: to **detect** up to \( e \) errors needs \( d_{min}\ge e+1 \); to **correct** up to \( t \) errors needs \( d_{min}\ge2t+1 \).
- **Hamming code:** m data bits and r check bits satisfy \( 2^r\ge m+r+1 \); check bits at positions that are powers of 2 (1, 2, 4, 8...); single-error correcting; \( d_{min}=3 \). Examples: (7,4), (15,11).
- A code that detects d errors and corrects c errors satisfies \( d_{min}\ge c+d+1 \) (with \( d\ge c \)).
- Forward error correction vs ARQ (retransmission).

---

# 4. DATA LINK LAYER: FLOW CONTROL AND SLIDING WINDOW

## 4.1 Parameters
- Frame size \( L \) (bits), bandwidth \( B \): **transmission time** \( T_t=\frac LB \). One-way **propagation time** \( T_p \). Define
\[ a=\frac{T_p}{T_t} \]
- Round trip: \( T_t+2T_p+T_{ack} \) (usually ignore ACK transmission time and processing).

## 4.2 Stop-and-wait
- Send one frame, wait for ACK.
- **Efficiency (utilization)** \( \eta=\frac{T_t}{T_t+2T_p}=\frac{1}{1+2a} \). **Throughput** \( =\eta\times B \).
- Timeout and retransmission give **stop-and-wait ARQ**; sequence numbers 0 and 1 suffice (1 bit).
- With frame-loss probability \( p \): expected transmissions per frame \( \frac1{1-p} \); \( \eta=\frac{1-p}{1+2a} \).

## 4.3 Sliding window protocols
- Sender may send up to \( W \) frames (window size) without waiting. **Efficiency** (error-free):
\[ \eta=\min\left(1,\ \frac{W}{1+2a}\right) \]
- **Window size to fully use the channel:** \( W=1+2a \) frames (the number of frames sent in one round trip). With pipelining, bandwidth-delay product = \( W\times L \).
- **Sequence numbers:** with k-bit sequence numbers there are \( 2^k \) numbers.

| Protocol | Sender window | Receiver window | Max sender window for k bits | Behaviour on error |
|---|---|---|---|---|
| **Go-Back-N (GBN)** | N | 1 (in-order only) | \( 2^k-1 \) | retransmit the lost frame **and all after it**; cumulative ACKs |
| **Selective Repeat (SR)** | N | N (buffers out of order) | \( 2^{k-1} \) (sender = receiver window = \( 2^{k-1} \)) | retransmit only the lost frame; individual ACKs/NAKs |
| **Stop-and-wait** | 1 | 1 | 1 (k = 1) | |

- **Why \( 2^k-1 \) for GBN:** with window \( 2^k \), the receiver cannot tell whether a frame with number 0 is new or a retransmission of the previous window. **SR:** the sender and receiver windows must not overlap in sequence-number space: \( W_s+W_r\le2^k \), so \( W_s=W_r=2^{k-1} \).
- **Minimum number of sequence number bits:** \( \lceil\log_2(W+1)\rceil \) for GBN with window W; \( \lceil\log_2(2W)\rceil \) for SR.
- **Retransmissions in GBN:** if frame i is lost, the sender retransmits frame i and all subsequent frames sent in that window; the cost of one error is about the window's worth of frames.
- **Efficiency with errors (GBN):** \( \eta\approx\frac{1-p}{1+2ap} \) for \( W\ge1+2a \). **SR:** \( \eta=1-p \) (for sufficiently large window).
- **Piggybacking:** ACK carried on data frames in the reverse direction. **Cumulative ACK** acknowledges all frames up to a number.
- **Receiver window in GBN = 1:** out-of-order frames are discarded.
- **Numbering:** a window of 7 frames with 3-bit numbers (0-7) is GBN-maximum.

### Worked examples
- Frame 1000 bits, \( B=1 \) Mbps (\( T_t=1 \) ms), one-way propagation 20 ms: \( a=20 \). Stop-and-wait: \( \eta=\frac1{41}\approx2.44\% \); throughput \( \approx24.4 \) kbps. Window to reach 100%: \( W=41 \) frames, needing \( \lceil\log_2(41+1)\rceil=6 \) sequence-number bits for GBN (\( 2^6-1=63\ge41 \)).
- Satellite link: \( T_p=270 \) ms, 1-Mbps link, frame 1000 bits (\( T_t=1 \) ms): \( a=270 \); stop-and-wait \( \eta=\frac1{541} \). GBN with 3-bit numbers (W = 7): \( \eta=\frac7{541}\approx1.3\% \).
- **Maximum throughput** over a link with a given window W and RTT: \( \frac{W\cdot L}{RTT} \) (at most B).

---

# 5. MEDIUM ACCESS CONTROL (MAC)

Needed for **broadcast (shared) channels**. Sub-layer of the data link layer.

## 5.1 Taxonomy
- **Channel partitioning:** TDMA, FDMA, CDMA.
- **Random access:** ALOHA, slotted ALOHA, CSMA, CSMA/CD, CSMA/CA.
- **Controlled access (taking turns):** polling, token passing (token ring), reservation.

## 5.2 ALOHA
| | Pure ALOHA | Slotted ALOHA |
|---|---|---|
| Transmission | any time | only at slot boundaries |
| **Vulnerable time** | \( 2T_{fr} \) | \( T_{fr} \) |
| Throughput \( S \) | \( Ge^{-2G} \) | \( Ge^{-G} \) |
| Maximum throughput | at \( G=\frac12 \): \( \frac1{2e}\approx18.4\% \) | at \( G=1 \): \( \frac1e\approx36.8\% \) |
- \( G \) = average number of frames generated per frame time (offered load). Probability that a frame succeeds \( =e^{-2G} \) (pure), \( e^{-G} \) (slotted).
- Throughput in frames per frame time \( =S \); channel efficiency = \( S\times100\% \).
- Example: pure ALOHA, 1 Mbps channel, 1000-bit frames, 500 frames/s offered: \( T_{fr}=1 \) ms, \( G=0.5 \): \( S=0.5e^{-1}=0.184 \): 184 frames/s succeed.

## 5.3 CSMA family
- **CSMA** (carrier sense): listen before transmitting. **1-persistent** (transmit immediately when idle; probability 1; high collision), **non-persistent** (wait a random time if busy), **p-persistent** (slotted; transmit with probability p).
- Collisions still happen due to **propagation delay**.
- **CSMA/CD** (collision detection; wired Ethernet): listen while transmitting; on detecting a collision, stop, send a **jam signal**, and back off.
  - **Minimum frame length:** the sender must still be transmitting when the collision signal returns, so
\[ T_t\ge2T_p\quad\Rightarrow\quad L_{min}=2T_p\times B \]
  Example: \( B=10 \) Mbps, \( T_p=25.6\ \mu s \) -> \( L_{min}=512 \) bits = 64 bytes.
  - The **maximum cable length** for a given frame length: \( d\le\frac{L\cdot v}{2B} \).
  - **Binary exponential backoff:** after the \( i \)-th collision, wait \( K\times\text{slot time} \) with \( K \) chosen uniformly from \( \{0,1,\dots,2^i-1\} \) (i capped at 10); give up after 16 attempts. Slot time = 512 bit times = 51.2 \( \mu s \) at 10 Mbps. After the first collision, \( K\in\{0,1\} \): probability 1/2 of a repeat collision between two stations.
  - **Efficiency of CSMA/CD:** \( \eta\approx\frac1{1+6.44a} \) (a = \( T_p/T_t \)).
- **CSMA/CA** (collision avoidance; wireless 802.11): can't detect collisions; uses inter-frame spaces (IFS), random backoff, ACKs, and optional **RTS/CTS** (to solve the **hidden terminal** problem; the exposed-terminal problem also exists).

## 5.4 Controlled access
- **Token ring/bus:** a token circulates; only the holder transmits. **Token holding time**. Efficiency depends on whether the token is released after transmission (early release) or after the frame returns (delayed). Ring latency \( =\frac{\text{ring length}}{v}+\text{station delays} \). Cycle time \( =N\times THT+\text{ring latency} \) (N stations).
  - Efficiency (delayed release, N stations, \( a=\frac{T_p}{T_t} \)): \( \eta=\frac{1}{1+\frac{(N+1)a}{N}} \); (early release): \( \eta=\frac1{1+\frac aN} \).
- **Polling:** the master asks each station in turn; overhead of poll messages; single point of failure.

---

# 6. ETHERNET

## 6.1 Basics
- IEEE 802.3. Originally a bus with CSMA/CD at 10 Mbps; modern Ethernet uses **switched** full-duplex links (no collisions, CSMA/CD unused) at 100 Mbps - 100 Gbps.
- **MAC address:** 48 bits (6 bytes), written in hex, first 3 bytes = manufacturer (OUI); broadcast address `FF:FF:FF:FF:FF:FF`. The I/G bit (least-significant bit of the first byte) distinguishes multicast.

## 6.2 Ethernet (802.3) frame
| Field | Size |
|---|---|
| Preamble | 7 bytes (synchronization) |
| Start frame delimiter (SFD) | 1 byte |
| Destination MAC | 6 bytes |
| Source MAC | 6 bytes |
| Type/length | 2 bytes |
| Data (payload) | 46 - 1500 bytes (padding added if shorter than 46) |
| FCS (CRC-32) | 4 bytes |
- **Minimum frame** (excluding preamble and SFD) = 6+6+2+46+4 = **64 bytes (512 bits)**; **maximum** = 6+6+2+1500+4 = **1518 bytes**. **MTU** of Ethernet = 1500 bytes.
- The 64-byte minimum comes from CSMA/CD: 512 bits at 10 Mbps = 51.2 \( \mu s \) = twice the maximum one-way propagation delay (round trip) of the original 2500 m network. At higher speeds, either the maximum cable length shrinks or the minimum frame size grows (carrier extension).
- **Efficiency** = payload / total frame size (including overhead).

## 6.3 Hubs, bridges and switches
- **Hub:** physical layer repeater; all ports in **one collision domain** and one broadcast domain.
- **Bridge / switch:** data link layer; **learns** MAC addresses (self-learning table: source address -> incoming port); **forwards** to the port of the destination if known; **floods** if unknown or broadcast; **filters** if the destination is on the same port as the source; each port is its own **collision domain**; all ports remain in the **same broadcast domain** (VLANs split broadcast domains). Store-and-forward or cut-through.
- **Router:** each interface a separate collision **and** broadcast domain.
- Number of collision domains: hub: 1; switch with n ports: n; router with n interfaces: n broadcast domains.
- **Spanning tree protocol (STP)** removes loops in bridged networks (bridge IDs, root bridge, root ports, designated ports, blocking ports).
- **VLANs:** logical segmentation (802.1Q tag adds 4 bytes).
- **Fast Ethernet** 100 Mbps, **Gigabit** 1000 Mbps, 10 GbE and up use full duplex.

---

# 7. ROUTING: DISTANCE VECTOR AND LINK STATE

(2027 names only these two routing algorithms. Shortest-path and flooding as separate topics are no longer named; Dijkstra's algorithm itself is in the Algorithms notes.)

## 7.1 Routing basics
- **Forwarding** (per-packet table lookup) vs **routing** (building the tables). A **forwarding table** maps destination prefix -> next hop and outgoing interface; the **longest prefix match** rule selects among overlapping prefixes.
- Routers model the network as a weighted graph; goal: least-cost paths.
- **Autonomous system (AS):** a group of routers under one administration. **Intra-AS** routing (interior gateway protocols: RIP uses distance vector, OSPF uses link state) vs **inter-AS** routing (BGP, path-vector; not named in 2027).
- **Static** vs **dynamic** routing; **adaptive** vs **non-adaptive**.

## 7.2 Distance vector (DV) routing
- Each router keeps a **distance vector**: its current estimate of the cost to every destination. It periodically sends the vector **to its neighbours only**. Based on the **Bellman-Ford** equation:
\[ d_x(y)=\min_{v\in N(x)}\{c(x,v)+d_v(y)\} \]
- Information: **knowledge of the whole network is shared only with neighbours** (distance and next hop, not the topology).
- Algorithm: on receiving a neighbour's vector, recompute; if any entry changes, send the new vector to neighbours. Asynchronous, distributed, iterative until no change.
- **Convergence:** after at most (number of routers - 1) rounds of exchanges for static costs.
- **Good news travels fast, bad news slowly.** **Count-to-infinity problem:** when a link fails or cost increases, routers keep bouncing stale routes, increasing costs gradually. Fixes: define a **maximum metric** (RIP: infinity = 16 hops), **split horizon** (do not advertise a route back to the neighbour it was learned from), **split horizon with poison reverse** (advertise it with infinite cost), **triggered updates**, hold-down timers. Split horizon does not solve loops involving three or more routers.
- **RIP:** hop-count metric, maximum 15 hops, updates every 30 seconds.
- Table size: one entry per destination; message size grows with the number of destinations.

### Worked example
Router A has neighbours B (cost 2) and C (cost 5). B advertises \( D:3 \); C advertises \( D:1 \). Via B the cost is \( 2+3=5 \); via C it is \( 5+1=6 \). So A's cost to D is \( \min(5,6)=5 \), with next hop **B**.
If B's route to D fails and B advertises \( D:\infty \), A switches to C and its cost becomes 6.

**Count-to-infinity example:** A -- B -- C in a line with costs 1 each. Initially B knows C at 1, A knows C at 2. If link B-C fails, B hears from A "C at 2" and updates "C at 3" (via A); A then updates "C at 4" via B; and so on, until the metric reaches the maximum. With split horizon A would not advertise C to B (since A's route to C goes through B).

## 7.3 Link-state (LS) routing
- Each router: (1) discovers its neighbours and link costs (HELLO packets); (2) creates a **link-state packet (LSP/LSA)** listing neighbours and costs; (3) **reliably distributes (floods)** it to **all** routers in the area; (4) builds a **complete map** of the topology (the same **link-state database** in every router); (5) runs **Dijkstra's algorithm** locally to compute the shortest-path tree and forwarding table.
- **Knowledge:** whole topology, shared with **everyone**; costs known to the router. Faster convergence than DV; no count-to-infinity (loops are transient, from inconsistent databases).
- **OSPF:** link-state protocol of the Internet (areas, hierarchical, cost based on bandwidth).
- LSP sequence numbers and ages avoid stale packets. Message cost: each LSA is flooded over all links (\( O(nE) \) messages overall); computation \( O(n^2) \) for simple Dijkstra, \( O(E\log n) \) with a heap.

## 7.4 DV vs LS
| | Distance vector | Link state |
|---|---|---|
| Info shared | whole distance vector | link costs of own neighbours |
| Shared with | neighbours only | all routers |
| Algorithm | Bellman-Ford (distributed) | Dijkstra (local) |
| Knowledge of topology | none (only next hop and cost) | complete |
| Convergence | slow; count-to-infinity | fast |
| Message overhead | small per message, periodic | large flooding, event-driven |
| Memory/CPU | low | higher |
| Protocol | RIP | OSPF |
| Robustness | errors propagate (bad advertisement spreads) | each router computes independently |

---

# 8. IPv4: FRAGMENTATION, CIDR, NAT

## 8.1 IPv4 datagram header
| Field | Size |
|---|---|
| Version (4) | 4 bits |
| **IHL** (header length in **4-byte words**) | 4 bits (5 to 15) |
| Type of service | 8 bits |
| **Total length** (header + data, in bytes) | 16 bits (max 65,535) |
| Identification | 16 bits (same for all fragments of a datagram) |
| Flags: reserved, **DF** (don't fragment), **MF** (more fragments) | 3 bits |
| **Fragment offset** (in units of **8 bytes**) | 13 bits |
| **TTL** | 8 bits (decremented at every router; discard at 0) |
| Protocol (6 = TCP, 17 = UDP, 1 = ICMP) | 8 bits |
| Header checksum | 16 bits (recomputed at every hop because TTL changes) |
| Source / destination address | 32 bits each |
| Options + padding | up to 40 bytes |
- **Header length:** minimum 20 bytes (IHL = 5), maximum 60 bytes (IHL = 15).
- **Maximum data in a datagram** = 65,535 - header.
- IP is **best effort**, connectionless, unreliable (no guarantee of delivery, order or duplicates avoided).

## 8.2 Fragmentation
- Each link has a **Maximum Transmission Unit (MTU)**: the largest IP datagram (header + data) it can carry (Ethernet: 1500). If a datagram exceeds the MTU of the outgoing link and DF = 0, the router **fragments** it.
- Rules:
  - Each fragment has its own IP header (copy of the original with changed total length, offset and MF).
  - **Data in each fragment except the last must be a multiple of 8 bytes** (offset unit).
  - **MF = 1** for all fragments except the last (MF = 0).
  - **Fragment offset** = (position of the first data byte in the original data) / 8.
  - **Identification** is the same for all fragments.
  - **Reassembly happens only at the destination host**, not at intermediate routers; fragments may themselves be fragmented further, offsets remain relative to the original datagram.
  - If any fragment is lost, the entire datagram is discarded after the reassembly timeout (no per-fragment retransmission in IP).
  - If DF = 1 and the datagram is too large, the router drops it (and sends an ICMP message: path-MTU discovery).
- **Total overhead** with fragmentation: each fragment adds a 20-byte header.
- **Number of fragments** \( =\left\lceil\frac{\text{data}}{\left\lfloor\frac{MTU-H}{8}\right\rfloor\times8}\right\rceil \) (H = header length).

### Worked example
A 4000-byte datagram (20-byte header, 3980 data bytes) crosses a link of MTU 1500. Data per fragment \( =\lfloor(1500-20)/8\rfloor\times8=1480 \).
| Fragment | Total length | Data | MF | Offset |
|---|---|---|---|---|
| 1 | 1500 | 1480 | 1 | 0 |
| 2 | 1500 | 1480 | 1 | 185 |
| 3 | 1040 | 1020 | 0 | 370 |
If fragment 1 later crosses a link of MTU 576: data per piece \( =\lfloor556/8\rfloor\times8=552 \): three pieces with data 552, 552, 376; offsets 0, 69, 138; MF = 1, 1, 1 (the last piece keeps MF = 1 because more fragments follow from the original).

## 8.3 IPv4 addressing
- 32-bit address in dotted decimal (four bytes). Address = **network (prefix) part + host part**.
- **Classful (historical):** A (0xxxxxxx, first byte 0-127, /8), B (10..., 128-191, /16), C (110..., 192-223, /24), D (111 0..., 224-239, multicast), E (240-255, reserved). Replaced by CIDR but still used in questions.
- **Special addresses:** `0.0.0.0` (this host), `127.0.0.0/8` (loopback), `255.255.255.255` (limited broadcast), network address (host bits all 0), **directed broadcast** (host bits all 1), `169.254.0.0/16` (link-local).
- **Private (non-routable) ranges:** `10.0.0.0/8`, `172.16.0.0/12` (172.16-172.31), `192.168.0.0/16`.

## 8.4 CIDR notation, subnetting and aggregation
- **CIDR (Classless Inter-Domain Routing):** an address is written `a.b.c.d/n`, where n = number of prefix (network) bits; **subnet mask** has n leading 1s. Prefix lengths are arbitrary, so allocation need not follow class boundaries.
- For `a.b.c.d/n`:
  - Number of addresses in the block \( =2^{32-n} \); **usable hosts** \( =2^{32-n}-2 \) (excluding the network and broadcast addresses).
  - **Network address** = IP AND mask. **Broadcast address** = network address OR (NOT mask). Host range = network + 1 to broadcast - 1.
- Common masks: /8 = 255.0.0.0; /16 = 255.255.0.0; /24 = 255.255.255.0; /25 = ...128; /26 = ...192 (64 addresses); /27 = ...224 (32); /28 = ...240 (16); /29 = ...248 (8); /30 = ...252 (4, 2 hosts: point-to-point links).
- **Subnetting:** borrow \( b \) host bits to create \( 2^b \) subnets of prefix length \( n+b \).
- **VLSM (variable length subnet masks):** different-size subnets from the same block; allocate the largest first.
- **Supernetting / route aggregation:** combine contiguous blocks into one shorter prefix (the blocks must be a power of 2 in number and properly aligned). Example: `192.168.0.0/24`, `.1.0/24`, `.2.0/24`, `.3.0/24` aggregate to `192.168.0.0/22`.
- **Longest prefix match:** among all forwarding-table entries whose prefix matches the destination, choose the one with the **longest** prefix.

### Worked examples
- **Host in a subnet:** `192.168.1.130/26`: mask 255.255.255.192; block size 64; network `192.168.1.128`; broadcast `192.168.1.191`; usable `.129`-`.190` (62 hosts).
- **Splitting a block:** `200.10.11.0/24` needs 5 subnets: borrow 3 bits (8 subnets) -> `/27`, 30 hosts each: `200.10.11.0, .32, .64, .96, .128, .160, .192, .224`.
- **Hosts:** a `/20` block has \( 2^{12}-2=4094 \) usable hosts. To support 500 hosts you need 9 host bits (510 usable), so a `/23`.
- **Longest prefix match:** table: `10.0.0.0/8 -> A`, `10.1.0.0/16 -> B`, `10.1.2.0/24 -> C`, `0.0.0.0/0 -> D`. Destination `10.1.2.7` -> C; `10.1.9.9` -> B; `10.9.9.9` -> A; `20.0.0.1` -> D (default route).
- **Same network test:** two hosts are on the same subnet iff (IP1 AND mask) = (IP2 AND mask).

## 8.5 Network Address Translation (NAT)
- A **NAT router** lets many hosts with **private** addresses share one (or a few) **public** IP address.
- **Outgoing packet:** NAT replaces the source (private IP, source port) with (public IP, a new unique port) and records the mapping in the **NAT translation table**. **Incoming packet:** NAT looks up the destination (public IP, port) in the table and replaces it with the private (IP, port).
- With **port translation (PAT / NAPT)**, one public IP supports up to about \( 2^{16}\approx65{,}000 \) simultaneous connections (port numbers are 16 bits).
- **Benefits:** conserves public IPv4 addresses, hides the internal network, easy renumbering. **Drawbacks:** violates the end-to-end principle (a host behind NAT is not directly reachable from outside without port forwarding), breaks protocols that embed IP addresses in payloads, adds processing, makes IPsec harder.
- NAT table entry example: `(10.0.0.5, 3345) <-> (138.76.29.7, 5001)`.
- Routers must **not forward** packets with private addresses on the public Internet.

---

# 9. TCP, SOCKET API, DNS, HTTP

## 9.1 TCP basics
- **Connection-oriented**, reliable, in-order, **byte-stream** transport protocol with **flow control** and **congestion control**; full duplex; point-to-point. Segments carry **sequence numbers** (of the first data byte) and **ACK numbers** (next byte expected; cumulative).
- **Header:** 20-60 bytes. Fields: source port (16), destination port (16), sequence number (32), acknowledgement number (32), header length (4 bits, in 4-byte words), flags (URG, ACK, PSH, RST, SYN, FIN), **receive window** (16 bits), checksum, urgent pointer, options. Max segment data (**MSS**) is typically \( MTU-40=1460 \) bytes on Ethernet.
- **Length checks:** TCP data length = IP total length - IP header length - TCP header length.
- **Port numbers:** 16 bits (0-65535): well-known 0-1023 (HTTP 80, HTTPS 443, DNS 53, SSH 22), registered 1024-49151, ephemeral 49152-65535.

## 9.2 Connection management
- **Three-way handshake:** (1) client sends **SYN** (seq = x); (2) server replies **SYN+ACK** (seq = y, ack = x+1); (3) client sends **ACK** (ack = y+1). SYN and FIN each consume one sequence number.
- **Connection release:** each direction closes separately: FIN, ACK, FIN, ACK (four-way); the side closing last waits in **TIME_WAIT** for 2 x MSL (maximum segment lifetime).
- SYN flood attack; RST resets a connection.
- State machine: CLOSED, LISTEN, SYN_SENT, SYN_RCVD, ESTABLISHED, FIN_WAIT, CLOSE_WAIT, TIME_WAIT, etc.

## 9.3 Reliability and RTT
- **Retransmission timeout (RTO)** and **fast retransmit** (three duplicate ACKs trigger retransmission before the timer).
- **RTT estimation:** \( EstimatedRTT=(1-\alpha)EstimatedRTT+\alpha\cdot SampleRTT \) with \( \alpha=\frac18 \); \( DevRTT=(1-\beta)DevRTT+\beta|SampleRTT-EstimatedRTT| \) with \( \beta=\frac14 \); \( RTO=EstimatedRTT+4\cdot DevRTT \). **Karn's algorithm:** do not sample RTT for retransmitted segments; use exponential backoff of the RTO.
- TCP's reliability is a hybrid of Go-Back-N and Selective Repeat (cumulative ACKs plus buffering of out-of-order data; selective ACK option).

## 9.4 Flow control
- Prevents the sender from overrunning the **receiver's buffer**. The receiver advertises **rwnd** (free buffer space) in every ACK. Sender keeps \( LastByteSent-LastByteAcked\le rwnd \).
- **Sender window** \( =\min(rwnd,\ cwnd) \) (flow control and congestion control together).
- **Receive window field** is 16 bits: at most 65,535 bytes without the **window scale option** (up to 1 GB).
- If rwnd = 0, the sender sends 1-byte probe segments (zero-window probe).
- **Silly window syndrome** (tiny windows): fixed by Clark's solution (receiver waits) and Nagle's algorithm (sender coalesces small writes). **Delayed ACKs** (up to 500 ms).
- **Throughput limited by the window:** \( \text{throughput}\le\frac{W}{RTT} \). The maximum rate with a 65,535-byte window and RTT of 100 ms: \( \frac{65535\times8}{0.1}\approx5.24 \) Mbps. To fill a pipe, the window must be at least the **bandwidth-delay product**.
- **Sequence-number wraparound:** time to wrap \( =\frac{2^{32}\text{ bytes}}{\text{rate}} \); at 1 Gbps (125 MB/s) about 34 seconds, so sequence numbers must outlast the maximum segment lifetime (hence timestamps/PAWS).

## 9.5 Congestion control
- **Congestion:** too many packets for the network; leads to delays, losses, retransmissions (congestion collapse). TCP infers congestion from **loss** (timeout or duplicate ACKs) and adjusts the **congestion window cwnd**.
- **Slow start:** cwnd starts at 1 MSS; increases by 1 MSS per ACK, so **doubles every RTT** (exponential) until cwnd reaches **ssthresh** (slow-start threshold).
- **Congestion avoidance (AIMD):** above ssthresh, cwnd grows by \( 1 \) MSS per RTT (additive increase: \( \frac{MSS^2}{cwnd} \) per ACK); on loss, **multiplicative decrease**.
- **On timeout:** \( ssthresh=\max\left(\frac{cwnd}2,\ 2\text{ MSS}\right) \); \( cwnd=1 \) MSS; go back to slow start (Tahoe and Reno).
- **On three duplicate ACKs (fast retransmit):** Tahoe: same as a timeout. **Reno:** \( ssthresh=\frac{cwnd}2 \), \( cwnd=ssthresh+3 \), enter **fast recovery** (inflate on each additional duplicate ACK; set \( cwnd=ssthresh \) when new data is ACKed, then congestion avoidance). **Fast retransmit/recovery** avoid the drastic drop of a timeout.
- **Sawtooth:** the window oscillates between \( W/2 \) and \( W \); **average throughput** \( \approx\frac{0.75W}{RTT} \).
- **Fairness:** AIMD converges to equal shares among competing TCP flows (same RTT).
- cwnd evolution is often given as a table of transmission rounds (RTTs).

### Worked examples
- **Slow start:** initial cwnd = 1 MSS, ssthresh = 16 MSS, no losses: cwnd at the start of successive RTTs: 1, 2, 4, 8, 16, 17, 18, 19, ...
- **Timeout:** at cwnd = 24 MSS a timeout occurs: \( ssthresh=12 \), \( cwnd=1 \). The next RTTs: 1, 2, 4, 8, 12 (capped at ssthresh), 13, 14, ...
- **Triple duplicate ACK (Reno)** at cwnd = 24: \( ssthresh=12 \), \( cwnd=12+3=15 \) in fast recovery, then 12 after recovery and +1 per RTT thereafter.
- **Time to send** \( N \) segments in slow start from cwnd = 1: cumulative segments after \( k \) RTTs \( =2^k-1 \). To send 100 segments: \( k=\lceil\log_2101\rceil=7 \) RTTs (if no limits).
- **BDP check:** 1 Gbps, RTT 40 ms: \( BDP=10^9\times0.04=4\times10^7 \) bits = 5 MB; the window must be at least 5 MB to fill the link.

## 9.6 Socket API
- A **socket** is the endpoint of a two-way communication link (an interface between the application and the transport layer), identified by (IP address, port). A **TCP connection** is identified by the **4-tuple** (source IP, source port, destination IP, destination port); a server can hold many connections on one **listening port**.
- **TCP server:** `socket()` (create a SOCK_STREAM socket) -> `bind()` (attach a local address and port) -> `listen()` (mark as passive; backlog queue) -> `accept()` (blocks; returns a **new connected socket** for each client; the original listening socket continues listening) -> `recv()/send()` (or `read()/write()`) -> `close()`.
- **TCP client:** `socket()` -> `connect()` (performs the three-way handshake; the OS chooses an ephemeral source port) -> `send()/recv()` -> `close()`.
- A **stream** socket (SOCK_STREAM) is a byte stream: **no message boundaries** (one `send` may be received in several `recv` calls, or several sends merged). Datagram sockets (SOCK_DGRAM) preserve message boundaries.
- **Blocking vs non-blocking I/O**, `select()/poll()` for multiple sockets; concurrent servers use `fork` or threads per connection.
- `accept()` only completes after the three-way handshake is finished; `listen()` backlog stores pending connections.
- Typical GATE questions: order of calls, which side calls `bind` explicitly (server), what `accept` returns, number of sockets a server has with k clients (1 listening + k connected).

## 9.7 DNS (Domain Name System)
- **Distributed, hierarchical** database mapping **host names to IP addresses** (and more). Hierarchy: **root** servers -> **top-level domain (TLD)** servers (.com, .org, .in) -> **authoritative** servers (organization) [+ intermediate].
- **Local (default) DNS resolver** (recursive) is queried by hosts. Query types: **recursive** (the server does the full work and returns the final answer) vs **iterative** (the server returns the next server to ask, a referral).
- **Typical resolution:** host -> local resolver (recursive); resolver -> root (iterative) -> TLD -> authoritative -> answer. **Caching** with TTL reduces load and latency.
- **Resource records** \( (name,\ value,\ type,\ TTL) \): **A** (hostname to IPv4), **AAAA** (IPv6), **NS** (domain to authoritative name server), **CNAME** (alias to canonical name), **MX** (mail server), **PTR** (reverse lookup).
- Uses **port 53**, mostly over **UDP** (TCP for large responses and zone transfers).
- **Time to resolve:** a lookup with \( k \) servers contacted sequentially costs the sum of RTTs to each (plus host-resolver RTT); cached answers cost 0.
- A DNS resolution followed by a web fetch: total \( =\sum RTT_{DNS}+2RTT\ (\text{TCP setup + request}) \).

## 9.8 HTTP
- **Application-layer, request-response, text-based** protocol over **TCP** (port 80; HTTPS 443 with TLS). **Stateless** (the server keeps no information about past requests); **cookies** add state.
- **Request:** request line (method, URL, version), header lines, blank line, optional body. Methods: **GET**, **HEAD**, **POST**, **PUT**, **DELETE**.
- **Response:** status line (version, code, phrase), headers, body. Status codes: **200** OK, **301** moved permanently, **304** not modified, **400** bad request, **404** not found, **500** internal server error, **505** version not supported.
- **Non-persistent HTTP** (HTTP/1.0 default): a **new TCP connection per object**: each object takes **2 RTT + transmission time** (one RTT for the handshake, one for request/response). **Persistent HTTP** (HTTP/1.1 default): the connection stays open for multiple objects; **without pipelining** each object costs 1 RTT after the connection is set up; **with pipelining** many requests are sent back-to-back.
- **Web caching / proxy:** reduces latency and load; **conditional GET** (`If-Modified-Since`) returns 304 if unchanged.
- HTTP/2: multiplexing of streams over a single connection.
- **Parallel connections** reduce total time at the cost of server load.

### Response-time counting (very common)
RTT = 100 ms; a base HTML page plus 10 small objects (ignore transmission times):
- Non-persistent, serial: \( 11\times2\times100=2200 \) ms.
- Non-persistent with 10 parallel connections: \( 200+200=400 \) ms.
- Persistent, no pipelining: \( 200+10\times100=1200 \) ms.
- Persistent, pipelined: \( 200+100=300 \) ms.
- With a **DNS lookup** costing 1 RTT to the resolver plus iterative RTTs, add the sum first.
With transmission time \( L/R \) per object, add it for each object.

---

# 10. BACKGROUND ONLY: TOPICS NO LONGER NAMED IN 2027

Keep one page on each; do not practise them as separate topics. They still appear as context inside other questions.

| Topic | One-page summary |
|---|---|
| **ARP** | Resolves an IP address to a MAC address on the same LAN: the host broadcasts "who has IP x?" and the owner replies with its MAC (unicast); results are cached in the ARP table. A host sends to its **default gateway's** MAC when the destination is off-subnet. |
| **DHCP** | Automatically assigns IP address, subnet mask, default gateway and DNS server; four steps: Discover, Offer, Request, Acknowledge (DORA), using UDP ports 67 (server) and 68 (client); address **leases**. |
| **ICMP** | Error reporting and diagnostics at the network layer: echo request/reply (ping), destination unreachable, time exceeded (used by **traceroute**, which increments TTL), redirect, fragmentation-needed. ICMP messages travel inside IP datagrams (protocol 1). |
| **UDP** | Connectionless, unreliable transport with an **8-byte header** (source port, destination port, length, checksum); no handshake, flow control, congestion control or retransmission; used by DNS, DHCP, streaming. Minimum UDP datagram = 8 bytes. |
| **SMTP / POP3 / IMAP** | Mail: SMTP (port 25) pushes mail between servers and from user agents; POP3 and IMAP let users pull mail. |
| **FTP** | File transfer using two connections: control (port 21, persistent) and data (port 20, per transfer). |
| **Flooding** | Sending a packet on every outgoing link except the one it arrived on; used as a building block in link-state advertisement. |
| **Shortest-path routing** | Dijkstra-based path computation, covered under link state and in the Algorithms notes. |
| **Bridging** | Learning bridges: covered in section 6.3 (switch behaviour). |
| **OSI/TCP-IP stacks** | Covered in section 1 as "principles of layering". |

---

# 11. Formula sheet and traps

## Formulas
| Topic | Formula |
|---|---|
| Transmission delay | \( \frac LR \) |
| Propagation delay | \( \frac ds \) |
| Message through k hops, packets of p bits | \( \left(k+\frac Mp-1\right)\frac pR \) |
| BDP | \( \text{bandwidth}\times RTT \) |
| Shannon capacity | \( B\log_2(1+SNR) \) |
| Nyquist capacity | \( 2B\log_2L \) |
| \( a \) | \( \frac{T_p}{T_t} \) |
| Stop-and-wait efficiency | \( \frac1{1+2a} \) |
| Sliding window efficiency | \( \min\left(1,\frac W{1+2a}\right) \) |
| Window for 100% | \( 1+2a \) |
| GBN max window | \( 2^k-1 \) |
| SR max window | \( 2^{k-1} \) |
| CSMA/CD min frame | \( 2T_pB \) |
| CSMA/CD efficiency | \( \frac1{1+6.44a} \) |
| Pure / slotted ALOHA max | 18.4% / 36.8% |
| CRC check bits | degree of generator |
| Hamming code | \( 2^r\ge m+r+1 \) |
| Hosts in /n | \( 2^{32-n}-2 \) |
| Fragment data size | multiple of 8 |
| Slow start after k RTTs | \( 2^k \) MSS |
| TCP throughput | \( \le W/RTT \) |
| RTO | \( EstRTT+4\,DevRTT \) |

## Common traps
1. Transmission delay depends on **packet size and bandwidth**; propagation delay on **distance and medium speed**.
2. Distinguish one-way and round-trip propagation: \( a \) uses one-way \( T_p \), the denominator has \( 2T_p \).
3. GBN window \( 2^k-1 \), SR window \( 2^{k-1} \).
4. In fragmentation, offsets are in **8-byte units** and data lengths (except the last) are **multiples of 8**; every fragment gets its own **20-byte** header.
5. Reassembly only at the destination; one lost fragment loses the datagram.
6. /n hosts: subtract the network and broadcast addresses (2).
7. Longest prefix match, not the first match.
8. NAT table maps (IP, port) pairs, not just IPs.
9. TCP: sender window is \( \min(cwnd,rwnd) \); SYN and FIN consume a sequence number.
10. Timeout and triple duplicate ACK are treated differently in Reno, the same in Tahoe.
11. Slow start doubles per RTT but increments per ACK; congestion avoidance adds one MSS per RTT.
12. Persistent connections still need 2 RTT for the first object.
13. DV shares full vectors with neighbours only; LS shares neighbour costs with everyone.
14. A switch separates collision domains but not broadcast domains; a router separates both.
15. Questions can quote KB, KiB, kbps with decimal vs binary prefixes: follow the question's units (bandwidth uses powers of 10).

---

# 12. Practice problems with solutions

1. **Stop-and-wait.** Frame 2000 bits, 2 Mbps link (\( T_t=1 \) ms), 600 km at \( 2\times10^8 \) m/s (\( T_p=3 \) ms): \( a=3 \); \( \eta=\frac1{1+6}=14.3\% \); throughput \( \approx0.286 \) Mbps.
2. **Window.** Same link: window for 100% utilization \( =1+2a=7 \) frames; GBN needs \( \lceil\log_2(7+1)\rceil=3 \) bits.
3. **Sequence numbers.** With 3-bit sequence numbers: GBN window at most 7; SR window at most 4.
4. **CSMA/CD.** 1 Gbps Ethernet over 1 km at \( 2\times10^8 \) m/s: \( T_p=5\ \mu s \); \( L_{min}=2\times5\times10^{-6}\times10^9=10{,}000 \) bits.
5. **CRC.** Data `100100`, generator `1101`: transmitted frame `100100001`.
6. **Hamming.** 8 data bits: \( 2^r\ge8+r+1 \) -> \( r=4 \).
7. **Subnetting.** `172.16.0.0/16` split into 6 subnets: 3 bits -> `/19`, \( 2^{13}-2=8190 \) hosts each.
8. **Fragmentation.** Datagram of total length 4000 over MTU 1500: three fragments with offsets 0, 185, 370 and total lengths 1500, 1500, 1040.
9. **CIDR.** `/20`: \( 4094 \) hosts. Network address of `200.1.17.34/20`: third byte 17 = 00010001, mask on third byte 11110000 -> 00010000 = 16: `200.1.16.0`.
10. **LPM.** Routes `192.168.0.0/16 -> R1`, `192.168.4.0/22 -> R2`, `192.168.5.0/24 -> R3`. Destination `192.168.5.9`: matches all three; longest is /24 -> R3. Destination `192.168.6.1` matches /16 and /22 (192.168.4.0-192.168.7.255) -> R2.
11. **NAT.** A NAT box with one public IP can support at most about 65,000 simultaneous connections (ports).
12. **DV.** A's neighbours: B (2), C (5); B reports D = 3, C reports D = 1: cost to D \( =\min(5,6)=5 \) via B.
13. **Slow start.** Initial cwnd = 1, ssthresh = 16: after 4 RTTs cwnd = 16; after the 5th, 17.
14. **Timeout.** cwnd = 24 at timeout: ssthresh = 12, cwnd = 1; cwnd sequence 1, 2, 4, 8, 12, 13.
15. **Throughput.** Window 65,535 bytes, RTT 100 ms: \( \approx5.24 \) Mbps.
16. **HTTP.** RTT 100 ms, one HTML page + 10 small objects: non-persistent serial 2200 ms; persistent without pipelining 1200 ms; pipelined 300 ms.
17. **DNS + HTTP.** DNS needs 3 RTTs of 20 ms each (60 ms), then fetching an HTML page with 2 embedded objects over non-persistent HTTP, RTT to the server 50 ms (ignoring transmission): \( 60+3\times2\times50=360 \) ms.
18. **ALOHA.** Pure ALOHA with 1000-bit frames at 1 Mbps (\( T_{fr}=1 \) ms), \( G=0.5 \): \( S=0.5e^{-1}\approx0.184 \) -> 184 frames/s.
19. **Switch.** A new switch receives a frame from host A (port 1) to host B (unknown): floods to all other ports and learns A on port 1; when B replies from port 3, learns B on port 3.
20. **BDP.** 1 Gbps with RTT 40 ms: 5 MB of data in flight; with a 64 KB window the throughput \( \approx65536\times8/0.04\approx13.1 \) Mbps (about 1.3% of the link).

---

# 13. Study plan (about 3 weeks)

| Week | Focus | Practice |
|---|---|---|
| 1 | Layering, switching and delays, performance metrics, CRC/Hamming, sliding window | 40 PYQs; delay and window numerics |
| 2 | MAC (ALOHA, CSMA/CD), Ethernet, distance vector and link state, IPv4 fragmentation and CIDR, NAT | 40 PYQs (subnetting and fragmentation drills) |
| 3 | TCP (handshake, flow and congestion control), sockets, DNS, HTTP, one timed mock | 30 PYQs; plus 1 page on each removed topic |

**Tips:** because the syllabus shrank, concentrate on numerical topics that remain (sliding window, CIDR, fragmentation, TCP congestion); do not drop the removed protocols entirely, since a question may use ARP, UDP or ICMP as context.

## Sources used
- Official GATE 2027 CS syllabus text for Computer Networks (IIT Madras): gate2027.iitm.ac.in
- Syllabus-change comparisons: GATEguide, Outlyn, ML Hub, GATE Overflow, GOClasses, GateQA
- Notes and formula sheets: GATEiit, MindSpan, KnowledgeGate (Sanchit Sir), ML Hub important-topics article
(Notes are written in original wording; verify uncertain details against Kurose-Ross, Tanenbaum or Forouzan.)
