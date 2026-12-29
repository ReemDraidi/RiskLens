"""
Rule-based detection, defined in YAML (no code changes needed).

Example rule in config/<domain>.yaml:

  - id: SAL-01
    name: Sale outside opening hours
    level: transaction
    when: "hours_outside_open > 0"          # a condition on the columns of the level
    category: policy_violation              # policy_violation | risk_indicator
    severity: high                          # low | medium | high
    explain: "Sale at {hour:.0f}:00, outside opening hours."

`category` matters:
  policy_violation -> breaks a configured business rule (always reported)
  risk_indicator   -> suspicious but allowed; raises the risk score only

Rules can be edited in the app, so `when` is treated as untrusted text: only
comparisons, and/or/not, simple arithmetic, numbers, text and column names are
accepted. Function calls, attributes (a.b) and "@" are refused, so a rule can
never run Python code.
"""
import ast
import string

import pandas as pd

SEVERITY_POINTS = {"low": 1, "medium": 2, "high": 3}


ALLOWED_SYNTAX = (
    ast.Expression, ast.Name, ast.Load, ast.Constant, ast.List, ast.Tuple,
    ast.Compare, ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.In, ast.NotIn,
    ast.BoolOp, ast.And, ast.Or, ast.UnaryOp, ast.Not, ast.Invert, ast.USub, ast.UAdd,
    ast.BinOp, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.BitAnd, ast.BitOr,
)


def safe_condition(when, columns=None):
    """Check the `when` text of a rule and return it in a clean form for pandas.

    Raises ValueError with a readable message when the text is not a plain
    condition or, if `columns` is given, when it uses an unknown column."""
    try:
        tree = ast.parse(str(when).strip(), mode="eval")
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        raise ValueError(f"the condition '{when}' is not written correctly") from None
    for node in ast.walk(tree):
        if not isinstance(node, ALLOWED_SYNTAX):
            raise ValueError("only comparisons, and/or/not, + - * / and column names are allowed in a condition")
        if columns is not None and isinstance(node, ast.Name) and node.id not in columns:
            raise ValueError(f"unknown column '{node.id}'")
    return ast.unparse(tree)


class _SafeFormatter(string.Formatter):
    """Fills {column} in an `explain` sentence, but refuses {column.attribute} and {column[key]}."""
    def get_field(self, field_name, args, kwargs):
        if "." in field_name or "[" in field_name:
            raise ValueError("only column names are allowed in an explanation")
        return super().get_field(field_name, args, kwargs)


def validate_rules(rules, level_columns=None):
    """Return a list of problems in user-written rules (shown in the app).

    `level_columns` (optional) = {level: names a rule of that level can use}."""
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
        columns = None
        if level_columns and "level" in r:
            if r["level"] not in level_columns:
                problems.append(f"Rule {rid}: unknown level '{r['level']}'. Use one of: {', '.join(level_columns)}.")
            columns = level_columns.get(r["level"])
        if "when" in r:
            try:
                safe_condition(r["when"], columns)
            except ValueError as exc:
                problems.append(f"Rule {rid}: {exc}.")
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
            mask = frame.eval(safe_condition(r["when"], set(frame.columns))).fillna(False).astype(bool)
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
            text = _SafeFormatter().format(r.get("explain", r["name"]), **{**context, **row.to_dict()})
        except Exception:
            text = r["name"]
        label = "Policy violation" if r["category"] == "policy_violation" else "Risk indicator"
        out.append(f"[{label} {rid}] {text}")
    return out
