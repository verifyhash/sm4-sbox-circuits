# SM4 S-Box Boolean Circuits (106 Gates, 32 ANDs & AND-Depth-4 Series)

Exhaustively verified straight-line Boolean circuits strictly over the 2-input gate basis `{AND, XOR, XNOR}` (zero `NOT` gates, zero dead gates) implementing the standard **SM4 S-box** (RFC 8998 / GB/T 32907).

## Headline Results

| Circuit | Total Gates | AND | XOR | XNOR | NOT | Gate Depth | AND-Depth | Architecture / Role in Release |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| **`sm4_sbox_a32_ad7_g106_gd30`** | **106** | **32** | 61 | 13 | 0 | 30 | 7 | Smallest total gate count in this release (basis-changing 5-AND $\mathbb{F}_{2^4}$ inverter) |
| **`sm4_sbox_a32_ad7_g107_gd26`** | **107** | **32** | 63 | 12 | 0 | 26 | 7 | 32-AND realization, 4 depth levels shallower than 106g@d30 |
| **`sm4_sbox_a33_ad4_g108_gd21`** | **108** | 33 | 66 | 9 | 0 | 21 | **4** | Smallest AND-depth-4 circuit in this release |
| **`sm4_sbox_a33_ad4_g109_gd19`** | **109** | 33 | 66 | 10 | 0 | 19 | **4** | Low-depth AND-depth-4 realization |
| **`sm4_sbox_a33_ad4_g111_gd18`** | **111** | 33 | 68 | 10 | 0 | 18 | **4** | Low-depth AND-depth-4 realization |
| **`sm4_sbox_a33_ad4_g112_gd17`** | **112** | 33 | 65 | 14 | 0 | **17** | **4** | Shallowest AND-depth-4 circuit in this release |

All six circuits are provided in both JSON (`circuits/*.json`) and straight-line program (`circuits/*.slp`) formats and pass exhaustive 256/256 verification against the algebraic RFC 8998 / GB/T 32907 specification. No claim of proven lower-bound optimality is made; the labels above describe the trade-offs among the six released circuits.

## Algebraic Specification & Bit Order

The SM4 S-box is defined over $\mathbb{F}_{2^8} = \mathbb{F}_2[x]/(x^8 + x^7 + x^6 + x^5 + x^4 + x^2 + 1)$ (`0x1F5`) by:

$$S(x) = A\big((A(x))^{-1}\big), \qquad 0^{-1} := 0,$$

where $A$ is the $\mathbb{F}_2$-affine map with LSB-first circulant matrix rows $\operatorname{rotl}(\texttt{0xA7}, i)$ ($i = 0, \dots, 7$) and constant `0xD3`. Sanity points: `S[0x00] = 0xD6`, `S[0x01] = 0x90`, `S[0x02] = 0xE9`, `S[0xFF] = 0x48`.

- **Bit convention:** MSB-first (`x0` = bit 7, ..., `x7` = bit 0; `y0` = bit 7, ..., `y7` = bit 0), matching the NIST `usnistgov/Circuits` convention.
- **Gate basis:** Strictly 2-input `AND`, `XOR`, and `XNOR` (`~ (a ^ b)`), with `0` unary `NOT` gates.

## Construction Overview

1. **Field isomorphism:** Map $\mathbb{F}_{2^8}(\texttt{0x1F5}) \xrightarrow{\sim} \mathbb{F}_{2^8}(\texttt{0x11B})$ via the root $g = \texttt{0x23}$ (mapping the affine constant `0xD3` to `0x3E`), absorbing both input and output SM4 affine layers into the top and bottom linear stages of a quadratic tower $\mathbb{F}_{(2^4)^2}$.
2. **32-AND (`106g` & `107g`) circuits:** Use a 13-gate, 5-AND $\mathbb{F}_{2^4}$ inverter whose input and output coordinates live in two distinct $\mathbb{F}_{2^4}$ bases, paired with a matching 5-XOR symmetric 9-AND Karatsuba evaluation set so the middle stage requires `9 + 5 + 18 = 32` AND gates and eliminates the `a^c` and `b^d` intermediate sums in `AD1`.
3. **AND-depth 4 (`108g`–`112g`) circuits:** Use a 6-AND, depth-2 $\mathbb{F}_{2^4}$ inversion (`9 + 6 + 18 = 33` ANDs, total AND-depth 4) paired with depth-aware Baur–Strassen transposed linear synthesis in the output stage.

## Literature Context

- **Wei, Sun, Hu, Wei, Boyar & Peralta (IACR ePrint 2019/738; IJICS 2023):** *"Searching the Space of Tower Field Implementations of the $\mathbb{F}_{2^8}$ Inverter – with Applications to AES, Camellia, and SM4"* — exhaustive normal-basis tower-field search reporting a **108-gate** SM4 S-box circuit (as also summarized in **Zhang et al., IET Information Security 2024**, `doi:10.1049/2024/7047055`). Our `106g@d30` and `107g@d26` circuits strictly reduce total gate count below 108 (`-2` and `-1` gates respectively) using 32 AND gates and 0 NOT gates. Our `108g@d21` AND-depth-4 circuit matches the 108-gate total while providing explicit verified depth 21 and AND-depth 4, and the `109g@d19`–`112g@d17` series provides shallower verified AND-depth-4 realizations.
- **Earlier & related SM4 S-box implementations:** **Abbasi & Afzal (IACR ePrint 2011/522)** (composite-field SM4 S-box), **Saarinen (arXiv:2002.07041)** (bitsliced/software SM4 S-box), and **Zou et al. (Quantum Information Processing 2022)** (low-AND classical/quantum SM4 S-box constructions).
- **ASIC cell-library works (e.g., Maximov & Ekdahl, TCHES 2019):** Optimize standard-cell Gate Equivalents (GE) using multi-input NAND/NOR/MUX/OAI cells rather than the 2-input `{AND, XOR, XNOR}` Boolean circuit model and are therefore not directly comparable on gate count.
- Neither NIST `usnistgov/Circuits` nor `Joe-b-20/xor-circuit-research` currently includes SM4 S-box circuits.

## Reproducibility & Verification

```bash
sha256sum -c SHA256SUMS
python3 verify_sm4_sbox.py
```

`verify_sm4_sbox.py` requires only Python 3 standard library modules and verifies all 6 JSON and 6 SLP files across all 256 inputs plus must-fail mutation checks.

## License

MIT License. See `LICENSE`.
