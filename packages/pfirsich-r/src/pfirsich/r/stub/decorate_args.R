# Generic decorator factory: given a `coerce` function that maps a single argument,
# return a decorator that applies `coerce` to every argument of a function.
function(coerce) {
  function(func) {
    function(...) do.call(func, lapply(list(...), coerce))
  }
}
