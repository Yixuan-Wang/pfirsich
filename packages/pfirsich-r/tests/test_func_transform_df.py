from typing import Any, TypeVar, reveal_type

import pytest

from pfirsich.r import RFunction

T = TypeVar('T')


def cast_like(x: Any, like: T) -> T:
    return x


def test_transform_polars_df():
    pl = cast_like(pytest.importorskip('polars'), __import__('polars'))

    f = RFunction.def_transform_df(r"""function(df, x) { df |> dplyr::mutate(value = value + x) }""")
    df = pl.DataFrame({'value': [1, 2, 3]})

    result = f(df=df, x=10)
    assert isinstance(result, pl.DataFrame)
    assert result['value'].to_list() == [11, 12, 13]
