:orphan:

Internal helpers for the color tables
=====================================

The color tables are plain dictionaries built when the package is imported. The
helpers below build and select them. They are reached through the full path
``webcolors._definitions``.

::

    >>> import webcolors
    >>> webcolors.names('html4')[:3]
    ['aqua', 'black', 'blue']


Reversing a dictionary
----------------------

``_reversedict`` builds a new dictionary with keys and values swapped; the values must be hashable and the input is not changed. It is used at import time to create the hex-to-name tables from the name-to-hex tables. When several keys share a value, the key that comes last in iteration order is kept and the others are dropped. In the CSS3 table ``darkgray`` precedes ``darkgrey``, so a plain reversal would keep the ``grey`` spelling; the module therefore overwrites seven entries afterward so that the ``grey`` names map back to their ``gray`` spellings.

::

    >>> webcolors._definitions._reversedict({'a': 1, 'b': 1})
    {1: 'b'}


Selecting a table by specification
----------------------------------

``_get_name_to_hex_map`` returns the dictionary of color names to hex values for one specification identifier; ``name_to_hex`` uses it for every lookup. The identifier must be exactly one of ``html4``, ``css2``, ``css21``, ``css3`` or ``css4``, compared case-sensitively. Anything else raises ValueError whose message names the rejected value and lists the supported ones. The returned dictionary is the module's own table, not a copy. ``css2`` shares the ``html4`` table, ``css21`` adds ``orange`` to it, and ``css4`` returns the same table as ``css3``, so it does not contain ``rebeccapurple``.

::

    >>> webcolors._definitions._get_name_to_hex_map('html4')['navy']
    '#000080'
    >>> 'rebeccapurple' in webcolors._definitions._get_name_to_hex_map('css4')
    False

``_get_hex_to_name_map`` returns the dictionary of normalized hex values to color names for one specification identifier; ``hex_to_name`` uses it for every lookup. The accepted identifiers and the ValueError for unsupported ones are the same as for the name-to-hex selector. The returned dictionary is the module's own table, not a copy. In the ``css3`` table the ``grey`` names map to their ``gray`` spellings, so ``#808080`` is ``gray``. The ``css4`` table is the ``css3`` table plus ``#663399`` mapped to ``rebeccapurple``, which means a hex lookup can find that name even though the ``css4`` name lookup cannot.

::

    >>> webcolors._definitions._get_hex_to_name_map('css3')['#808080']
    'gray'
    >>> webcolors._definitions._get_hex_to_name_map('css4')['#663399']
    'rebeccapurple'
