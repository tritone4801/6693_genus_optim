"""Precommitted random permutations; measured PPA cannot affect proposals.

ProposalPlan(root, path=None).freeze(legal_configs,controls,seeds=(11,29,47));
.load(); .order(seed); .next(seed); .claim(seed,attempt_id).
Default file: config/proposals.lock.json; consumption is in runs/ledger.jsonl.
Configuration ID is its sorted-key compact UTF-8 JSON text. The complete
control-excluded canonical list is shuffled exactly once with random.Random.
"""
from __future__ import annotations
import json
from pathlib import Path
import platform
import random
from .ledger import FileLock, Ledger, PROTOCOL, atomic_json, canonical_json, digest


class ProposalPlan:
    def __init__(self, root, path=None):
        self.root = Path(root)
        self.path = Path(path) if path is not None else self.root / "config/proposals.lock.json"
        self.ledger = Ledger(self.root / "runs/ledger.jsonl")
        self.lock_path = self.root / "runs/.proposals.lock"

    def freeze(self, legal_configs, controls, seeds=(11, 29, 47)):
        with FileLock(self.lock_path):
            legal = sorted({canonical_json(item) for item in legal_configs})
            control_values = list(controls.values()) if isinstance(controls, dict) else list(controls)
            fixed = [canonical_json(item) for item in control_values]
            if len(legal) < 8 or len(fixed) != 2 or len(set(fixed)) != 2 or not set(fixed) <= set(legal):
                raise ValueError("At least eight legal configurations and two distinct legal controls are required")
            if list(seeds) != [11, 29, 47]:
                raise ValueError("This protocol uses exactly seeds 11, 29 and 47")
            inputs = {"legal_configuration_ids": legal, "control_configuration_ids": fixed,
                "seeds": list(seeds), "canonical_serialization": "sorted-key compact UTF-8 JSON; ensure_ascii=false; no NaN"}
            if self.path.exists():
                existing = self.load()
                if existing["inputs"] != inputs:
                    raise ValueError("Frozen proposal domain/controls changed")
                return existing
            if any(row.get("event") == "synthesis_reserved" for row in self.ledger.events()):
                raise ValueError("Persist the complete orders before any seed evaluation")
            pool = [item for item in legal if item not in fixed]
            orders = {}
            for seed in seeds:
                order = list(pool)
                random.Random(seed).shuffle(order)
                orders[str(seed)] = {"configuration_ids": order, "order_hash": digest(order)}
            plan = {"schema_version": 1, "protocol": PROTOCOL, "inputs": inputs,
                "python_version": platform.python_version(), "python_implementation": platform.python_implementation(),
                "rng": "random.Random(seed).shuffle", "random_cap": min(12, len(pool)//2), "orders": orders}
            plan["plan_hash"] = digest(plan)
            atomic_json(self.path, plan)
            return plan

    def load(self):
        plan = json.loads(self.path.read_text(encoding="utf-8"))
        if plan.get("protocol") != PROTOCOL or plan.get("plan_hash") != digest({k:v for k,v in plan.items() if k != "plan_hash"}):
            raise ValueError("Frozen proposal-plan identity changed")
        pool = set(plan["inputs"]["legal_configuration_ids"]) - set(plan["inputs"]["control_configuration_ids"])
        for seed in (11, 29, 47):
            row = plan["orders"][str(seed)]
            if (len(row["configuration_ids"]) != len(pool) or set(row["configuration_ids"]) != pool
                    or row["order_hash"] != digest(row["configuration_ids"])):
                raise ValueError("A frozen seeded permutation changed")
        return plan

    def order(self, seed):
        return list(self.load()["orders"][str(seed)]["configuration_ids"])

    def _claims(self, seed, plan):
        order, claims, ids = plan["orders"][str(seed)]["configuration_ids"], [], set()
        for event in self.ledger.events():
            if event.get("event") != "proposal_claimed" or event.get("seed") != seed:
                continue
            index = len(claims)
            if (event.get("proposal_plan_hash") != plan["plan_hash"] or event.get("proposal_index") != index
                    or index >= plan["random_cap"] or event.get("configuration_id") != order[index]
                    or event.get("attempt_id") in ids):
                raise ValueError("Proposal cursor/order identity is inconsistent")
            claims.append(event)
            ids.add(event["attempt_id"])
        return claims

    def next(self, seed):
        plan = self.load()
        claims = self._claims(seed, plan)
        if len(claims) >= plan["random_cap"]:
            return None
        key = plan["orders"][str(seed)]["configuration_ids"][len(claims)]
        return {"seed": seed, "proposal_index": len(claims), "configuration_id": key,
            "configuration": json.loads(key), "proposal_plan_hash": plan["plan_hash"]}

    def claim(self, seed, attempt_id):
        with FileLock(self.lock_path):
            if not attempt_id:
                raise ValueError("A unique nonempty attempt ID is required")
            plan = self.load()
            claims = self._claims(seed, plan)
            if any(row.get("event") == "proposal_claimed" and row.get("attempt_id") == attempt_id
                    and row.get("seed") != seed for row in self.ledger.events()):
                raise ValueError("Attempt IDs are project-wide; no cross-seed identity reuse")
            for old in claims:
                if old["attempt_id"] == attempt_id:
                    return {**old, "configuration": json.loads(old["configuration_id"])}
            proposal = self.next(seed)
            if proposal is None:
                return None
            self.ledger.append({"event": "proposal_claimed", "protocol": PROTOCOL,
                **{k:v for k,v in proposal.items() if k != "configuration"}, "attempt_id": attempt_id})
            return {**proposal, "attempt_id": attempt_id}
