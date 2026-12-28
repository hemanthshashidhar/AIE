"""Bounded named calculations. Only numeric literals, references and four operations."""
import ast
from fractions import Fraction
import operator
import re

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}
NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,31}")


def expand_rates(expr):
    """Expand a decimal or parenthesized fractional rate at the start of a term."""
    expr = expr.replace("×", "*").replace("÷", "/")
    def rate(match):
        prior = expr[:match.start()].rstrip("+- \t")
        # A binary plus or minus starts a term, a unary one after / does not.
        prefix = expr[:match.start()].rstrip()
        if prior.endswith("/") or (prefix and prefix[-1] not in "(*+-"):
            raise ValueError("Ambiguous percentage. Use a decimal rate or explicit parentheses.")
        return "(" + match[1] + "/100)*"
    literal = r"([0-9]+(?:\.[0-9]+)?|\.[0-9]+|\(\s*[0-9]+\s*/\s*[0-9]+\s*\))"
    return re.sub(literal + r"\s*%\s+of\s+", rate, expr, flags=re.I)


def _read(text):
    parts = [line.strip() for line in re.split(r"[;\n]", text) if line.strip()]
    if len(parts) > 12:
        raise ValueError("Use at most 12 calculations.")
    steps = {}
    for line in parts:
        name, sep, expr = line.partition("=")
        name = name.strip()
        if not sep or not NAME.fullmatch(name) or name in steps:
            raise ValueError("Use each variable name once, for example total = price * quantity.")
        if len(expr.strip()) > 160:
            raise ValueError("Simplify this expression.")
        expr = expand_rates(expr.strip())
        if not re.fullmatch(r"[A-Za-z0-9_.+*/() -]{1,160}",expr):
            raise ValueError("Invalid expression. Use only numbers, names and + - * /.")
        try:
            root = ast.parse(expr,mode="eval").body
        except SyntaxError:
            raise ValueError("Check the expression syntax.") from None
        if sum(1 for _ in ast.walk(root)) > 64:
            raise ValueError("Simplify this expression.")
        deps = sorted({n.id for n in ast.walk(root) if isinstance(n,ast.Name)})
        steps[name] = (expr,root,deps)
    if not steps:
        raise ValueError("Enter a named calculation.")
    return steps


def _value(node, expr, values):
    if isinstance(node,ast.Name):
        return values[node.id]
    if isinstance(node,ast.Constant):
        token = ast.get_source_segment(expr,node)
        if not re.fullmatch(r"(?:[0-9]{1,30}(?:\.[0-9]{1,18})?|\.[0-9]{1,18})",token):
            raise ValueError("Use plain decimal literals.")
        return Fraction(token)
    if isinstance(node,ast.UnaryOp) and isinstance(node.op,(ast.UAdd,ast.USub)):
        arg = _value(node.operand,expr,values)
        return -arg if isinstance(node.op,ast.USub) else arg
    if not isinstance(node,ast.BinOp) or type(node.op) not in OPS:
        raise ValueError("Only the four basic arithmetic operations are supported.")
    a,b = _value(node.left,expr,values),_value(node.right,expr,values)
    if isinstance(node.op,ast.Div) and not b:
        raise ValueError("Division by zero. Check the denominator.")
    result = OPS[type(node.op)](a,b)
    if max(result.numerator.bit_length(),result.denominator.bit_length())>1024:
        raise ValueError("Intermediate result is too large.")
    # Reverse the operation as an arithmetic consistency check.
    if isinstance(node.op,ast.Add):
        valid = result-b == a
    elif isinstance(node.op,ast.Sub):
        valid = result+b == a
    elif isinstance(node.op,ast.Mult):
        valid = result/b == a if b else result == 0
    else:
        valid = result*b == a
    if not valid:
        raise ValueError("Arithmetic consistency check failed.")
    return result


def format_value(value):
    from decimal import Decimal, localcontext
    with localcontext() as ctx:
        ctx.prec = 60
        decimal = Decimal(value.numerator) / Decimal(value.denominator)
        if Fraction(decimal) == value and len(format(decimal,"f"))<=70:
            return format(decimal,"f")
    return str(value)


def calculate_plan(text):
    steps = _read(text)
    values, order = {}, []
    for _, _, deps in steps.values():
        if any(d not in steps for d in deps):
            raise ValueError("Define every referenced variable. Names are case-sensitive.")
    while len(values) < len(steps):
        previous = len(values)
        for name,(expr,root,deps) in steps.items():
            if name not in values and all(d in values for d in deps):
                values[name] = _value(root,expr,values)
                order.append(dict(name=name,depends_on=deps,value=format_value(values[name])))
        if previous == len(values):
            raise ValueError("Circular dependency. Remove the loop between definitions.")
    return order
