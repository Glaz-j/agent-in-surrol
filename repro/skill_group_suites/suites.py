"""Keep required suites after dead-branch removal, retaining test side effects."""
import ast


def preserve_suites(tree):
    # The input is an AST transformed from valid source. Removing a dead nested
    # branch can empty a required body. Preserve the enclosing test/iteration:
    # it may query state, mutate memory, raise, or evaluate a loop iterator.
    required = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.With, ast.AsyncWith,
                ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef,
                ast.Try, ast.ExceptHandler)
    if hasattr(ast, 'TryStar'):
        required += (ast.TryStar,)
    for node in ast.walk(tree):
        if isinstance(node, required) and not node.body:
            node.body = [ast.copy_location(ast.Pass(), node)]
    return tree
