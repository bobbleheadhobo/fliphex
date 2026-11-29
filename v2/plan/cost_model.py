#!/usr/bin/env python3
"""Cost per module and per wall from costs.yaml + params.yaml. Writes the
tables into cost-model.md between the GENERATED markers."""
import os, sys, yaml
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import params as PM

P = PM.load()
C = yaml.safe_load(open(os.path.join(HERE, "costs.yaml")))
R, Cc = P["module"]["rows"], P["module"]["cols"]
NPIX = R * Cc


def module_parts():
    """Parts for one module, tariffs included: (rows, total)."""
    rows, tot = [], 0.0
    for k, p in C["parts"].items():
        q = p.get("qty_per_pixel", 0) * NPIX + p.get("qty_per_module", 0)
        cost = q * p["price"]
        t = 1 + C["tariff"][p["origin"]]
        rows.append((k, q, p["price"], cost * t, p["status"], p["src"]))
        tot += cost * t
    return rows, tot


def module_total(n_modules, factory=True):
    """Cost of one module when n_modules are ordered together."""
    _, parts = module_parts()
    t_e = 1 + C["tariff"]["china_electronics"]
    pcb = C["pcb"]["board_per_module"] * t_e
    if factory:
        a = C["pcba"]
        per_order = a["setup_per_order"] + a["stencil_per_order"] + a["extended_part_fee"] * a["extended_parts"] + a["shipping_per_order"]
        asm = a["per_joint"] * a["joints_per_module"] * t_e + per_order / n_modules
    else:
        asm = C["pcba"]["shipping_per_order"] / n_modules
    return parts + pcb + asm, dict(parts=parts, pcb=pcb, assembly=asm)


def first_module(factory=True):
    """The first module on its own: JLCPCB's minimum order is 5 PCBs, of which at
    least 2 are assembled, so you pay for 5 boards and two boards' SMD parts (and get
    a spare). The barrel adapter and fuse come from Stage 0."""
    _, parts = module_parts()
    t_e = 1 + C["tariff"]["china_electronics"]
    pcb = C["pcb"]["board_per_module"] * t_e * C["pcb"].get("min_boards", 1)
    if not factory:
        return parts + pcb + C["pcba"]["shipping_per_order"], dict(pcb=pcb, assembly=0.0)
    a = C["pcba"]
    n_asm = a.get("min_assembled", 1)
    smd = sum(p["price"] * (p.get("qty_per_pixel", 0) * NPIX + p.get("qty_per_module", 0)) * t_e
              for k, p in C["parts"].items() if p["origin"] == "china_electronics" and k != "connectors")
    per_order = a["setup_per_order"] + a["stencil_per_order"] + a["extended_part_fee"] * a["extended_parts"] + a["shipping_per_order"]
    asm = a["per_joint"] * a["joints_per_module"] * t_e * n_asm + per_order
    return parts + smd * (n_asm - 1) + pcb + asm, dict(pcb=pcb, assembly=asm + smd * (n_asm - 1))


def table():
    out = []
    rows, tot = module_parts()
    out.append(f"### Parts for one {R}x{Cc} module ({NPIX} pixels), tariffs included\n")
    out.append("| item | qty | unit $ | total $ (incl. tariff) | status | source |")
    out.append("|---|---:|---:|---:|---|---|")
    for k, q, u, c, s, src in rows:
        out.append(f"| {k} | {q:g} | {u:.3f} | {c:.2f} | {s} | {src} |")
    out.append(f"| **parts subtotal** | | | **{tot:.2f}** | | |\n")
    out.append("### Module and wall totals\n")
    out.append("| build | modules | per module $ | per pixel $ | electronics PCB+assembly per module $ | total $ |")
    out.append("|---|---:|---:|---:|---:|---:|")
    sysc = C["system"]
    for label, n, per_order, factory, extra in [
        ("first module, factory SMT (5 PCBs, 2 assembled: a spare)", 1, 0, True, 0.0),
        ("first module, hand soldered (5 PCBs)", 1, 0, False, 0.0),
        ("full wall 5x3, factory SMT (one order)", 15, 15, True, sysc["psu_5v_10a"] + sysc["wiring"]),
        ("full wall 5x3, factory SMT (3 orders of 5)", 15, 5, True, sysc["psu_5v_10a"] + sysc["wiring"]),
    ]:
        per, br = first_module(factory) if per_order == 0 else module_total(per_order, factory)
        total = per * n + extra
        out.append(f"| {label} | {n} | {per:.2f} | {per / NPIX:.3f} | {br['pcb'] + br['assembly']:.2f} | {total:.0f} |")
    eur = C["commercial_reference"]["alfazeta_eur_per_dot"]
    out.append(f"\nCommercial reference (unverified forum figure): about EUR {eur:.2f} per dot, i.e. "
               f"~EUR {eur * NPIX * 15:,.0f} for the same {NPIX * 15} dots.\n")
    hm = C["hand_assembly"]["minutes_per_module"]
    out.append(f"Hand soldering one module: ~{hm / 60:.0f} h of SMD work (estimate) versus "
               f"~${module_total(1, True)[1]['assembly'] - module_total(1, False)[1]['assembly']:.0f} of factory assembly for a single module order.")
    return "\n".join(out)


if __name__ == "__main__":
    md = os.path.join(HERE, "cost-model.md")
    txt = open(md).read() if os.path.exists(md) else "<!-- GENERATED -->\n<!-- /GENERATED -->\n"
    a, b = txt.index("<!-- GENERATED -->"), txt.index("<!-- /GENERATED -->")
    txt = txt[:a] + "<!-- GENERATED -->\n" + table() + "\n" + txt[b:]
    open(md, "w").write(txt)
    print(table())
