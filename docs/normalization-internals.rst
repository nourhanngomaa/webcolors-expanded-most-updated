:orphan:

Internal normalization helpers
==============================

The helpers below do the per-component work behind the public normalization and
percentage conversion functions. They are reached through the full path
``webcolors._normalization``.

::

    >>> import webcolors
    >>> webcolors.normalize_integer_triplet((270, -20, 5))
    IntegerRGB(red=255, green=0, blue=5)


Clipping one integer
--------------------

``_normalize_integer_rgb`` clips a single integer channel into the range 0 to 255 inclusive. A value below 0 returns 0, a value above 255 returns 255, and any other value is returned unchanged, so no conversion or rounding takes place. The integer ``-0`` is simply 0. It is applied to each member of a triplet by ``normalize_integer_triplet``, and it never raises an exception for numbers; a non-number fails in the comparison with a TypeError.

::

    >>> webcolors._normalization._normalize_integer_rgb(300)
    255
    >>> webcolors._normalization._normalize_integer_rgb(-4)
    0
    >>> webcolors._normalization._normalize_integer_rgb(77)
    77


Clipping one percentage
-----------------------

``_normalize_percent_rgb`` clips a single percentage string into 0% to 100%. The text before the first ``%`` is read as a number: a float when it contains a point, otherwise an integer. A number below 0 returns ``0%`` and a number above 100 returns ``100%``; otherwise the number is written back with ``%``, so trailing zeros after a decimal point are dropped (``12.50%`` becomes ``12.5%``) while ``50.0%`` stays ``50.0%``. A missing ``%`` is tolerated. ``-0%`` becomes ``0%``, but ``-0.0%`` is not below zero and is returned as ``-0.0%``. Text that is not a number raises ValueError. It is applied to each member of a triplet by ``normalize_percent_triplet``.

::

    >>> webcolors._normalization._normalize_percent_rgb('500%')
    '100%'
    >>> webcolors._normalization._normalize_percent_rgb('-10%')
    '0%'
    >>> webcolors._normalization._normalize_percent_rgb('12.50%')
    '12.5%'


Percentage to integer
---------------------

``_percent_to_integer`` converts one percentage string to an integer. The text before the first ``%`` is read as a float, divided by 100, multiplied by 255, rounded with Python's :func:`round` (halves go to the even neighbor) and returned as an ``int``. So ``50%`` gives 128 because 127.5 rounds to 128, and ``12.5%`` gives 32. The function does not clip: ``200%`` gives 510, so callers such as ``rgb_percent_to_rgb`` normalize the triplet first. Text that is not a number raises ValueError.

::

    >>> webcolors._normalization._percent_to_integer('50%')
    128
    >>> webcolors._normalization._percent_to_integer('12.5%')
    32
    >>> webcolors._normalization._percent_to_integer('200%')
    510
