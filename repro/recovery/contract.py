"""Additional local-helper structure checks and an environment-step guard."""
import ast


def helper_code(candidate):
    """Call after the ordinary native candidate checker, never instead of it."""
    if len(candidate["cells"]) != 1:
        raise ValueError("recovery must have exactly one cell")
    code = candidate["cells"][0]["code"]
    tree = ast.parse(code)
    functions = []
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        if not isinstance(node, ast.FunctionDef) or node.name != "recover":
            raise ValueError("top level may only import and define recover")
        functions.append(node)
    if len(functions) != 1:
        raise ValueError("exactly one recover function required")
    node = functions[0]
    args = node.args
    if node.decorator_list or node.returns or args.defaults or args.kw_defaults or args.kwonlyargs or args.posonlyargs or args.vararg or args.kwarg:
        raise ValueError("plain recover(ctx) signature required")
    if len(args.args) != 1 or args.args[0].arg != "ctx" or args.args[0].annotation:
        raise ValueError("plain recover(ctx) signature required")
    return code


class RecoveryStepLimit(RuntimeError):
    pass


class StepGuard:
    """Wrap the already-recording backend step only while a helper runs."""
    def __init__(self, backend, maximum):
        if not isinstance(maximum, int) or not 0 <= maximum <= 6:
            raise ValueError("local budget must be 0..6")
        self.backend, self.maximum = backend, maximum
        self.start = backend.env_steps()
        self.original = backend._step
        self.exceeded = False

    def step(self, action):
        if self.backend.env_steps()-self.start >= self.maximum:
            self.exceeded = True
            raise RecoveryStepLimit("local recovery environment-step cap reached")
        return self.original(action)

    def __enter__(self):
        self.backend._step = self.step
        return self

    def __exit__(self, kind, value, traceback):
        self.backend._step = self.original
        return False
