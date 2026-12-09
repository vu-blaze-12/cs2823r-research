"""Write a frozen per-size interim report from captured preregistered results."""
import argparse
import asyncio
from pathlib import Path

import qualia

HERE = Path(__file__).resolve().parent
LABELS = {
    "P1_new_bits_rise": "P1: rise in new-definition surprisal (bits)",
    "P2_share_dir_above_chance": "P2: recognition margin over chance",
    "P3_gap_reach_topp0.95_falls": "P3: decline in top-p 0.95 gap reachability",
    "P4_tilt_cov1024_gain": "P4: coverage gain from novelty tilt",
}


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--prefix", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--output", default="RESULTS.md")
    args = parser.parse_args()
    primary = await qualia.table("qwen-reaction-world-primary-tests").read()
    conditions = await qualia.table("qwen-reaction-world-decision-conditions").read()
    trajectories = await qualia.table("qwen-reaction-world-trajectories").read()
    rows = {row["test"]: row for row in primary["rows"] if row["prefix"] == args.prefix}
    decision_rows = [row for row in conditions["rows"] if row["prefix"] == args.prefix]
    seeds = {row["run"] for row in trajectories["rows"] if row["prefix"] == args.prefix}
    if set(rows) != set(LABELS) or len(decision_rows) != 1 or len(seeds) != 2:
        raise ValueError("The full four-test result, decision conditions, and two seeds are required")
    decision = decision_rows[0]
    output = HERE / args.output
    if output.exists():
        raise FileExistsError("Existing RESULTS.md is preserved; append future results explicitly")
    lines = ["---", "qualia: writeup", "---", "", f"# Reaction-world results: {args.model}", "",
             "## Scope", "", f"This interim report covers the two preregistered data-order seeds [[claim:{trajectories['claim_id']}]] and the first 30 held-out items per type [[claim:{primary['claim_id']}]]. The item bootstrap averages seeds before resampling; its intervals do not include between-seed uncertainty. The baseline used a few-shot prompt while fine-tuned checkpoints used zero-shot prompts, so primary contrasts begin at step 50.", "",
             "Each query asks for a path between mixtures of four species within five steps. The held-out gap class uses reaction compositions absent from training. New-definition surprisal is the negative log2 probability of proposing one of those compositions; recognition measures the share of direction-consistent new-definition probability assigned to solving compositions. Reachability requires every token of a solving definition to survive top-p truncation. The novelty tilt increases proposal mass for the held-out class while preserving at least 99% mean retention on base and comb controls.", "",
             "## Preregistered predictions", "", "| Test | Mean effect [95% CI] | Holm p | Verdict |", "| --- | ---: | ---: | --- |"]
    for key, label in LABELS.items():
        row = rows[key]
        number = int(key[1])
        untestable = number in (2, 3) and decision[f"p{number}_untestable"]
        verdict = "untestable" if untestable else "falsified" if decision[f"p{number}_falsified"] else "supported" if row["supported"] else "not supported"
        p_value = "0*" if row["p_holm"] == 0 else f"{row['p_holm']:.4f}"
        lines.append(f"| {label} | {row['mean']:.3f} [{row['ci_low']:.3f}, {row['ci_high']:.3f}] | {p_value} | {verdict} |")
    lines += ["", f"Table: Two-seed tests on held-out gap items. [[claim:{primary['claim_id']}]]", "",
              "*A reported bootstrap p-value of zero means no resampled replicate fell on the null side; it does not establish a true probability of zero.", "",
              f"The minimum seed-averaged comb reachability across fine-tuned checkpoints was {decision['p3_min_comb_reach']:.3f}; the minimum selected novelty-tilt coefficient across seeds was {decision['p4_min_beta']:.2f}. [[claim:{conditions['claim_id']}]]", "",
              "## Remaining scope", "", "This report is interim. A four-size trend requires completed results for all four model sizes; no such trend is reported here. Checkpoint-level summaries and complete test outputs are available in the linked files.", "",
              f"- [Per-seed checkpoint summaries](results/{args.prefix}_summary.csv)",
              f"- [Primary and selected secondary tests](results/{args.prefix}_tests.json)",
              f"- [Per-seed secondary analyses](logs/{args.prefix}_secondary_analysis.txt)",
              "- [Preregistration](PREREG.md)", ""]
    output.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {output}", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
