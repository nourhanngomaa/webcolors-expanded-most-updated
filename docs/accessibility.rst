.. _accessibility:

Accessibility and color-distance helpers
========================================

.. testsetup::

   from webcolors._accessibility import (
       best_text_color,
       color_distance,
       contrast_level,
       contrast_ratio,
       format_contrast_ratio,
       meets_contrast,
       nearest_css3_match,
       nearest_css3_name,
       parse_color,
       rank_by_contrast,
       relative_luminance,
   )

The functions described on this page build on the conversion functions of
``webcolors`` to answer two practical questions: *is this text readable on this
background?* and *which named color is closest to this value?*

All functions accept a color in any of the formats the library supports, and all of
them raise :exc:`ValueError` with a descriptive message for invalid input. Nothing
is clipped silently.


Parsing a color
---------------

:func:`~webcolors._accessibility.parse_color` is the single entry point used by every
other function on this page. It returns an :class:`~webcolors.IntegerRGB`.

The rules, in order:

1. A string has surrounding whitespace removed. An empty result is an error. If it
   starts with ``#`` it is read as a hexadecimal color (3 or 6 digits, any case);
   otherwise it is looked up case-insensitively as a CSS3 color name. Names that
   exist only in later specifications, such as ``rebeccapurple``, are rejected.
2. A list or tuple must have exactly three items.

   * Three integers (booleans are rejected) must each be between 0 and 255
     inclusive.
   * Three percent strings must each be digits with an optional fractional part,
     followed by ``%``, with a value between 0 and 100 inclusive. A percentage is
     converted to ``round(p / 100 * 255)``, so ``50%`` becomes 128.
   * Any other mixture is an error.

3. Any other type is an error.

.. doctest::

   >>> parse_color('Red')
   IntegerRGB(red=255, green=0, blue=0)
   >>> parse_color('#09c')
   IntegerRGB(red=0, green=153, blue=204)
   >>> parse_color((10, 20, 30))
   IntegerRGB(red=10, green=20, blue=30)
   >>> parse_color(('100%', '50%', '0%'))
   IntegerRGB(red=255, green=128, blue=0)

.. doctest::

   >>> parse_color((0, 0, 256))
   Traceback (most recent call last):
       ...
   ValueError: Integer component 256 is out of range; it must be between 0 and 255 inclusive.


Relative luminance
------------------

:func:`~webcolors._accessibility.relative_luminance` implements the WCAG 2.x
definition. For each channel ``v`` from 0 to 255, let ``c = v / 255``. The linear
value is ``c / 12.92`` when ``c <= 0.03928`` (channel values 0 to 10) and
``((c + 0.055) / 1.055) ** 2.4`` otherwise (channel values 11 to 255). The luminance
is ``0.2126 * R + 0.7152 * G + 0.0722 * B``.

**Rounding rule:** the result is rounded to 6 decimal places with Python's
:func:`round`. Black is exactly ``0.0`` and white exactly ``1.0``.

.. doctest::

   >>> relative_luminance('black')
   0.0
   >>> relative_luminance('white')
   1.0
   >>> relative_luminance('red')
   0.2126
   >>> relative_luminance('lime')
   0.7152
   >>> relative_luminance('blue')
   0.0722


Contrast ratio
--------------

:func:`~webcolors._accessibility.contrast_ratio` returns
``(L1 + 0.05) / (L2 + 0.05)``, where ``L1`` is the larger and ``L2`` the smaller of
the two 6-decimal luminances. The order of the arguments does not matter, and the
result is always between 1.0 and 21.0.

**Rounding rule:** the ratio is *truncated* to 2 decimal places, never rounded up,
using ``floor(ratio * 100 + 1e-9) / 100``. The tolerance of ``1e-9`` only absorbs
floating-point error. A true ratio of 3.9985 is therefore reported as 3.99, and a
reported ratio of 4.5 or more always means that the 4.5 threshold is truly met.

.. doctest::

   >>> contrast_ratio('black', 'white')
   21.0
   >>> contrast_ratio('white', 'white')
   1.0
   >>> contrast_ratio('red', 'white')
   3.99
   >>> contrast_ratio('black', 'red')
   5.25
   >>> contrast_ratio('lime', 'black')
   15.3
   >>> contrast_ratio('blue', 'white')
   8.59

:func:`~webcolors._accessibility.format_contrast_ratio` prints a ratio in ``N:1``
notation. It accepts numbers from 1 to 21, truncates to 2 decimals in the same way,
and removes trailing zeros.

.. doctest::

   >>> format_contrast_ratio(21.0)
   '21:1'
   >>> format_contrast_ratio(4.5)
   '4.5:1'
   >>> format_contrast_ratio(4.499)
   '4.49:1'
   >>> format_contrast_ratio(1)
   '1:1'


Conformance levels
------------------

:func:`~webcolors._accessibility.contrast_level` classifies a ratio. Comparisons are
inclusive and the ratio is used as given.

================  ============  ============
Level             Normal text   Large text
================  ============  ============
``'AAA'``         7.0 or more   4.5 or more
``'AA'``          4.5 or more   3.0 or more
``'fail'``        below AA      below AA
================  ============  ============

The ``large_text`` argument must be a real boolean; ``1`` or ``'yes'`` is an error.

.. doctest::

   >>> contrast_level(7.0)
   'AAA'
   >>> contrast_level(4.5)
   'AA'
   >>> contrast_level(4.49)
   'fail'
   >>> contrast_level(4.5, large_text=True)
   'AAA'
   >>> contrast_level(2.99, large_text=True)
   'fail'

:func:`~webcolors._accessibility.meets_contrast` combines both steps. It validates
``level`` (exactly ``'AA'`` or ``'AAA'``) and ``large_text`` first, then compares the
truncated ratio with the threshold.

.. doctest::

   >>> meets_contrast('#767676', 'white')
   True
   >>> meets_contrast('#777777', 'white')
   False
   >>> meets_contrast('#777777', 'white', large_text=True)
   True
   >>> meets_contrast('#767676', 'white', level='AAA')
   False


Color distance and nearest names
--------------------------------

:func:`~webcolors._accessibility.color_distance` is the squared Euclidean distance
between two colors in 8-bit RGB space, as an integer:
``(r1 - r2) ** 2 + (g1 - g2) ** 2 + (b1 - b2) ** 2``. It is 0 for identical colors
and 195075 between black and white. It is a geometric measure, not a perceptual one.

.. doctest::

   >>> color_distance('red', 'lime')
   130050
   >>> color_distance((0, 0, 0), (3, 4, 0))
   25
   >>> color_distance('black', 'white')
   195075

:func:`~webcolors._accessibility.nearest_css3_match` searches all CSS3 names, gray
and grey spellings included, and returns ``(name, distance)``.

* The smallest distance wins.
* **Tie-breaking rule:** among names at the same smallest distance, the one that
  sorts first alphabetically is returned.

A consequence is that ``#00ffff`` gives ``aqua`` rather than ``cyan``, ``#ff00ff``
gives ``fuchsia`` rather than ``magenta``, and every gray/grey pair gives the
``gray`` spelling. This differs on purpose from :func:`~webcolors.hex_to_name`, which
returns ``cyan`` and ``magenta``.
:func:`~webcolors._accessibility.nearest_css3_name` returns only the name.

.. doctest::

   >>> nearest_css3_match('#fe0000')
   ('red', 1)
   >>> nearest_css3_match((254, 254, 254))
   ('white', 3)
   >>> nearest_css3_name('#00ffff')
   'aqua'
   >>> nearest_css3_name('#a9a9a9')
   'darkgray'


Choosing black or white text
----------------------------

:func:`~webcolors._accessibility.best_text_color` returns ``'black'`` when the
background luminance is *strictly greater* than a threshold, and ``'white'``
otherwise (equal or lower). The default threshold is 0.179, just below the point
(about 0.17913) where black and white text have equal contrast. A custom threshold
must be a real number from 0.0 to 1.0 inclusive; it is validated before the
background is parsed.

With the default threshold, the gray ``(117, 117, 117)`` gets white text and the gray
``(118, 118, 118)`` gets black text.

.. doctest::

   >>> best_text_color('white')
   'black'
   >>> best_text_color('navy')
   'white'
   >>> best_text_color('yellow')
   'black'
   >>> best_text_color((117, 117, 117))
   'white'
   >>> best_text_color((118, 118, 118))
   'black'
   >>> best_text_color('white', threshold=1.0)
   'white'


Ranking candidates
------------------

:func:`~webcolors._accessibility.rank_by_contrast` takes a background and a non-empty
list or tuple of candidate colors. It returns ``(hex, ratio)`` pairs sorted by ratio,
highest first. Candidates with equal ratios keep their input order, and duplicates are
kept. An invalid candidate is reported as ``candidates[index]``.

.. doctest::

   >>> rank_by_contrast('white', ['black', 'gray', 'white'])
   [('#000000', 21.0), ('#808080', 3.94), ('#ffffff', 1.0)]
   >>> rank_by_contrast('black', ['#fff', 'white', '#000'])
   [('#ffffff', 21.0), ('#ffffff', 21.0), ('#000000', 1.0)]


Reference
---------

.. autofunction:: webcolors._accessibility.parse_color

.. autofunction:: webcolors._accessibility.relative_luminance

.. autofunction:: webcolors._accessibility.contrast_ratio

.. autofunction:: webcolors._accessibility.format_contrast_ratio

.. autofunction:: webcolors._accessibility.contrast_level

.. autofunction:: webcolors._accessibility.meets_contrast

.. autofunction:: webcolors._accessibility.color_distance

.. autofunction:: webcolors._accessibility.nearest_css3_match

.. autofunction:: webcolors._accessibility.nearest_css3_name

.. autofunction:: webcolors._accessibility.best_text_color

.. autofunction:: webcolors._accessibility.rank_by_contrast
