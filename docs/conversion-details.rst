:orphan:

Conversion functions in detail
==============================

This page spells out inputs, outputs and error cases of the conversion functions
that start from names, hexadecimal values, integer triplets and percentage
triplets. Examples use the top-level package.

::

    >>> import webcolors
    >>> webcolors.name_to_hex('Navy')
    '#000080'


From color names
----------------

``name_to_hex`` returns the normalized hexadecimal value for a color name, as ``#`` followed by six lowercase digits. The name is lowercased before the lookup, but whitespace is not removed, so ``'navy '`` is not found. The ``spec`` argument defaults to the string ``css4`` and may be any of ``html4``, ``css2``, ``css21``, ``css3`` or ``css4``. A name missing from the chosen table raises ValueError saying the name is not defined as a named color in that spec; an unsupported spec raises ValueError listing the supported ones. The ``css4`` table holds the same names as ``css3``, so ``rebeccapurple`` is not found.

::

    >>> webcolors.name_to_hex('goldenrod', spec='html4')
    Traceback (most recent call last):
        ...
    ValueError: "goldenrod" is not defined as a named color in html4

``name_to_rgb_percent`` converts a color name to a ``PercentRGB`` of three strings. It first resolves the name to integers exactly as ``name_to_rgb`` does, with the same lowercasing and the same ``spec`` handling and default, then writes each channel as a percentage. The channels 255, 128, 64, 32, 16 and 0 become ``100%``, ``50%``, ``25%``, ``12.5%``, ``6.25%`` and ``0%``. Every other channel becomes ``channel / 255 * 100`` with exactly two decimals followed by ``%``, so 51 gives ``20.00%``. Unknown names and unsupported specs raise ValueError.

::

    >>> webcolors.name_to_rgb_percent('navy')
    PercentRGB(red='0%', green='0%', blue='50%')


From hexadecimal values
-----------------------

``hex_to_rgb`` converts a hexadecimal color string to an ``IntegerRGB`` holding red, green and blue integers from 0 to 255. The string must be ``#`` followed by three or six hexadecimal digits in either case; a three-digit value is expanded by doubling each digit, so ``#09c`` means ``#0099cc``. A string that does not match, such as one with a missing ``#`` or a leading space, raises ValueError saying the value is not a valid hexadecimal color value. The value is first normalized with ``normalize_hex`` and the resulting 24-bit number is then split into three bytes.

::

    >>> webcolors.hex_to_rgb('#09C')
    IntegerRGB(red=0, green=153, blue=204)
    >>> webcolors.hex_to_rgb('09c')
    Traceback (most recent call last):
        ...
    ValueError: "09c" is not a valid hexadecimal color value.

``hex_to_rgb_percent`` converts a hexadecimal color string to a ``PercentRGB`` of three percentage strings. The input rules are those of ``hex_to_rgb``: ``#`` followed by three or six hexadecimal digits in either case, with ValueError for a string that does not match. The integer channels are then written as percentages: 255 gives ``100%``, 128 gives ``50%``, 64 gives ``25%``, 32 gives ``12.5%``, 16 gives ``6.25%``, 0 gives ``0%``, and every other channel gives two decimals followed by ``%``.

::

    >>> webcolors.hex_to_rgb_percent('#fff')
    PercentRGB(red='100%', green='100%', blue='100%')


From integer triplets
---------------------

``rgb_to_name`` returns the color name for an integer triplet, or raises ValueError when the color has no name in the chosen ``spec`` (default ``css4``). The triplet is first clipped channel by channel into 0 to 255, so ``(300, 300, 300)`` is looked up as white; it is then converted to a normalized hex value and handed to ``hex_to_name``. Colors with two CSS3 spellings come back with the ``gray`` spelling. The error message quotes the clipped hex value, such as ``#010203``, not the triplet. With the default ``css4`` table, ``(102, 51, 153)`` is named ``rebeccapurple``.

::

    >>> webcolors.rgb_to_name((300, 300, 300))
    'white'
    >>> webcolors.rgb_to_name((1, 2, 3))
    Traceback (most recent call last):
        ...
    ValueError: "#010203" has no defined color name in css4.

``rgb_to_hex`` converts an integer triplet to a normalized hexadecimal string: ``#`` followed by two lowercase digits per channel in red, green, blue order, always seven characters long. Each channel is clipped to 0 through 255 before formatting, so negative values become 0 and values above 255 become 255; no error is raised for out-of-range integers. The triplet may be a plain tuple or an ``IntegerRGB``. It is the step that ``rgb_to_name`` performs before looking up a name.

::

    >>> webcolors.rgb_to_hex((-5, 300, 16))
    '#00ff10'


From percentage triplets
------------------------

``rgb_percent_to_name`` returns the color name for a percentage triplet. The steps are: clip each percentage into 0% to 100%, convert each to an integer with ``round(p / 100 * 255)``, then look the color up as ``rgb_to_name`` does. The ``spec`` argument defaults to ``css4``. ValueError is raised when the resulting color has no name in the spec, in which case the message quotes the hex value, or when a component cannot be read as a number. Colors with two CSS3 spellings return the ``gray`` spelling. For example ``0%, 0%, 50%`` is ``navy`` because 50% rounds to 128.

::

    >>> webcolors.rgb_percent_to_name(('0%', '0%', '50%'))
    'navy'

``rgb_percent_to_hex`` converts a percentage triplet to a normalized hexadecimal string. Each component is clipped into 0% to 100%, scaled with ``round(p / 100 * 255)`` and written as two lowercase hex digits, so ``120%`` is treated as 100% and ``-5%`` as 0%. A value of 50% gives channel 128, hex ``80``, because 127.5 rounds to the even neighbor 128. The components are strings; a component that is not numeric raises ValueError. The result always has seven characters.

::

    >>> webcolors.rgb_percent_to_hex(('120%', '-5%', '50%'))
    '#ff0080'
