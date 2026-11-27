"""Exploratory (after the confirmatory analysis; asked by review round 4): split Pilot 39's B - A into
C - A (decisions vs the model's own stated beliefs) and B - C (recalibration of those beliefs), with paired person
bootstrap CIs, overall and per lambda. Reuses analyze.py's code unchanged."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.argv = [sys.argv[0]]
ns = {"__file__": os.path.join(HERE, "analyze.py")}; exec(open(ns["__file__"]).read().split("\nres = {")[0], ns)
bd, scA, scB, scC, pairs = ns["boot_diff"], ns["scA"], ns["scB"], ns["scC"], ns["pairs"]
out = {"C_minus_A": bd(scC, scA, pairs, 21), "B_minus_C": bd(scB, scC, pairs, 22),
       "by_lambda": {str(l): {"C_minus_A": bd(scC, scA, [k for k in pairs if k[1] == l], 30 + l), "B_minus_C": bd(scB, scC, [k for k in pairs if k[1] == l], 40 + l)} for l in (1, 4)}}
print(json.dumps(out, indent=1)); json.dump(out, open(os.path.join(HERE, "decompose.json"), "w"), indent=1)
