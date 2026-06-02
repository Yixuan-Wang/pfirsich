"""Utility functions for Python-R interop."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from rpy2.robjects import Environment, R


def eval_r(r: R, script: str, *, environment: Environment) -> Any:
    """Evaluate an R script and return the result.

    Args:
        r: The rpy2 R singleton to use for evaluation.
        script: The R script to evaluate.
        environment: R environment in which to evaluate the script.
    """
    try:
        logging.debug('Parse R script.', extra={'script': script, 'environment': environment})
        _script_parsed = r.parse(text=script)  # ty: ignore[call-non-callable]
    except Exception as e:
        raise SyntaxError(f'Failed to parse R script.') from e

    try:
        logging.debug('Evaluate R script.', extra={'script': script, 'environment': environment})
        return r.eval(_script_parsed, envir=environment)  # ty: ignore[call-non-callable]
    except Exception as e:
        raise RuntimeError(f'Failed to evaluate R script.') from e
