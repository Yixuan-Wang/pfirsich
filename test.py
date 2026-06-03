# %%
from rpy2.robjects import numpy2ri, default_converter
import numpy as np
from pfirsich.r import RFunction

# %%
a = np.arange(24).reshape(2, 3, 4)
f = RFunction(r'function(x) { x + 5 }', converter=default_converter + numpy2ri.converter)
f(a)

# %%