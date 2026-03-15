from django import forms
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

EXPR_RIGHT_KIND = (("const", "Constant"), ("metric", "Metric"))
EXPR_LEFT_KIND = (("metric", "Metric"),)

EXPR_OPS = (("==", "=="), ("!=", "!="), (">", ">"), (">=", ">="), ("<", "<"), ("<=", "<="))


class ConstraintExprRowForm(forms.Form):
    left_kind = forms.ChoiceField(choices=EXPR_LEFT_KIND, required=True)
    left_metric = forms.CharField(required=False)

    op = forms.ChoiceField(choices=EXPR_OPS, required=True)

    right_kind = forms.ChoiceField(choices=EXPR_RIGHT_KIND, required=True)
    right_metric = forms.CharField(required=False)
    right_const = forms.CharField(required=False)

    DELETE = forms.BooleanField(required=False)

    def clean(self):
        cleaned = super().clean()

        if cleaned.get("DELETE"):
            return cleaned

        lk = cleaned.get("left_kind") or "metric"
        lm = (cleaned.get("left_metric") or "").strip()

        rk = cleaned.get("right_kind") or "const"
        rm = (cleaned.get("right_metric") or "").strip()
        rc = (cleaned.get("right_const") or "").strip()

        if lk != "metric" or not lm:
            raise ValidationError(_("Left side must be a metric."))

        if rk == "metric":
            if not rm:
                raise ValidationError(_("Right side metric is required."))
        else:
            if rc == "":
                raise ValidationError(_("Right side constant is required."))

        return cleaned


def make_constraint_expr_formset(prefix, data=None, initial=None):
    FS = forms.formset_factory(ConstraintExprRowForm, extra=0, can_delete=True)
    return FS(data=data, initial=initial, prefix=prefix)


def expr_rows_to_jsonlogic(fs, combine="and") -> dict:
    """
    Convert validated expr-row formset into JSONLogic.

    IMPORTANT CONTRACT (per tests):
      - Always wrap in {"and":[...]} or {"or":[...]} EVEN for a single clause.
      - Empty => {}.

    Left/Right are JSONLogic terms:
      - metric => {"var": "metrics.<code>"}
      - const  => parsed number if possible, else string
    """
    combine = (combine or "and").strip().lower()
    if combine not in ("and", "or"):
        combine = "and"

    def metric_var(code: str) -> dict:
        return {"var": f"metrics.{code}"}

    def parse_const(raw: str):
        s = (raw or "").strip()
        try:
            if "." in s:
                return float(s)
            return int(s)
        except Exception:
            return s

    clauses = []

    for f in fs.forms:
        cd = getattr(f, "cleaned_data", {}) or {}
        if not cd or cd.get("DELETE"):
            continue

        op = cd.get("op")

        left_code = (cd.get("left_metric") or "").strip()
        left = metric_var(left_code) if left_code else None

        if (cd.get("right_kind") or "const") == "metric":
            right_code = (cd.get("right_metric") or "").strip()
            right = metric_var(right_code) if right_code else None
        else:
            right = parse_const(cd.get("right_const"))

        clauses.append({op: [left, right]})

    if not clauses:
        return {}

    # always wrap, even for one clause (this is what your test demands)
    return {combine: clauses}




def jsonlogic_to_expr_rows(expr_jsonb) -> list[dict]:
    """
    Best-effort hydration back into rows for the UI.
    Supports:
      - single clause: {"==":[{"var":"metrics.x"}, 30]}
      - and-clause: {"and":[...same...]}
    """
    if not expr_jsonb:
        return []

    def decode_term(term):
        # metric var
        if isinstance(term, dict) and "var" in term and isinstance(term["var"], str):
            v = term["var"]
            if v.startswith("metrics."):
                return ("metric", v.split("metrics.", 1)[1])
        # const
        return ("const", term)

    def decode_clause(clause):
        if not isinstance(clause, dict) or len(clause.keys()) != 1:
            return None
        op = next(iter(clause.keys()))
        args = clause.get(op)
        if not isinstance(args, list) or len(args) != 2:
            return None

        (lk, lv) = decode_term(args[0])
        (rk, rv) = decode_term(args[1])

        row = {
            "left_kind": "metric",
            "left_metric": lv if lk == "metric" else "",
            "op": op,
            "right_kind": rk,
            "right_metric": rv if rk == "metric" else "",
            "right_const": "" if rk == "metric" else ("" if rv is None else str(rv)),
        }
        return row

    # AND wrapper
    if isinstance(expr_jsonb, dict) and "and" in expr_jsonb and isinstance(expr_jsonb["and"], list):
        out = []
        for c in expr_jsonb["and"]:
            r = decode_clause(c)
            if r:
                out.append(r)
        return out

    # single clause
    r = decode_clause(expr_jsonb)
    return [r] if r else []