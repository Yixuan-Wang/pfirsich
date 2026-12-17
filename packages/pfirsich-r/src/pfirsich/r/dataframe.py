# ty: ignore[unused-ignore-comment]
"""Dataframe helpers for R functions that exchange Arrow tables."""

from __future__ import annotations

import functools
import importlib.resources
from abc import abstractmethod
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Self

from apfel import Lazy
from apfel.core.dispatch import ABCDispatch, impl
from pfirsich.r.utils import decorate_r_args, decorate_r_return, eval_r, load_stub

if TYPE_CHECKING:
    import pyarrow as pa
    import rpy2.robjects.functions
    from rpy2.robjects import Environment
    from ty_extensions import Intersection


class IntoRTable(ABCDispatch):
    """A type that can be converted into an R table or dataframe."""

    @abstractmethod
    def into_r_table(self) -> Environment:
        """Convert this object into an R compatible table or dataframe."""
        ...


class FromRTable(ABCDispatch):
    """A type that can be constructed from an R table or dataframe."""

    @classmethod
    @abstractmethod
    def from_r_table(cls, table: Environment) -> Self:
        """Convert an R table or dataframe into an instance of this type."""
        ...


try:
    import pyarrow as pa  # noqa: PLC0415
    from rpy2_arrow.arrow import pyarrow_table_to_r_table, rarrow_to_py_table  # noqa: PLC0415
except ImportError:
    pass
else:

    @impl(IntoRTable)
    class _(pa.Table):
        def into_r_table(self) -> Environment:
            return pyarrow_table_to_r_table(self)

    @impl(FromRTable)
    class _(pa.Table):
        @classmethod
        def from_r_table(cls, table: Environment) -> pa.Table:
            return rarrow_to_py_table(table)


try:
    import polars as pl  # ty: ignore[unresolved-import]
    import rpy2_arrow.polars as rpy2polars
    from rpy2_arrow.arrow import pyarrow_table_to_r_table, rarrow_to_py_table
except ImportError:
    pass
else:

    @impl(IntoRTable)
    class _(pl.DataFrame):
        def into_r_table(self) -> Environment:
            return rpy2polars.pypolars_to_rarrow_dataframe(self)

    @impl(FromRTable)
    class _(pl.DataFrame):
        @classmethod
        def from_r_table(cls, table: Environment) -> pl.DataFrame:
            return rpy2polars.rarrow_to_pypolars_dataframe(table)


try:
    import pandas as pd  # ty: ignore[unresolved-import]
    import pyarrow as pa  # ty: ignore[unresolved-import]
    from rpy2_arrow.arrow import pyarrow_table_to_r_table, rarrow_to_py_table
except ImportError:
    pass
else:

    @impl(IntoRTable)
    class _(pd.DataFrame):
        def into_r_table(self) -> Environment:
            return pyarrow_table_to_r_table(pa.Table.from_pandas(self))

    @impl(FromRTable)
    class _(pd.DataFrame):
        @classmethod
        def from_r_table(cls, table: Environment) -> pd.DataFrame:
            return rarrow_to_py_table(table).to_pandas()

@Lazy
def coerce_table() -> 'rpy2.robjects.functions.Function':
    """Pure R coercer mapping a single value into an `arrow::Table`.

    Accepted inputs and their handling:
    | Type | Handling |
    | --: | :-- |
    | `arrow::Table` | no-op |
    | `arrow::RecordBatch` | promoted to `arrow::Table` with `arrow::as_arrow_table` |
    | `arrow_dplyr_query` | materialized with `dplyr::compute` (stays in arrow) |
    | `tbl_lazy` | any dbplyr / duckdb lazy query; collected to a tibble, then to a Table |
    | `data.frame` | built into a Table via `arrow::arrow_table` |
    | `tibble` | built into a Table via `arrow::arrow_table` |
    | *otherwise* | Raises an R error |
    """
    return load_stub('coerce_table.R')

def decorator_r_coerce_table() -> 'rpy2.robjects.functions.Function':
    """R-side decorator that coerces a function's return value into an `arrow::Table`."""
    return decorate_r_return()(coerce_table())


@Lazy
def table_to_data_frame() -> 'rpy2.robjects.functions.Function':
    """Pure R coercer converting an `arrow::Table` into a `data.frame`, passing other values through."""
    return load_stub('as_data_frame.R')


def decorator_r_as_data_frame() -> 'rpy2.robjects.functions.Function':
    """R-side decorator that converts `arrow::Table` arguments into `data.frame`s."""
    return decorate_r_args()(table_to_data_frame())


def decorator_py_into_table(func: Callable[..., Any]) -> Callable[..., Any]:
    """Python-side decorator that coerces dataframe-like inputs of an R function into Arrow tables.

    Feeds dataframe-like arguments to the R function as Arrow tables and returns
    the R function's result unchanged (no conversion back to a Python dataframe).
    """

    @functools.wraps(func)
    def _(*args, **kwargs):
        return func(
            *(IntoRTable.into_r_table(arg) if isinstance(arg, IntoRTable) else arg for arg in args),
            **{key: (IntoRTable.into_r_table(value) if isinstance(value, IntoRTable) else value) for key, value in kwargs.items()},
        )

    return _


def decorator_py_coerce_table(func: Callable[..., Any]) -> Callable[..., Any]:
    """Python-side decorator that coerces the dataframe-like inputs and outputs of an R function into Arrow tables.

    Feeds dataframe-like arguments to the R function as Arrow tables and
    coerces the Arrow result (guaranteed a `Table` by the R-side wrapper) back
    into the same dataframe type as the first dataframe-like argument.
    """

    @functools.wraps(func)
    def _(*args, **kwargs):
        like = next(
            (arg for arg in (*args, *kwargs.values()) if isinstance(arg, FromRTable)),
            None,
        )
        ret = func(
            *(IntoRTable.into_r_table(arg) if isinstance(arg, IntoRTable) else arg for arg in args),
            **{key: (IntoRTable.into_r_table(value) if isinstance(value, IntoRTable) else value) for key, value in kwargs.items()},
        )

        if like is not None:
            return FromRTable.dispatch(type(like)).from_r_table(ret)
        else:
            from rpy2_arrow.arrow import rarrow_to_py_table  # noqa: PLC0415

            return rarrow_to_py_table(ret)

    return _


__all__ = [
    'IntoRTable',
    'FromRTable',
    'coerce_table',
    'table_to_data_frame',
    'decorator_r_coerce_table',
    'decorator_r_as_data_frame',
    'decorator_py_into_table',
    'decorator_py_coerce_table',
]
