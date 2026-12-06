:orphan:

Internal helpers of the accessibility module
============================================

The helpers described here sit underneath the public contrast and color-parsing
functions. They are not exported from the top-level package; they are reached
through the full path ``webcolors._accessibility``.

::

    >>> import webcolors
    >>> webcolors.contrast_ratio('black', 'white')
    21.0


Channel linearization
---------------------

``_linearize_channel`` converts one 8-bit sRGB channel value into its linear-light value, the quantity that ``relative_luminance`` weights and sums. With ``c = value / 255`` it returns ``c / 12.92`` when ``c`` is at most 0.03928, and ``((c + 0.055) / 1.055) ** 2.4`` otherwise. For integer input this means that 0 through 10 use the first formula and 11 through 255 use the second. The result is a float and is not rounded; rounding happens later, on the luminance. The function performs no validation, so callers pass channels that the color parser has already limited to 0 through 255.

::

    >>> webcolors._accessibility._linearize_channel(0)
    0.0


Truncating ratios
-----------------

``_truncate_ratio`` cuts a contrast ratio down to two decimal places without ever rounding upward. It computes ``floor(value * 100 + 1e-9) / 100`` and returns a float. The 1e-9 term absorbs floating-point error, so a mathematically exact value such as 21.0 stays 21.0 instead of dropping by one hundredth, while 4.499 becomes 4.49. The rule is applied when ``contrast_ratio`` produces its result and again when a ratio is formatted for display, which is why both report the same figure for the same number.

::

    >>> webcolors._accessibility._truncate_ratio(4.499)
    4.49
    >>> webcolors._accessibility._truncate_ratio(21.0)
    21.0


Numeric argument checks
-----------------------

``_check_number`` validates a numeric argument and returns it as a float. The value must be an ``int`` or a ``float`` and must not be a ``bool``; anything else raises ValueError saying that the named argument must be a real number. NaN, and any value outside the inclusive range from ``low`` to ``high`` (infinities included), raises ValueError saying that the argument must be between the two bounds inclusive. The ``name`` argument only supplies the label used in these messages. The public ``contrast_level`` function calls it with the bounds 1.0 and 21.0 for the ratio.

::

    >>> webcolors._accessibility._check_number(5, 'ratio', 1.0, 21.0)
    5.0
    >>> webcolors._accessibility._check_number(22, 'ratio', 1.0, 21.0)
    Traceback (most recent call last):
        ...
    ValueError: ratio must be between 1.0 and 21.0 inclusive; got 22.


Parsing triplets
----------------

``_parse_sequence`` turns a list or tuple of three components into an ``IntegerRGB``; ``parse_color`` calls it for every list or tuple. The sequence must have exactly three items, otherwise ValueError reports how many were found. Three strings are read as percentages: each must be digits with an optional point and more digits, followed by ``%``, with no sign or whitespace, and its value must not exceed 100. They are converted with ``round(p / 100 * 255)``. Three integers, none of them a ``bool``, must each lie from 0 to 255. Any other mixture, including floats, raises ValueError. Out-of-range values are rejected, never clipped.

::

    >>> webcolors._accessibility._parse_sequence((10, 20, 30))
    IntegerRGB(red=10, green=20, blue=30)
    >>> webcolors._accessibility._parse_sequence(('50%', '100%', '0%'))
    IntegerRGB(red=128, green=255, blue=0)
    >>> webcolors._accessibility._parse_sequence((1, 2))
    Traceback (most recent call last):
        ...
    ValueError: A color triplet must contain exactly 3 components; got 2.
