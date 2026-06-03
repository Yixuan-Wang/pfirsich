# Generic decorator factory: given a `coerce` function that maps a single value,
# return a decorator that applies `coerce` to a function's return value.
function(coerce) {
  function(func) {
    function(...) coerce(func(...))
  }
}
