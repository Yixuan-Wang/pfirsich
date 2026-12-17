"""A package for structural high-level R interop within Python."""

from __future__ import annotations

import textwrap
from abc import abstractmethod
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Self

from pfirsich.r.utils import eval_r

if TYPE_CHECKING:
    from rpy2.robjects import Environment, R, Sexp
    from rpy2.robjects.conversion import Converter
    from rpy2.robjects.functions import Function, SignatureTranslatedFunction


class RScript:
    """An R script that can be executed from Python."""

    __slots__ = ('environment', 'script', 'eval_result')

    environment: Environment
    script: str
    eval_result: Sexp

    def __init__(
        self,
        script: str,
        /,
        *,
        environment: Environment | None = None,
    ):
        """Parse and evaluate the given R script."""
        self.script = script

        try:
            from rpy2.robjects import Environment, r

            self.environment = environment if environment is not None else Environment()
        except ImportError:
            raise
        except Exception as e:
            raise RuntimeError(f'Failed to initialize R.') from e

        self.eval_result = eval_r(r, script, environment=self.environment)

    def __str__(self) -> str:
        return self.script

    def __repr__(self) -> str:
        script = textwrap.shorten(self.script, width=80, placeholder='...')
        return f'RScript({script!r})'

    def __getitem__(self, key: str):
        """Get an item from the R environment."""
        return self.environment[key]


class RFunction(RScript):
    """Define an R function that can be called from Python."""

    __slots__ = ('entrypoint', 'function', 'converter')

    entrypoint: str | None
    function: SignatureTranslatedFunction
    converter: Converter

    def __init__(
        self,
        script: str,
        /,
        *,
        converter: Converter | None = None,
        decorator: Callable[[Any], Any] | None = None,
        decorator_r: str | Function | None = None,
        entrypoint: str = 'entry',
        environment: Environment | None = None,
    ):
        """Parse and evaluate an R function.

        Args:
            script: The R script to evaluate. Can evaluate to the function itself or to a namespace containing the function.
            converter: An rpy2 converter for auto-converting arguments and return values
                at FFI boundaries.
            decorator: A Python decorator applied to the function on the Python side.
            decorator_r: An R function (or R source string evaluating to one) applied to
                the function on the R side.
            entrypoint: Name of the R function to extract from the environment after
                evaluation, if the script does not evaluate to a function. Defaults to 'entry'.
            environment: R environment in which to evaluate the script; a new one is created if
                not provided.
        """
        super().__init__(script, environment=environment)

        has_entrypoint = entrypoint in self.environment
        from rpy2.robjects import Function

        if not has_entrypoint and not isinstance(self.eval_result, Function):
            raise ValueError(f'R script did not evaluate to a function, and entrypoint "{entrypoint}" not found in environment.')

        self.entrypoint = entrypoint if has_entrypoint else None

        if decorator_r is not None:
            from rpy2.rinterface import SexpClosure

            if not isinstance(decorator_r, SexpClosure):
                from rpy2.robjects import r

                decorator_r = eval_r(r, decorator_r, environment=self.environment)

            if not isinstance(decorator_r, SexpClosure):
                raise TypeError(f'`decorator_r` must be R source evaluating to a function, or an R function object; got: {type(decorator_r)}')

            if self.entrypoint is None:
                self.eval_result = decorator_r(self.eval_result)
            else:
                self.environment[entrypoint] = decorator_r(self.environment[entrypoint])

        self.function = self.environment[entrypoint] if self.entrypoint is not None else self.eval_result  # ty: ignore[invalid-assignment]
        if decorator is not None:
            self.function = decorator(self.function)

        if converter is None:
            from rpy2.robjects import default_converter, numpy2ri
            self.converter = default_converter + numpy2ri.converter
        else:
            self.converter = converter

    def __call__(self, *args, **kwargs):
        """Call the R function."""
        with self.converter.context():
            return self.function(*args, **kwargs)

    def call(self, *args, **kwargs):
        """Call the R function."""
        return self.__call__(*args, **kwargs)

    @classmethod
    def def_transform_df(
        cls,
        arg: str,
        /,
        *,
        converter: Converter | None = None,
        entrypoint: str = 'entry',
        environment: Environment | None = None,
    ):
        """Define an R function that transforms dataframes and returns the same type.

        The R `entry` function receives each dataframe-like Python argument as an
        `arrow::Table`. Non-dataframe arguments are passed through rpy2's normal
        conversion path. It may return an `arrow::Table`/`RecordBatch`, an Arrow or
        dbplyr/dplyr lazy query, or a `data.frame`/tibble; all are accepted and
        converted to the type of the first dataframe-like input argument.

        Args:
            arg: R source defining `function(...) { ... }`.
            converter: An rpy2 Converter for auto-converting arguments at FFI boundaries.
            entrypoint: Name of the R function to extract from the evaluated source. Defaults to `'entry'`.
            environment: R environment in which to evaluate the source; a new isolated
                environment is created when omitted.

        Returns:
            A callable R function. Calling it with PyArrow, Polars, or pandas table
            arguments returns the transformed table in the same type as the first
            table argument.

        Example:
            >>> transform = def_r_transform_table('''
            ...   entry <- function(df) {
            ...     df |> dplyr::filter(score > 0.5)
            ...   }
            ... ''')
            >>> df = pl.DataFrame({"score": [0.3, 0.7, 0.9]})
            >>> transform(df)
            shape: (2, 1)
            ┌───────┐
            │ score │
            │ ---   │
            │ f64   │
            ╞═══════╡
            │ 0.7   │
            │ 0.9   │
            └───────┘
        """
        from pfirsich.r.dataframe import decorator_py_coerce_table, decorator_r_coerce_table

        return cls(
            arg,
            converter=converter,
            decorator_r=decorator_r_coerce_table(),
            decorator=decorator_py_coerce_table,
            entrypoint=entrypoint,
            environment=environment,
        )

    @classmethod
    def def_compute_df(
        cls,
        arg: str,
        /,
        *,
        converter: 'Converter | None' = None,
        entrypoint: str = 'entry',
        environment: 'Environment | None' = None,
        as_data_frame: bool = True,
    ):
        """Define an R function that consumes dataframes and returns the raw R object.

        Dataframe-like Python arguments are transferred via Arrow and passed to the
        R `entry` function as R `data.frame`s (or raw `arrow::Table`s when
        `as_data_frame=False`). Return value from R will be exposed in Python.

        Args:
            arg: R source defining `function(...) { ... }`.
            converter: An rpy2 Converter for auto-converting arguments at FFI boundaries.
            entrypoint: Name of the R function to extract from the evaluated source. Defaults to `'entry'`.
            environment: R environment in which to evaluate the source; a new isolated
                environment is created when omitted.
            as_data_frame: If `True` (default), convert incoming `arrow::Table` arguments
                to R `data.frame`s via `as.data.frame()` before invoking the R function,
                so base R and statistical modeling functions (`t.test`, `lm`, etc.) work
                directly. Set to `False` to receive `arrow::Table`s directly (useful for
                large or string-heavy tables you want to filter/select in Arrow first).

        Returns:
            A callable R function. Calling it with PyArrow, Polars, or pandas table
            arguments converts them to `data.frame` (or `arrow::Table` if
            `as_data_frame=False`) on the way in, and returns the raw R object on
            the way out.

        Example:
            >>> paired_ttest = RFunction.def_compute_df('''
            ...   entry <- function(df) {
            ...     with(df, t.test(before, after, paired = TRUE))$p.value
            ...   }
            ... ''')
            >>> df = pl.DataFrame({"before": [120.0, 135.0, 122.0], "after": [115.0, 128.0, 119.0]})
            >>> result = paired_ttest(df)
            >>> result.item()
            0.04...
        """
        from pfirsich.r.dataframe import decorator_py_into_table, decorator_r_as_data_frame

        return cls(
            arg,
            converter=converter,
            decorator_r=decorator_r_as_data_frame() if as_data_frame else None,
            decorator=decorator_py_into_table,
            entrypoint=entrypoint,
            environment=environment,
        )

__all__ = ['RScript', 'RFunction']
