"""Static checks for explicit Python function requests. No dynamic execution."""
import ast
from dataclasses import dataclass
import keyword
import re
import warnings


def _parameters(args):
    def names(items):
        return tuple(arg.arg for arg in items)

    def defaults(items):
        return tuple(ast.dump(value) if value is not None else None for value in items)

    return (names(args.posonlyargs), names(args.args), defaults(args.defaults),
            args.vararg.arg if args.vararg else None, names(args.kwonlyargs),
            defaults(args.kw_defaults), args.kwarg.arg if args.kwarg else None)


def _placeholder(node):
    if isinstance(node, ast.Pass):
        return True
    if isinstance(node, ast.Return):
        return isinstance(node.value, ast.Constant) and node.value.value is Ellipsis
    if isinstance(node, ast.Raise):
        exc = node.exc.func if isinstance(node.exc, ast.Call) else node.exc
        return isinstance(exc, ast.Name) and exc.id == "NotImplementedError"
    return False


@dataclass(frozen=True)
class FunctionRequest:
    name: str | None
    parameters: tuple | None = None
    asynchronous: bool = False
    no_imports: bool = False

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
        if self.no_imports and any(isinstance(n, (ast.Import,ast.ImportFrom)) for n in ast.walk(tree)):
            return ["Remove import statements as requested."]
        for node in defs:
            if self.asynchronous and not isinstance(node,ast.AsyncFunctionDef):
                return ["Define the requested function with async def."]
            if self.parameters is not None and _parameters(node.args) != self.parameters:
                return ["Match the requested parameter names, order, kinds and defaults."]
            body = [n for n in node.body if not (isinstance(n,ast.Expr) and
                    isinstance(n.value,ast.Constant) and (isinstance(n.value.value,str) or n.value.value is Ellipsis))]
            if not body or all(_placeholder(n) for n in body):
                return ["Implement the function instead of returning an empty stub."]
        return []


def detect(question):
    match = re.match(r"^(?:please\s+)?(?:write|implement|generate|create|return|give me)\s+"
                     r"(?:(?:a|an|the|only)\s+)*(?:(async|asynchronous)\s+)?python(?: 3)?\s+(?:(async|asynchronous)\s+)?function\b",question.strip(),re.I)
    if not match:
        return None
    rest = question.strip()[match.end():]
    if re.search(r"\b(?:explain|explanation|walkthrough|discuss)\b",rest,re.I):
        return None
    explicit = re.match(r"\s+(?:(?:called|named)\s+`?|`)([A-Za-z_]\w*)",rest,re.I)
    signature = re.match(r"\s+([A-Za-z_]\w*)\s*\(", rest)
    name = (explicit or signature)[1] if explicit or signature else None
    if name and keyword.iskeyword(name):
        name = None
    parameters = None
    if name:
        suffix = rest[(explicit or signature).start(1)+len(name):]
        declared = re.match(r"\s*\(([^()\n]{0,256})\)", suffix)
        if declared:
            try:
                header = ast.parse("def requested(" + declared[1] + "): pass")
                args = header.body[0].args
                # Only interpret signatures whose defaults are literals.
                if all(isinstance(v, ast.Constant) or v is None for v in args.defaults + args.kw_defaults):
                    parameters = _parameters(args)
            except (SyntaxError, TypeError, ValueError, RecursionError):
                pass
    no_imports = bool(re.search(r"\b(?:without (?:any )?imports|no imports|do not import)\b",rest,re.I))
    return FunctionRequest(name, parameters, bool(match[1] or match[2]), no_imports)
