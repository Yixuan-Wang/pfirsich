# ty: ignore[unused-ignore-comment]

from collections.abc import Callable
from typing import Any, overload

from rpy2.robjects import Environment, R, Sexp
from rpy2.robjects.conversion import Converter
from rpy2.robjects.functions import Function, SignatureTranslatedFunction

class RScript:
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
    ): ...
    def __getitem__(self, key: str) -> Sexp: ...

class RFunction[**P, R](RScript):
    __slots__ = ('entrypoint', 'function', 'converter')

    entrypoint: str | None
    function: SignatureTranslatedFunction
    converter: Converter | None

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
    ): ...
    def __call__(self, *args: P.args, **kwargs: P.kwargs) -> R: ...
    def call(self, *args: P.args, **kwargs: P.kwargs) -> R: ...
    @classmethod
    def def_transform_df(
        cls,
        arg: str,
        /,
        *,
        converter: Converter | None = None,
        entrypoint: str = 'entry',
        environment: Environment | None = None,
    ) -> RFunctionTransformDf: ...
    @classmethod
    def def_compute_df(
        cls,
        arg: str,
        /,
        *,
        converter: Converter | None = None,
        entrypoint: str = 'entry',
        environment: Environment | None = None,
        as_data_frame: bool = True,
    ) -> RFunctionComputeDf: ...

try:
    import pandas as pd  # ty: ignore[unresolved-import]
    import polars as pl  # ty: ignore[unresolved-import]
    import pyarrow as pa  # ty: ignore[unresolved-import]
except ImportError:
    pass

class RFunctionTransformDf(RFunction[Any, Any]):
    @overload
    def __call__(self, df: pl.DataFrame) -> pl.DataFrame: ...
    @overload
    def __call__(self, *dfs: tuple[pl.DataFrame, ...], **kwargs: Any) -> pl.DataFrame: ...
    @overload
    def __call__[**P](self, df: pl.DataFrame, *args: P.args, **kwargs: P.kwargs) -> pl.DataFrame: ...
    @overload
    def __call__(self, df: pd.DataFrame) -> pd.DataFrame: ...
    @overload
    def __call__(self, *dfs: tuple[pd.DataFrame, ...], **kwargs: Any) -> pd.DataFrame: ...
    @overload
    def __call__[**P](self, df: pd.DataFrame, *args: P.args, **kwargs: P.kwargs) -> pd.DataFrame: ...
    @overload
    def __call__[T](self, df: T) -> T: ...
    @overload
    def __call__[T, **P](self, df: T, *args: P.args, **kwargs: P.kwargs) -> T: ...
    @overload
    def __call__(self, *args: Any, **kwargs: Any) -> pa.Table: ...

class RFunctionComputeDf(RFunction[Any, Any]):
    def __call__(self, *args: Any, **kwargs: Any) -> Any: ...
