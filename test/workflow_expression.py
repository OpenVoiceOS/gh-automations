"""Evaluate the `if` of a workflow job as GitHub does for the values it reads:
a missing property is null, and null equals no text."""

import re


def lookup(context, path):
    for key in path.split("."):
        context = (context or {}).get(key)
    return context


def evaluate(expression, context):
    """`context["cancelled"]` is the answer of cancelled(). always() is true."""
    expression = re.sub(r"^\$\{\{(.*)\}\}$", r"\1", expression.strip())
    expression = expression.replace("cancelled()", "cancelled").replace("always()", "true")
    tokens = re.findall(r"'[^']*'|&&|\|\||==|!=|[!()]|[\w.]+", expression)
    assert "".join(tokens) == re.sub(r"\s+", "", expression), "a part of the expression was not read"
    python = {"&&": "and", "||": "or", "!": "not", "true": "True", "==": "==", "!=": "!=", "(": "(", ")": ")"}
    return bool(eval(" ".join(  # the text comes from this repository
        python.get(t) or (t if t.startswith("'") else f"lookup(context, {t!r})") for t in tokens),
        {"lookup": lookup, "context": context}))
