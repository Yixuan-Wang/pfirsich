# Convert an `arrow::Table` into a `data.frame`, leaving all other values unchanged.
function(arg) {
  if (inherits(arg, "Table")) {
    as.data.frame(arg)
  } else {
    arg
  }
}
