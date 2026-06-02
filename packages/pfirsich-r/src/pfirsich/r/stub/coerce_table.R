function(func) {
    function(...) {
        ret <- func(...)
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
                paste0("The function must return a data.frame-like object; got: %s"),
                paste(class(ret), collapse = "/")
            ))
        }
    }
}
