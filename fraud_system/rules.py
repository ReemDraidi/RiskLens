"""
Rule-based detection, defined in YAML (no code changes needed).

Example rule in config/<domain>.yaml:

  - id: SAL-01
    name: Sale outside opening hours
    level: transaction
    when: "hours_outside_open > 0"          # any pandas expression on the features
    category: policy_violation              # policy_violation | risk_indicator
    severity: high                          # low | medium | high
    explain: "Sale at {hour:.0f}:00, outside opening hours."

`category` matters:
  policy_violation -> breaks a configured business rule (always reported)
  risk_indicator   -> suspicious but allowed; raises the risk score only
"""
import pandas as pd

SEVERITY_POINTS = {"low": 1, "medium": 2, "high": 3}


def validate_rules(rules, available_columns):
    """Return a list of problems in user-written rules (shown in the app)."""
    problems = []
    seen = set()
    for r in rules:
        rid = r.get("id", "?")
        for key in ("id", "name", "level", "when", "category"):
            if key not in r:
                problems.append(f"Rule {rid}: missing '{key}'.")
        if rid in seen:
            problems.append(f"Rule {rid}: duplicated id.")
        seen.add(rid)
        if r.get("category") not in ("policy_violation", "risk_indicator"):
            problems.append(f"Rule {rid}: category must be policy_violation or risk_indicator.")
    return problems


def evaluate_rules(frame, rules, level):
    """Apply all enabled rules of one level.

    Returns a DataFrame aligned with `frame` containing:
      rules_fired  - list of rule ids
      policy_hit   - True if any policy_violation rule fired
      rule_points  - sum of severity points (used to rank alerts)
      rule_errors  - rules that failed to run (bad expression)
    """
    fired = pd.Series([[] for _ in range(len(frame))], index=frame.index, dtype=object)
    policy = pd.Series(False, index=frame.index)
    points = pd.Series(0, index=frame.index)
    errors = []
    for r in rules:
        if r.get("level") != level or not r.get("enabled", True):
            continue
        try:
            mask = frame.eval(r["when"]).fillna(False).astype(bool)
        except Exception as exc:  # a typo in a user rule must not crash the system
            errors.append(f"{r.get('id')}: {exc}")
            continue
        for idx in frame.index[mask]:
            fired.at[idx] = fired.at[idx] + [r["id"]]
        if r.get("category") == "policy_violation":
            policy |= mask
        points += mask.astype(int) * SEVERITY_POINTS.get(r.get("severity", "medium"), 2)
    return pd.DataFrame({"rules_fired": fired, "policy_hit": policy, "rule_points": points}), errors


def rule_messages(row, rules_by_id, context):
    """Human-readable sentences for the rules a record broke."""
    out = []
    for rid in row["rules_fired"]:
        r = rules_by_id[rid]
        try:
            text = r.get("explain", r["name"]).format(**{**context, **row.to_dict()})
        except Exception:
            text = r["name"]
        label = "Policy violation" if r["category"] == "policy_violation" else "Risk indicator"
        out.append(f"[{label} {rid}] {text}")
    return out
