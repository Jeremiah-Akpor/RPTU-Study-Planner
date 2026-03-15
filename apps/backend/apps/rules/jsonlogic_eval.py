

def jl_eval(expr, data):
    """Minimal JSONLogic evaluator for constraint subset."""
    if expr is None:
        return None

    if isinstance(expr, (int, float, str, bool)):
        return expr

    if isinstance(expr, list):
        return [jl_eval(x, data) for x in expr]

    if not isinstance(expr, dict):
        return expr

    if len(expr) != 1:
        raise ValueError(f"Invalid JSONLogic object (expected 1 key): {expr}")

    op, args = next(iter(expr.items()))
    if not isinstance(args, list):
        args = [args]

    if op == "var":
        # {"var":"metrics.x"} or {"var":["metrics.x", default]}
        if len(args) == 0:
            return None

        path = args[0]
        default = None

        if isinstance(path, list):
            default = path[1] if len(path) > 1 else None
            path = path[0]
        elif len(args) > 1:
            default = args[1]

        cur = data
        for part in str(path).split("."):
            if isinstance(cur, dict) and part in cur:
                cur = cur[part]
            else:
                return default
        return cur

    if op == "and":
        seq = args[0] if len(args) == 1 and isinstance(args[0], list) else args
        return all(bool(jl_eval(a, data)) for a in seq)

    if op == "or":
        seq = args[0] if len(args) == 1 and isinstance(args[0], list) else args
        return any(bool(jl_eval(a, data)) for a in seq)

    a = jl_eval(args[0], data) if len(args) > 0 else None
    b = jl_eval(args[1], data) if len(args) > 1 else None

    if op == "==": return a == b
    if op == "!=": return a != b
    if op == ">":  return a > b
    if op == ">=": return a >= b
    if op == "<":  return a < b
    if op == "<=": return a <= b

    raise NotImplementedError(f"Unsupported op: {op}")


def eval_constraint_expr(expr_jsonb, metrics_dict):
    """Convenience wrapper."""
    return bool(jl_eval(expr_jsonb, {"metrics": metrics_dict}))
