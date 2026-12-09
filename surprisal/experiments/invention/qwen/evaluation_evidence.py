"""Record item-level evaluation diagnostics from evaluated output rows."""
import asyncio
from urllib.error import HTTPError

import qualia


def capture_rows(rows, model_id):
    table = qualia.table("qwen-reaction-world-evaluation-items", title="Reaction-world evaluation items")
    records, identifiers = [], []
    for row in rows:
        identifiers.append(f"{row['name']}:{row['step']}:{row['type']}:{row['s']}->{row['t']}")
        records.append({"model": model_id, "run": str(row["name"]), "step": int(row["step"]),
                        "fewshot": bool(row["fewshot"]), "item_type": str(row["type"]),
                        "start": str(row["s"]), "target": str(row["t"]), "samples": int(row["N"]),
                        "successes": int(row["succ"]), "malformed_fraction": float(row["st_malformed"]),
                        "item_seconds": float(row["t_item"]), "peak_gpu_gib": float(row["peak_device_gb"]),
                        "p_def_new": float(row["p_def_new"]), "p_def_solving": float(row["p_def_solving"])})
    async def write_records():
        try:
            existing = set((await table.read())["row_ids"])
        except HTTPError as exc:
            if exc.code != 404:
                raise
            existing = set()
        pending_records, pending_ids = [], []
        for record, row_id in zip(records, identifiers):
            if row_id not in existing:
                pending_records.append(record); pending_ids.append(row_id)
        if pending_records:
            receipt = await table.write(pending_records, row_ids=pending_ids)
            print(f"Evaluation evidence: {receipt['claim_id']}, wrote {len(pending_records)} item rows", flush=True)
    asyncio.run(write_records())
