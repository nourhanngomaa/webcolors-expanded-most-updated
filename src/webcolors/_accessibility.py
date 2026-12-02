"""
Accessibility and color-distance helpers.

This module combines the conversion functions of the rest of the library into a
small toolkit for checking text legibility and for finding the closest named
color to an arbitrary color.

Conventions used throughout:

* Every parameter described as a color accepts anything that :func:`parse_color`
  accepts: a CSS3 color name, a hexadecimal string, an integer triplet or a percent
  triplet.
* Colors are 8-bit sRGB values; no color management is performed.
* Relative luminance values are rounded to 6 decimal places.
* Contrast ratios are truncated (never rounded up) to 2 decimal places.
* Invalid input always raises :exc:`ValueError`; no function in this module
  silently clips out-of-range values.

"""

# SPDX-License-Identifier: BSD-3-Clause

import math
import re
from typing import Any, List, Sequence, Tuple, Union

from ._conversion import hex_to_rgb, name_to_rgb, rgb_percent_to_rgb, rgb_to_hex
from ._definitions import CSS3, names
from ._normalization import normalize_integer_triplet
from ._types import IntegerRGB

ColorValue = Union[str, Sequence[int], Sequence[str]]

DEFAULT_TEXT_THRESHOLD = 0.179

_LUMINANCE_DECIMALS = 6
_LINEAR_CUTOFF = 0.03928
_LINEAR_DIVISOR = 12.92
_GAMMA_OFFSET = 0.055
_GAMMA_DIVISOR = 1.055
_GAMMA_EXPONENT = 2.4
_RED_WEIGHT = 0.2126
_GREEN_WEIGHT = 0.7152
_BLUE_WEIGHT = 0.0722
_FLARE = 0.05
_MIN_RATIO = 1.0
_MAX_RATIO = 21.0
_RATIO_SCALE = 100
_RATIO_TOLERANCE = 1e-9
_LEVELS = ('AA', 'AAA')
_LEVEL_THRESHOLDS = {
    False: {'AA': 4.5, 'AAA': 7.0},
    True: {'AA': 3.0, 'AAA': 4.5},
}
_PERCENT_RE = re.compile(r'[0-9]+(?:[.][0-9]+)?%')

_CSS3_TABLE: Tuple[Tuple[str, IntegerRGB], ...] = tuple(
    (name, name_to_rgb(name, spec=CSS3)) for name in names(CSS3)
)


def _linearize_channel(value: int) -> float:
    """
    Convert one 8-bit sRGB channel to its linear-light value.

    With ``c = value / 255``: if ``c <= 0.03928`` the result is ``c / 12.92``,
    otherwise it is ``((c + 0.055) / 1.055) ** 2.4``. For 8-bit input, channel
    values 0 through 10 take the first branch and 11 through 255 the second.

    """
    c = value / 255
    if c <= _LINEAR_CUTOFF:
        return c / _LINEAR_DIVISOR
    return ((c + _GAMMA_OFFSET) / _GAMMA_DIVISOR) ** _GAMMA_EXPONENT


def _truncate_ratio(value: float) -> float:
    """
    Truncate a ratio toward zero at 2 decimal places.

    The computation is ``floor(value * 100 + 1e-9) / 100``; the tolerance of 1e-9
    absorbs floating-point error so that values which are mathematically exact
    (such as 21.0) are not pushed down by one hundredth.

    """
    return math.floor(value * _RATIO_SCALE + _RATIO_TOLERANCE) / _RATIO_SCALE


def _check_number(value: Any, name: str, low: float, high: float) -> float:
    """
    Validate that ``value`` is a real number within ``[low, high]`` and return it
    as a :class:`float`.

    :class:`bool`, non-numeric values, NaN and values outside the inclusive range
    all raise :exc:`ValueError`.

    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f'{name} must be a real number; got {value!r}.')
    number = float(value)
    if math.isnan(number) or number < low or number > high:
        raise ValueError(
            f'{name} must be between {low} and {high} inclusive; got {value!r}.'
        )
    return number


def _parse_sequence(value: Sequence[Any]) -> IntegerRGB:
    """
    Parse a list or tuple of exactly three components, either all integers or all
    percent strings, into an :class:`~webcolors.IntegerRGB`.

    """
    items = tuple(value)
    if len(items) != 3:
        raise ValueError(
            f'A color triplet must contain exactly 3 components; got {len(items)}.'
        )
    if all(isinstance(item, str) for item in items):
        for item in items:
            if _PERCENT_RE.fullmatch(item) is None:
                raise ValueError(
                    f'Percent component {item!r} is not valid; expected digits '
                    f'with an optional fractional part followed by %, such as '
                    f'50% or 12.5%.'
                )
            if float(item[:-1]) > 100:
                raise ValueError(
                    f'Percent component {item!r} is out of range; it must be '
                    f'between 0% and 100% inclusive.'
                )
        return rgb_percent_to_rgb(items)
    if all(isinstance(item, int) and not isinstance(item, bool) for item in items):
        for item in items:
            if item < 0 or item > 255:
                raise ValueError(
                    f'Integer component {item!r} is out of range; it must be '
                    f'between 0 and 255 inclusive.'
                )
        return normalize_integer_triplet(items)
    raise ValueError(
        f'A color triplet must consist of three integers or three percent '
        f'strings; got {value!r}.'
    )


def parse_color(value: ColorValue) -> IntegerRGB:
    """
    Interpret a color given in any format supported by the library and return it
    as an :class:`~webcolors.IntegerRGB`.

    Rules, applied in this order:

    1. A :class:`str` has leading and trailing whitespace removed with
       :meth:`str.strip`. An empty result raises :exc:`ValueError`.

       a. If the result begins with ``#`` it is converted with
          :func:`~webcolors.hex_to_rgb`; exactly 3 or 6 hexadecimal digits are
          accepted, in either case.
       b. Otherwise it is looked up, case-insensitively, as a CSS3 color name with
          :func:`~webcolors.name_to_rgb`. Names that exist only in later
          specifications (for example ``rebeccapurple``) are rejected.

    2. A :class:`list` or :class:`tuple` must contain exactly 3 items.

       a. Three :class:`int` items (:class:`bool` is rejected) must each lie in
          the inclusive range 0 to 255. Out-of-range values are an error and are
          never clipped.
       b. Three :class:`str` items must each consist of one or more ASCII digits,
          optionally followed by a point and one or more ASCII digits, followed by
          ``%``, with a numeric value from 0 to 100 inclusive. No sign, no
          whitespace and no missing leading digit is allowed. They are converted
          with :func:`~webcolors.rgb_percent_to_rgb`, which maps ``p%`` to
          ``round(p / 100 * 255)``; so ``50%`` becomes 128.
       c. Any other mixture raises :exc:`ValueError`.

    3. Any other type raises :exc:`ValueError`.

    :param value: The color to interpret.
    :raises ValueError: when the value is not a valid color in a supported format.

    """
    if isinstance(value, str):
        text = value.strip()
        if not text:
            raise ValueError('A color string must not be empty.')
        if text.startswith('#'):
            return hex_to_rgb(text)
        return name_to_rgb(text, spec=CSS3)
    if isinstance(value, (tuple, list)):
        return _parse_sequence(value)
    raise ValueError(
        f'Cannot interpret {value!r} as a color; expected a color name, a '
        f'hexadecimal string, an integer triplet or a percent triplet.'
    )


def relative_luminance(color: ColorValue) -> float:
    """
    Return the WCAG 2.x relative luminance of a color.

    Rules:

    * The color is parsed with :func:`parse_color`.
    * Each channel ``v`` (0 to 255) is converted with ``c = v / 255``. If
      ``c <= 0.03928`` the linear value is ``c / 12.92``; otherwise it is
      ``((c + 0.055) / 1.055) ** 2.4``. (For 8-bit channels, 0 to 10 use the first
      formula and 11 to 255 use the second.)
    * The luminance is ``0.2126 * R + 0.7152 * G + 0.0722 * B`` using the linear
      values.
    * **Rounding:** the result is rounded to 6 decimal places with Python's
      :func:`round`. Black is exactly ``0.0`` and white exactly ``1.0``.

    :param color: The color to measure.
    :raises ValueError: when the color is invalid.

    """
    red, green, blue = parse_color(color)
    luminance = (
        _RED_WEIGHT * _linearize_channel(red)
        + _GREEN_WEIGHT * _linearize_channel(green)
        + _BLUE_WEIGHT * _linearize_channel(blue)
    )
    return round(luminance, _LUMINANCE_DECIMALS)


def contrast_ratio(color_a: ColorValue, color_b: ColorValue) -> float:
    """
    Return the WCAG 2.x contrast ratio between two colors.

    Rules:

    * Both colors are measured with :func:`relative_luminance`, so the 6-decimal
      rounded luminances are the inputs to the formula.
    * With ``L1`` the larger and ``L2`` the smaller luminance, the ratio is
      ``(L1 + 0.05) / (L2 + 0.05)``. The result does not depend on argument order.
    * **Rounding:** the ratio is truncated toward zero at 2 decimal places, never
      rounded up, using ``floor(ratio * 100 + 1e-9) / 100``. For example a true
      ratio of 3.9985 is reported as 3.99 and a true ratio of 4.499 as 4.49, so a
      reported value of 4.5 or more always means the threshold of 4.5 is met.
    * The result lies in the closed range 1.0 to 21.0.

    :param color_a: The first color.
    :param color_b: The second color.
    :raises ValueError: when either color is invalid.

    """
    first = relative_luminance(color_a)
    second = relative_luminance(color_b)
    if first >= second:
        lighter, darker = first, second
    else:
        lighter, darker = second, first
    return _truncate_ratio((lighter + _FLARE) / (darker + _FLARE))


def format_contrast_ratio(ratio: float) -> str:
    """
    Format a contrast ratio in the conventional ``N:1`` notation.

    Rules:

    * The ratio must be a real number (not a :class:`bool`) from 1 to 21
      inclusive.
    * It is truncated to 2 decimal places exactly as :func:`contrast_ratio` does,
      printed with two decimals, and then trailing zeros and a trailing point are
      removed.
    * The suffix ``:1`` is appended.

    So ``21.0`` gives ``'21:1'``, ``4.5`` gives ``'4.5:1'``, ``1`` gives ``'1:1'``
    and ``4.499`` gives ``'4.49:1'``.

    :param ratio: The ratio to format.
    :raises ValueError: when the ratio is not a number between 1 and 21.

    """
    value = _truncate_ratio(_check_number(ratio, 'ratio', _MIN_RATIO, _MAX_RATIO))
    text = f'{value:.2f}'.rstrip('0').rstrip('.')
    return f'{text}:1'


def contrast_level(ratio: float, large_text: bool = False) -> str:
    """
    Classify a contrast ratio against the WCAG 2.x text contrast thresholds.

    The ratio is compared as given, without further rounding; pass the output of
    :func:`contrast_ratio`. Comparisons are inclusive (``>=``).

    ================  ============  ============
    Level             Normal text   Large text
    ================  ============  ============
    ``'AAA'``         7.0 or more   4.5 or more
    ``'AA'``          4.5 or more   3.0 or more
    ``'fail'``        below AA      below AA
    ================  ============  ============

    The highest level reached is returned. Large text means at least 18 point, or
    14 point bold; the caller decides which applies.

    :param ratio: A number from 1 to 21 inclusive.
    :param large_text: Must be a :class:`bool`; selects the large-text thresholds.
    :raises ValueError: when the ratio is not a number between 1 and 21, or when
       ``large_text`` is not a :class:`bool`.

    """
    value = _check_number(ratio, 'ratio', _MIN_RATIO, _MAX_RATIO)
    if not isinstance(large_text, bool):
        raise ValueError(f'large_text must be a bool; got {large_text!r}.')
    thresholds = _LEVEL_THRESHOLDS[large_text]
    if value >= thresholds['AAA']:
        return 'AAA'
    if value >= thresholds['AA']:
        return 'AA'
    return 'fail'


def meets_contrast(
    foreground: ColorValue,
    background: ColorValue,
    level: str = 'AA',
    large_text: bool = False,
) -> bool:
    """
    Return whether a foreground and background pair reaches a WCAG 2.x level.

    Rules:

    * ``level`` must be exactly ``'AA'`` or ``'AAA'`` (case-sensitive).
    * ``large_text`` must be a :class:`bool`.
    * The ratio is the truncated value from :func:`contrast_ratio`, and it must be
      greater than or equal to the threshold: 4.5 (AA) or 7.0 (AAA) for normal
      text; 3.0 (AA) or 4.5 (AAA) for large text.
    * The arguments ``level`` and ``large_text`` are validated before the colors
      are parsed.

    :param foreground: The text color.
    :param background: The background color.
    :param level: Either ``'AA'`` or ``'AAA'``.
    :param large_text: Whether the large-text thresholds apply.
    :raises ValueError: on an invalid level, an invalid ``large_text`` or an
       invalid color.

    """
    if level not in _LEVELS:
        raise ValueError(f'level must be one of {_LEVELS}; got {level!r}.')
    if not isinstance(large_text, bool):
        raise ValueError(f'large_text must be a bool; got {large_text!r}.')
    ratio = contrast_ratio(foreground, background)
    return ratio >= _LEVEL_THRESHOLDS[large_text][level]


def color_distance(color_a: ColorValue, color_b: ColorValue) -> int:
    """
    Return the squared Euclidean distance between two colors in 8-bit sRGB space.

    Rules:

    * Both colors are parsed with :func:`parse_color`.
    * The result is ``(r1 - r2) ** 2 + (g1 - g2) ** 2 + (b1 - b2) ** 2``, an
      :class:`int`. No square root is taken, so comparisons are exact.
    * The result is 0 for identical colors and at most 195075 (black to white).
    * The distance is symmetric. It is a simple geometric measure and not a
      perceptual one.

    :param color_a: The first color.
    :param color_b: The second color.
    :raises ValueError: when either color is invalid.

    """
    first = parse_color(color_a)
    second = parse_color(color_b)
    return sum((x - y) ** 2 for x, y in zip(first, second))


def nearest_css3_match(color: ColorValue) -> Tuple[str, int]:
    """
    Find the CSS3 color name closest to a color, with its distance.

    Rules:

    * Candidates are all names returned by ``names(CSS3)``, including both
      ``gray`` and ``grey`` spellings.
    * Distance is :func:`color_distance` (squared Euclidean distance in 8-bit RGB).
    * The smallest distance wins.
    * **Tie-breaking:** when several names are at the same smallest distance, the
      name that comes first in alphabetical (code point) order is returned. As a
      consequence ``#00ffff`` gives ``aqua`` (not ``cyan``), ``#ff00ff`` gives
      ``fuchsia`` (not ``magenta``) and every gray/grey pair gives the ``gray``
      spelling. This differs deliberately from :func:`~webcolors.hex_to_name`,
      which returns ``cyan`` and ``magenta``.
    * The return value is a tuple ``(name, distance)``.

    :param color: The color to match.
    :raises ValueError: when the color is invalid.

    """
    target = parse_color(color)
    best_name, first_rgb = _CSS3_TABLE[0]
    best_distance = color_distance(target, first_rgb)
    for name, candidate in _CSS3_TABLE[1:]:
        distance = color_distance(target, candidate)
        if distance < best_distance:
            best_name, best_distance = name, distance
    return best_name, best_distance


def nearest_css3_name(color: ColorValue) -> str:
    """
    Return the CSS3 color name closest to a color.

    This applies exactly the distance rule and the alphabetical tie-breaking rule
    of :func:`nearest_css3_match` and returns only the name.

    :param color: The color to match.
    :raises ValueError: when the color is invalid.

    """
    if isinstance(color, str) and color.strip().lower() in names(CSS3):
        return color.strip().lower()
    return nearest_css3_match(color)[0]


def best_text_color(
    background: ColorValue, threshold: float = DEFAULT_TEXT_THRESHOLD
) -> str:
    """
    Choose black or white text for a background color.

    Rules:

    * ``threshold`` must be a real number (not a :class:`bool`) from 0.0 to 1.0
      inclusive. The default is 0.179, which is the luminance at which black and
      white text have equal contrast (``sqrt(1.05 * 0.05) - 0.05``, about
      0.17913, rounded down to 3 decimals).
    * The background luminance is :func:`relative_luminance` (6 decimals).
    * If the luminance is **strictly greater** than the threshold the result is
      ``'black'``; otherwise (equal or lower) it is ``'white'``.
    * With the default threshold, gray ``(117, 117, 117)`` gets ``'white'`` and
      gray ``(118, 118, 118)`` gets ``'black'``.
    * The threshold is validated before the background is parsed.

    :param background: The background color.
    :param threshold: The luminance cut-off.
    :raises ValueError: on an invalid threshold or an invalid color.

    """
    limit = _check_number(threshold, 'threshold', 0.0, 1.0)
    if relative_luminance(background) > limit:
        return 'black'
    return 'white'


def rank_by_contrast(
    background: ColorValue, candidates: Sequence[ColorValue]
) -> List[Tuple[str, float]]:
    """
    Order candidate colors by decreasing contrast against a background.

    Rules:

    * ``candidates`` must be a non-empty :class:`list` or :class:`tuple`; a string
      or any other type is rejected. Each element is parsed with
      :func:`parse_color`.
    * Each result is a tuple of the candidate's normalized hexadecimal value (from
      :func:`~webcolors.rgb_to_hex`) and its :func:`contrast_ratio` with the
      background.
    * The list is sorted by ratio, highest first.
    * **Tie-breaking:** candidates with equal ratios keep the order in which they
      were given. Duplicate candidates are kept.
    * If a candidate is invalid the error message names its position as
      ``candidates[index]``.
    * The input is not modified.

    :param background: The background color.
    :param candidates: The colors to rank.
    :raises ValueError: when ``candidates`` is not a non-empty list or tuple, or
       when the background or any candidate is invalid.

    """
    if not isinstance(candidates, (list, tuple)):
        raise ValueError(
            f'candidates must be a list or tuple of colors; got {candidates!r}.'
        )
    if len(candidates) == 0:
        raise ValueError('candidates must contain at least one color.')
    base = parse_color(background)
    entries = []
    for index, candidate in enumerate(candidates):
        try:
            rgb = parse_color(candidate)
        except ValueError as exc:
            raise ValueError(f'candidates[{index}]: {exc}') from exc
        ratio = contrast_ratio(base, rgb)
        entries.append((-ratio, index, rgb_to_hex(rgb), ratio))
    entries.sort()
    return [(hex_value, ratio) for _, _, hex_value, ratio in entries]
