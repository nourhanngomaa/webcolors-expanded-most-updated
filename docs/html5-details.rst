:orphan:

HTML5 color algorithms in detail
================================

Three functions translate the HTML5 color algorithms. The parsing functions
return an ``HTML5SimpleColor``; the serializer returns a string.

::

    >>> import webcolors
    >>> webcolors.html5_parse_simple_color('#0a0B0c')
    HTML5SimpleColor(red=10, green=11, blue=12)


Strict parsing
--------------

``html5_parse_simple_color`` parses a valid simple color string into an ``HTML5SimpleColor``. The input must be a ``str`` of exactly seven characters whose first character is ``#`` and whose last six are ASCII hexadecimal digits in either case. The checks run in that order (type and length, then the ``#``, then the digits), and each failure raises ValueError with its own message. There is no trimming, no three-digit shorthand and no color-name lookup. The three pairs of digits are read as hexadecimal numbers. This is the strict counterpart of ``html5_parse_legacy_color``.

::

    >>> webcolors.html5_parse_simple_color('#fff')
    Traceback (most recent call last):
        ...
    ValueError: An HTML5 simple color must be a Unicode string seven characters long.


Serialization
-------------

``html5_serialize_simple_color`` turns a triplet of three integers into a valid lowercase simple color: ``#`` followed by two lowercase hexadecimal digits for red, green and blue in that order, zero-padded. A plain tuple, an ``IntegerRGB`` or an ``HTML5SimpleColor`` can be passed. The function does not clip or validate the numbers, so a value outside 0 to 255 is formatted as it stands and the result is not a valid simple color (for example 256 is written as ``100``). For channels within range the output is accepted again by ``html5_parse_simple_color``.

::

    >>> webcolors.html5_serialize_simple_color((0, 128, 255))
    '#0080ff'


Legacy parsing
--------------

``html5_parse_legacy_color`` applies the HTML5 legacy color algorithm and returns an ``HTML5SimpleColor``. It rejects only three kinds of input with ValueError: a value that is not a string, the empty string, and ``transparent`` in any letter case once surrounding whitespace is removed with ``str.strip``. The remaining steps run in order. A CSS3 color name, matched case-insensitively, returns that color through ``html5_parse_simple_color``; ``rebeccapurple`` and the CSS2 system color keywords are not treated as names. A four-character ``#rgb`` string whose last three characters are hex digits gives each digit multiplied by 17, so ``#abc`` is 170, 187, 204. Everything else continues to the fallback rules.

::

    >>> webcolors.html5_parse_legacy_color('#abc')
    HTML5SimpleColor(red=170, green=187, blue=204)
    >>> webcolors.html5_parse_legacy_color('transparent')
    Traceback (most recent call last):
        ...
    ValueError: HTML5 legacy color parsing forbids "transparent" as a value.

For input that is not a name or a ``#rgb`` string, the legacy parser rewrites the text into hexadecimal digits. Characters above U+FFFF become ``00``; the text is cut to 128 characters; one leading ``#`` is removed; every non-hex character becomes ``0``; and zeros are appended until the length is a nonzero multiple of three. The text is split into three equal parts. A part longer than 8 characters keeps only its last 8; while the parts are longer than 2 and all begin with ``0``, that zero is dropped; parts still longer than 2 keep their first 2 characters. Each part is read as hexadecimal. So ``chucknorris`` gives 192, 0, 0, ``Window`` gives 0, 13, 0, and a string of only spaces gives 0, 0, 0.

::

    >>> webcolors.html5_parse_legacy_color('chucknorris')
    HTML5SimpleColor(red=192, green=0, blue=0)
    >>> webcolors.html5_parse_legacy_color('   ')
    HTML5SimpleColor(red=0, green=0, blue=0)
