# Coerce an R data.frame-like value into an `arrow::Table`.
#
# Accepted inputs and their handling:
# | Type                | Handling                                            |
# | ------------------- | --------------------------------------------------- |
# | `arrow::Table`      | no-op                                               |
# | `arrow::RecordBatch`| promoted with `arrow::as_arrow_table`               |
# | `arrow_dplyr_query` | materialized with `dplyr::compute` (stays in arrow) |
# | `tbl_lazy`          | collected to a tibble, then to a Table              |
# | `data.frame`        | built into a Table via `arrow::arrow_table`         |
# | `tibble`            | built into a Table via `arrow::arrow_table`         |
# | *otherwise*         | raises an R error                                   |
function(ret) {
  if (inherits(ret, "Table")) {
    ret
  } else if (inherits(ret, "RecordBatch")) {
    arrow::as_arrow_table(ret)
  } else if (inherits(ret, "arrow_dplyr_query")) {
    dplyr::compute(ret)
  } else if (inherits(ret, "tbl_lazy")) {
    arrow::as_arrow_table(dplyr::collect(ret))
  } else if (inherits(ret, "data.frame")) {
    arrow::arrow_table(ret)
  } else {
    stop(sprintf(
      "The function must return a data.frame-like object; got: %s",
      paste(class(ret), collapse = "/")
    ))
  }
}
