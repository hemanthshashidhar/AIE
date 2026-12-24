"""Small exact affine solver with an independent substitution pass. No eval."""
import ast
from fractions import Fraction
import re


def _linear(node):
    if isinstance(node, ast.Constant) and type(node.value) is int:
        return Fraction(0), Fraction(node.value)
    if isinstance(node, ast.Name) and node.id == "x":
        return Fraction(1), Fraction(0)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        sign = -1 if isinstance(node.op, ast.USub) else 1
        a,b = _linear(node.operand)
        return sign*a,sign*b
    if isinstance(node, ast.BinOp):
        a,b = _linear(node.left)
        c,d = _linear(node.right)
        if isinstance(node.op, ast.Add):
            return a+c,b+d
        if isinstance(node.op, ast.Sub):
            return a-c,b-d
        if isinstance(node.op, ast.Mult) and not (a and c):
            return a*d+b*c,b*d
        if isinstance(node.op, ast.Div) and not c and d:
            return a/d,b/d
    raise ValueError("Only linear equations with constant denominators")


def _substitute(node, x):
    if isinstance(node, ast.Name):
        return x
    if isinstance(node, ast.Constant):
        return Fraction(node.value)
    if isinstance(node, ast.UnaryOp):
        operand = _substitute(node.operand,x)
        return operand if isinstance(node.op,ast.UAdd) else -operand
    left,right = _substitute(node.left,x),_substitute(node.right,x)
    if isinstance(node.op,ast.Add):
        return left+right
    if isinstance(node.op,ast.Sub):
        return left-right
    if isinstance(node.op,ast.Mult):
        return left*right
    return left/right


def equation(question):
    text = re.sub(r"^solve(?: for x)?\s*:?\s*", "", question.strip().lower()).rstrip("?")
    if "x" not in text or text.count("=")!=1 or not re.fullmatch(r"[ 0-9x+*/()=-]{3,160}",text):
        return None
    if re.search(r"\b0x\d",text):
        return None
    text = re.sub(r"(?<=\d)(?=x|\()", "*", text)
    try:
        left,right = [ast.parse(s.strip(),mode="eval").body for s in text.split("=")]
        if sum(1 for n in (left,right) for _ in ast.walk(n))>80:
            return None
        a,b = _linear(left)
        c,d = _linear(right)
        if a == c:
            return ("All real x" if b == d else "No solution", "Compared exact coefficients")
        x = (d-b)/(a-c)
        v = _substitute(left,x)
        if v != _substitute(right,x):
            return None
        return f"x = {x}", f"Exact substitution gives {v} on both sides"
    except (ValueError,SyntaxError,ZeroDivisionError,RecursionError):
        return None
