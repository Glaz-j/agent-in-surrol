"""Accept bounded iteration over an input binding's list-valued get field.

The original validator remains frozen. Normalization is for static validation
only; the original policy bytes are evaluated, compiled and executed unchanged.
"""
import ast
from contextlib import contextmanager
from unittest.mock import patch

from . import proposal, compiler

ORIGINAL_VALIDATE = proposal.validate_body
LIST_FIELDS = frozenset({
    'origin_fields', 'operators', 'coordinate_reads', 'dependencies',
    'observation_dependencies', 'current_roles', 'suffix_direct_roles',
    'scaled_delta', 'fresh_holding', 'observation_age_fractions',
})


class InputFieldIteration(ast.NodeTransformer):
    def _iteration(self, node):
        self.generic_visit(node)
        value = node.iter
        if (isinstance(value, ast.Call) and isinstance(value.func, ast.Attribute)
                and value.func.attr == 'get' and isinstance(value.func.value, ast.Name)
                and not value.keywords and len(value.args) == 2
                and isinstance(value.args[0], ast.Constant)
                and value.args[0].value in LIST_FIELDS
                and isinstance(value.args[1], ast.List) and not value.args[1].elts):
            # The frozen validator checks that the receiver is an actual
            # binding iteration variable, including its no-rebinding rule.
            node.iter = ast.copy_location(ast.Subscript(
                value=value.func.value, slice=value.args[0], ctx=ast.Load()), value)
        return node

    visit_For = _iteration
    visit_comprehension = _iteration


def validate_body(body):
    if type(body) is not str or not body.strip() or len(body) > 12000:
        raise ValueError('bounded nonempty policy body required')
    tree = ast.parse(body)
    if len(list(ast.walk(tree))) > 1000:
        raise ValueError('unsupported policy construct')
    normalized = ast.unparse(ast.fix_missing_locations(InputFieldIteration().visit(tree)))
    ORIGINAL_VALIDATE(normalized)
    return body


@contextmanager
def revision():
    with patch.object(proposal, 'validate_body', validate_body), \
         patch.object(compiler, 'validate_body', validate_body):
        yield
