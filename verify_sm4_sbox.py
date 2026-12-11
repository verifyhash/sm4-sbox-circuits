#!/usr/bin/env python3
"""Standalone zero-dependency verifier for VerifyHash SM4 S-box Boolean circuits.

Checks every JSON and SLP circuit in circuits/ exhaustively across all 256 inputs
against the RFC 8998 / GB/T 32907 SM4 S-box computed from GF(2)[x]/(x^8+x^7+x^6+x^5+x^4+x^2+1),
verifies exact gate counts, depth, AND-depth, zero dead gates, and runs must-fail mutation controls.
"""

import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def sm4_gf_mul(a: int, b: int) -> int:
    r = 0
    for _ in range(8):
        if b & 1:
            r ^= a
        hi = a & 0x80
        a = (a << 1) & 0xFF
        if hi:
            a ^= 0xF5
        b >>= 1
    return r


def sm4_gf_inv(a: int) -> int:
    if a == 0:
        return 0
    r, base, e = 1, a, 254
    while e > 0:
        if e & 1:
            r = sm4_gf_mul(r, base)
        base = sm4_gf_mul(base, base)
        e >>= 1
    return r


def sm4_aff(a: int) -> int:
    y = 0
    for i in range(8):
        row = ((0xA7 << i) | (0xA7 >> (8 - i))) & 0xFF
        if bin(row & a).count("1") & 1:
            y |= 1 << i
    return y ^ 0xD3


SM4_REF = [sm4_aff(sm4_gf_inv(sm4_aff(x))) for x in range(256)]
assert SM4_REF[0x00] == 0xD6 and SM4_REF[0x01] == 0x90 and SM4_REF[0xFF] == 0x48


def eval_circuit(gates, outputs):
    n = len(gates)
    vals = [0] * (8 + n)
    dep = [0] * (8 + n)
    ad = [0] * (8 + n)
    for i in range(8):
        bit = 7 - i
        v = 0
        for x in range(256):
            if (x >> bit) & 1:
                v |= 1 << x
        vals[i] = v
    mask256 = (1 << 256) - 1
    counts = {"AND": 0, "XOR": 0, "XNOR": 0}
    for idx, (op, a, b) in enumerate(gates):
        if not (0 <= a < 8 + idx and 0 <= b < 8 + idx):
            raise ValueError(f"Non-topological gate {idx}: {(op, a, b)}")
        dep[8 + idx] = max(dep[a], dep[b]) + 1
        ad[8 + idx] = max(ad[a], ad[b]) + (1 if op == "AND" else 0)
        if op == "AND":
            vals[8 + idx] = vals[a] & vals[b]
        elif op == "XOR":
            vals[8 + idx] = vals[a] ^ vals[b]
        elif op == "XNOR":
            vals[8 + idx] = (vals[a] ^ vals[b]) ^ mask256
        else:
            raise ValueError(f"Disallowed gate op: {op}")
        counts[op] += 1

    used = [False] * (8 + n)
    stack = list(outputs)
    while stack:
        w = stack.pop()
        if w < 8 or used[w]:
            continue
        used[w] = True
        _, a, b = gates[w - 8]
        stack.extend([a, b])
    dead = sum(1 for i in range(n) if not used[8 + i])

    mismatches = 0
    for x in range(256):
        y = 0
        for o in range(8):
            if (vals[outputs[o]] >> x) & 1:
                y |= 1 << (7 - o)
        if y != SM4_REF[x]:
            mismatches += 1
    gd = max(dep[o] for o in outputs)
    adep = max(ad[o] for o in outputs)
    return mismatches, counts, gd, adep, dead


def parse_slp(path):
    idx_map = {f"x{i}": i for i in range(8)}
    gates = []
    outs = {}
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            lhs, rhs = [p.strip() for p in s.split("=")]
            if rhs.startswith("~(") and rhs.endswith(")"):
                a, b = [p.strip() for p in rhs[2:-1].split("^")]
                op = "XNOR"
            elif "&" in rhs:
                a, b = [p.strip() for p in rhs.split("&")]
                op = "AND"
            elif "^" in rhs:
                a, b = [p.strip() for p in rhs.split("^")]
                op = "XOR"
            else:
                outs[lhs] = idx_map[rhs]
                continue
            idx_map[lhs] = 8 + len(gates)
            gates.append([op, idx_map[a], idx_map[b]])
    outputs = [outs[f"y{o}"] for o in range(8)]
    return gates, outputs


def main():
    json_files = sorted(glob.glob(os.path.join(HERE, "circuits", "*.json")))
    if not json_files:
        print("FAIL: no circuit JSON files found", file=sys.stderr)
        return 1

    for jf in json_files:
        base = os.path.splitext(os.path.basename(jf))[0]
        sf = os.path.join(HERE, "circuits", base + ".slp")
        with open(jf, "r", encoding="utf-8") as f:
            data = json.load(f)
        mm, cnt, gd, adep, dead = eval_circuit(data["gates"], data["outputs"])
        assert mm == 0 and dead == 0, f"{base}.json failed: mm={mm}, dead={dead}"
        c = data["counts"]
        assert (
            c["AND"] == cnt["AND"]
            and c["XOR"] == cnt["XOR"]
            and c["XNOR"] == cnt["XNOR"]
            and c["NOT"] == 0
            and c["total"] == len(data["gates"])
            and c["depth"] == gd
            and c["and_depth"] == adep
        ), f"{base}.json metadata mismatch"

        slp_gates, slp_outs = parse_slp(sf)
        mm2, cnt2, gd2, adep2, dead2 = eval_circuit(slp_gates, slp_outs)
        assert mm2 == 0 and dead2 == 0, f"{base}.slp failed: mm={mm2}, dead={dead2}"
        assert (cnt2, gd2, adep2) == (cnt, gd, adep), f"{base}.slp != json"

        # Must-fail mutation control: flip gate 0 XOR<->XNOR or AND->XOR
        mut = [list(g) for g in data["gates"]]
        mut[0][0] = "XNOR" if mut[0][0] == "XOR" else "XOR"
        mm_mut, *_ = eval_circuit(mut, data["outputs"])
        assert mm_mut > 0, f"{base} mutation control failed to detect corruption!"

        print(
            f"[PASS] {base}: {len(data['gates'])}g "
            f"({cnt['AND']}A+{cnt['XOR']}X+{cnt['XNOR']}XN, 0 NOT) "
            f"d={gd} AD={adep} 256/256 OK (JSON+SLP+mutation)"
        )
    print(f"ALL {len(json_files)} SM4 S-BOX CIRCUITS VERIFIED 256/256.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
