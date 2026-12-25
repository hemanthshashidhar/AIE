"""Static checks for explicit Python function requests. No dynamic execution."""
import ast
from dataclasses import dataclass
import keyword
import re
import warnings


@dataclass(frozen=True)
class FunctionRequest:
    name: str | None

    def errors(self, answer):
        source = answer.strip()
        if len(source)>12000 or len(source.splitlines())>300:
            return ["Keep the Python source under 12,000 characters and 300 lines."]
        if source.startswith("```"):
            block = re.fullmatch(r"```(?:py|python)?[ \t]*\n([\s\S]+?)\n```",source,re.I)
            if not block:
                return ["Return a single complete Python code block."]
            source = block[1]
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", SyntaxWarning)
                tree = ast.parse(source, mode="exec")
                if sum(1 for _ in ast.walk(tree))>1600:
                    return ["Simplify the Python source."]
                # Validate scope errors such as return outside a function. Never run the result.
                compile(tree,"<answer>","exec",dont_inherit=True)
        except SyntaxError as exc:
            return [f"Fix Python syntax near line {exc.lineno or 1}."]
        except (ValueError, TypeError, RecursionError, OverflowError):
            return ["Return valid, bounded Python source."]
        defs = [n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
        if self.name:
            defs = [n for n in defs if n.name == self.name]
            if len(defs)!=1:
                return [f"Define exactly one top-level Python function named {self.name}."]
        if not defs:
            return ["Include a top-level Python function."]
        for node in defs:
            body = [n for n in node.body if not (isinstance(n,ast.Expr) and
                    isinstance(n.value,ast.Constant) and (isinstance(n.value.value,str) or n.value.value is Ellipsis))]
            if not body or all(isinstance(n,ast.Pass) for n in body):
                return ["Implement the function instead of returning an empty stub."]
        return []


def detect(question):
    match = re.match(r"^(?:please\s+)?(?:write|implement|generate|create|return|give me)\s+"
                     r"(?:(?:a|an|the|only)\s+)*python(?: 3)?\s+function\b",question.strip(),re.I)
    if not match:
        return None
    rest = question.strip()[match.end():]
    if re.search(r"\b(?:explain|explanation|walkthrough|discuss)\b",rest,re.I):
        return None
    explicit = re.match(r"\s+(?:(?:called|named)\s+`?|`)([A-Za-z_]\w*)",rest,re.I)
    signature = re.match(r"\s+([A-Za-z_]\w*)\s*\(", rest)
    name = (explicit or signature)[1] if explicit or signature else None
    return FunctionRequest(None if name and keyword.iskeyword(name) else name)
