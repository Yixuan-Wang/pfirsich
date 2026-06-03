from typing import Any, TypeVar, reveal_type

import pytest

from pfirsich.r import RFunction

T = TypeVar('T')


def cast_like(x: Any, like: T) -> T:
    return x

def test_func():
    np = cast_like(pytest.importorskip('numpy'), __import__('numpy'))
    paired_ttest = RFunction("""
    entry <- function(before, after) {
        t.test(before, after, paired = TRUE)$p.value
    }
    """)

    before = np.array([120.0, 135.0, 122.0])
    after = np.array([115.0, 128.0, 119.0])
    result = paired_ttest(before, after)

    assert result.item() < 0.05

def test_transform_polars_df():
    pl = cast_like(pytest.importorskip('polars'), __import__('polars'))

    f = RFunction.def_transform_df(r"""function(df, x) { df |> dplyr::mutate(value = value + x) }""")
    df = pl.DataFrame({'value': [1, 2, 3]})

    result = f(df=df, x=10)
    assert isinstance(result, pl.DataFrame)
    assert result['value'].to_list() == [11, 12, 13]

def test_compute_polars_df_paired_ttest():
    pl = cast_like(pytest.importorskip('polars'), __import__('polars'))

    f = RFunction.def_compute_df(r"""
        entry <- function(df) {
            with(dplyr::collect(df), t.test(before, after, paired = TRUE))$p.value
        }
    """)
    df = pl.DataFrame({'before': [120.0, 135.0, 122.0], 'after': [115.0, 128.0, 119.0]})

    result = f(df).item()
    assert result < 0.05
