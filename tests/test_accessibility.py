"""
Tests for the accessibility and color-distance helpers.

"""

# SPDX-License-Identifier: BSD-3-Clause

import math

import pytest

import webcolors
from webcolors import _accessibility as acc


def _css3_table():
    return {
        name: webcolors.name_to_rgb(name, spec=webcolors.CSS3)
        for name in webcolors.names(webcolors.CSS3)
    }


# parse_color
# --------------------------------------------------------------------------------


@pytest.mark.parametrize(
    'value, expected',
    [
        ('red', (255, 0, 0)),
        ('White', (255, 255, 255)),
        ('  navy  ', (0, 0, 128)),
        ('CornflowerBlue', (100, 149, 237)),
        ('grey', (128, 128, 128)),
        ('#fff', (255, 255, 255)),
        ('#0099CC', (0, 153, 204)),
        (' #000 ', (0, 0, 0)),
        ((0, 0, 0), (0, 0, 0)),
        ([1, 2, 3], (1, 2, 3)),
        ((255, 255, 255), (255, 255, 255)),
        (('100%', '0%', '50%'), (255, 0, 128)),
        (['0%', '0%', '0%'], (0, 0, 0)),
        (('12.5%', '6.25%', '100.0%'), (32, 16, 255)),
        (('050%', '0.0%', '100%'), (128, 0, 255)),
    ],
)
def test_parse_color_valid(value, expected):
    result = acc.parse_color(value)
    assert result == expected
    assert isinstance(result, webcolors.IntegerRGB)


def test_parse_color_accepts_named_tuples():
    assert acc.parse_color(webcolors.IntegerRGB(1, 2, 3)) == (1, 2, 3)
    assert acc.parse_color(webcolors.PercentRGB('0%', '100%', '0%')) == (0, 255, 0)
    assert acc.parse_color(webcolors.HTML5SimpleColor(9, 8, 7)) == (9, 8, 7)


@pytest.mark.parametrize(
    'value',
    [
        '',
        '   ',
        'notacolor',
        'rebeccapurple',
        'transparent',
        '#12',
        '#ggg',
        '#1234567',
        'ffffff',
    ],
)
def test_parse_color_rejects_bad_strings(value):
    with pytest.raises(ValueError):
        acc.parse_color(value)


@pytest.mark.parametrize(
    'value',
    [
        None,
        5,
        1.5,
        b'red',
        {'r': 1},
        {1, 2, 3},
        (),
        (1, 2),
        (1, 2, 3, 4),
        (256, 0, 0),
        (0, -1, 0),
        (0, 0, 1000),
        (True, False, True),
        (1.0, 2, 3),
        ('1', '2', '3'),
        ('10%', 5, 5),
        ('101%', '0%', '0%'),
        ('100.5%', '0%', '0%'),
        ('-1%', '0%', '0%'),
        ('+5%', '0%', '0%'),
        ('5 %', '0%', '0%'),
        ('%', '0%', '0%'),
        ('.5%', '0%', '0%'),
        ('50%', '50%', None),
    ],
)
def test_parse_color_rejects_bad_values(value):
    with pytest.raises(ValueError):
        acc.parse_color(value)


def test_parse_color_error_messages_are_descriptive():
    with pytest.raises(ValueError, match='not a valid hexadecimal'):
        acc.parse_color('#xyz')
    with pytest.raises(ValueError, match='not defined as a named color'):
        acc.parse_color('nonsense')
    with pytest.raises(ValueError, match='exactly 3 components'):
        acc.parse_color((1, 2))
    with pytest.raises(ValueError, match='out of range'):
        acc.parse_color((0, 0, 256))
    with pytest.raises(ValueError, match='out of range'):
        acc.parse_color(('0%', '0%', '101%'))
    with pytest.raises(ValueError, match='not valid'):
        acc.parse_color(('0%', '0%', 'x%'))
    with pytest.raises(ValueError, match='Cannot interpret'):
        acc.parse_color(3.5)


# relative_luminance
# --------------------------------------------------------------------------------


@pytest.mark.parametrize(
    'color, expected',
    [
        ('black', 0.0),
        ('white', 1.0),
        ('#000000', 0.0),
        ((255, 255, 255), 1.0),
        ('red', 0.2126),
        ('lime', 0.7152),
        ('blue', 0.0722),
    ],
)
def test_relative_luminance_exact(color, expected):
    assert acc.relative_luminance(color) == expected


def test_relative_luminance_mid_gray():
    assert acc.relative_luminance('gray') == pytest.approx(0.2158605, abs=2e-6)


def test_relative_luminance_linear_branch_boundary():
    assert acc.relative_luminance((10, 10, 10)) == pytest.approx(0.003035, abs=2e-6)
    assert acc.relative_luminance((11, 11, 11)) == pytest.approx(0.0033465, abs=2e-6)


def test_relative_luminance_is_rounded_to_six_decimals():
    for gray in (1, 10, 11, 100, 200):
        value = acc.relative_luminance((gray, gray, gray))
        assert value == round(value, 6)


def test_relative_luminance_is_monotonic_for_grays():
    values = [acc.relative_luminance((g, g, g)) for g in range(256)]
    assert values[0] == 0.0
    assert values[-1] == 1.0
    assert all(a < b for a, b in zip(values, values[1:]))


def test_relative_luminance_same_for_all_formats():
    expected = acc.relative_luminance('red')
    assert acc.relative_luminance('#ff0000') == expected
    assert acc.relative_luminance((255, 0, 0)) == expected
    assert acc.relative_luminance(('100%', '0%', '0%')) == expected


@pytest.mark.parametrize('bad', ['', 'nope', (1, 2), None, (300, 0, 0)])
def test_relative_luminance_rejects_invalid(bad):
    with pytest.raises(ValueError):
        acc.relative_luminance(bad)


# contrast_ratio
# --------------------------------------------------------------------------------


@pytest.mark.parametrize(
    'first, second, expected',
    [
        ('black', 'white', 21.0),
        ('white', 'black', 21.0),
        ('white', 'white', 1.0),
        ('#123456', '#123456', 1.0),
        ('red', 'white', 3.99),
        ('black', 'red', 5.25),
        ('lime', 'black', 15.3),
        ('blue', 'white', 8.59),
        ('gray', 'white', 3.94),
        ('#767676', 'white', 4.54),
        ('#777777', 'white', 4.47),
        ('#fefefe', 'white', 1.0),
    ],
)
def test_contrast_ratio_values(first, second, expected):
    assert acc.contrast_ratio(first, second) == expected


def test_contrast_ratio_mixed_formats():
    assert acc.contrast_ratio((0, 0, 0), '#ffffff') == 21.0
    assert acc.contrast_ratio(('0%', '0%', '0%'), 'white') == 21.0


def test_contrast_ratio_is_symmetric_for_grays():
    for gray in range(0, 256, 15):
        color = (gray, gray, gray)
        assert acc.contrast_ratio(color, 'white') == acc.contrast_ratio('white', color)


def test_contrast_ratio_stays_in_range():
    for gray in range(0, 256, 5):
        ratio = acc.contrast_ratio((gray, gray, gray), 'black')
        assert 1.0 <= ratio <= 21.0


def test_contrast_ratio_has_at_most_two_decimals():
    ratio = acc.contrast_ratio('#336699', '#ffcc00')
    assert math.isclose(ratio * 100, round(ratio * 100), abs_tol=1e-6)


@pytest.mark.parametrize('bad', ['', 'nope', (1, 2, 3, 4), None])
def test_contrast_ratio_rejects_invalid(bad):
    with pytest.raises(ValueError):
        acc.contrast_ratio(bad, 'white')
    with pytest.raises(ValueError):
        acc.contrast_ratio('white', bad)


# format_contrast_ratio
# --------------------------------------------------------------------------------


@pytest.mark.parametrize(
    'ratio, expected',
    [
        (21.0, '21:1'),
        (21, '21:1'),
        (1, '1:1'),
        (1.0, '1:1'),
        (4.5, '4.5:1'),
        (3.94, '3.94:1'),
        (4.499, '4.49:1'),
        (7.0, '7:1'),
        (7.004, '7:1'),
        (10.0, '10:1'),
        (12.3, '12.3:1'),
    ],
)
def test_format_contrast_ratio(ratio, expected):
    assert acc.format_contrast_ratio(ratio) == expected


@pytest.mark.parametrize(
    'bad', [0.99, 0, 21.01, 22, -3, '4.5', None, True, float('nan'), float('inf')]
)
def test_format_contrast_ratio_rejects_invalid(bad):
    with pytest.raises(ValueError):
        acc.format_contrast_ratio(bad)


# contrast_level
# --------------------------------------------------------------------------------


@pytest.mark.parametrize(
    'ratio, large, expected',
    [
        (21.0, False, 'AAA'),
        (7.0, False, 'AAA'),
        (7, False, 'AAA'),
        (6.99, False, 'AA'),
        (4.5, False, 'AA'),
        (4.49, False, 'fail'),
        (1.0, False, 'fail'),
        (21.0, True, 'AAA'),
        (4.5, True, 'AAA'),
        (4.49, True, 'AA'),
        (3.0, True, 'AA'),
        (2.99, True, 'fail'),
        (1.0, True, 'fail'),
    ],
)
def test_contrast_level(ratio, large, expected):
    assert acc.contrast_level(ratio, large_text=large) == expected


def test_contrast_level_default_is_normal_text():
    assert acc.contrast_level(4.5) == 'AA'
    assert acc.contrast_level(4.49) == 'fail'


@pytest.mark.parametrize('bad', [0.5, 22, 'x', None, True, float('nan')])
def test_contrast_level_rejects_bad_ratio(bad):
    with pytest.raises(ValueError):
        acc.contrast_level(bad)


@pytest.mark.parametrize('bad', ['yes', 1, 0, None])
def test_contrast_level_rejects_bad_large_text(bad):
    with pytest.raises(ValueError, match='large_text'):
        acc.contrast_level(5.0, large_text=bad)


# meets_contrast
# --------------------------------------------------------------------------------


@pytest.mark.parametrize(
    'fg, bg, level, large, expected',
    [
        ('black', 'white', 'AA', False, True),
        ('black', 'white', 'AAA', False, True),
        ('white', 'white', 'AA', False, False),
        ('white', 'white', 'AA', True, False),
        ('#767676', 'white', 'AA', False, True),
        ('#777777', 'white', 'AA', False, False),
        ('#777777', 'white', 'AA', True, True),
        ('#767676', 'white', 'AAA', False, False),
        ('#767676', 'white', 'AAA', True, True),
        ('gray', 'white', 'AA', False, False),
        ('gray', 'white', 'AA', True, True),
        ('gray', 'white', 'AAA', True, False),
    ],
)
def test_meets_contrast(fg, bg, level, large, expected):
    assert acc.meets_contrast(fg, bg, level=level, large_text=large) is expected


def test_meets_contrast_defaults_to_aa_normal_text():
    assert acc.meets_contrast('#767676', 'white') is True
    assert acc.meets_contrast('#777777', 'white') is False


@pytest.mark.parametrize('bad', ['A', 'aa', 'AAAA', '', None, [], 5])
def test_meets_contrast_rejects_bad_level(bad):
    with pytest.raises(ValueError, match='level'):
        acc.meets_contrast('black', 'white', level=bad)


def test_meets_contrast_rejects_bad_large_text():
    with pytest.raises(ValueError, match='large_text'):
        acc.meets_contrast('black', 'white', large_text='no')


def test_meets_contrast_rejects_bad_colors():
    with pytest.raises(ValueError):
        acc.meets_contrast('nope', 'white')
    with pytest.raises(ValueError):
        acc.meets_contrast('black', (1, 2))


# color_distance
# --------------------------------------------------------------------------------


@pytest.mark.parametrize(
    'first, second, expected',
    [
        ('red', 'red', 0),
        ('red', '#ff0000', 0),
        ((0, 0, 0), (3, 4, 0), 25),
        ('black', 'white', 195075),
        ('red', 'lime', 130050),
        ((0, 0, 0), (0, 0, 1), 1),
        (('0%', '0%', '0%'), 'white', 195075),
    ],
)
def test_color_distance(first, second, expected):
    assert acc.color_distance(first, second) == expected
    assert acc.color_distance(second, first) == expected


def test_color_distance_returns_int():
    assert isinstance(acc.color_distance('red', 'blue'), int)


@pytest.mark.parametrize('bad', ['', 'nope', None, (1, 2, 3, 4)])
def test_color_distance_rejects_invalid(bad):
    with pytest.raises(ValueError):
        acc.color_distance(bad, 'red')
    with pytest.raises(ValueError):
        acc.color_distance('red', bad)


# nearest_css3_match / nearest_css3_name
# --------------------------------------------------------------------------------


@pytest.mark.parametrize(
    'color, name, distance',
    [
        ((255, 0, 0), 'red', 0),
        ('#fe0000', 'red', 1),
        ((0, 0, 1), 'black', 1),
        ((254, 254, 254), 'white', 3),
        ('#6495ed', 'cornflowerblue', 0),
        ('#00ffff', 'aqua', 0),
        ('#ff00ff', 'fuchsia', 0),
        ('#808080', 'gray', 0),
        ('#a9a9a9', 'darkgray', 0),
        ('#d3d3d3', 'lightgray', 0),
        ('#778899', 'lightslategray', 0),
        ('#708090', 'slategray', 0),
        ('#2f4f4f', 'darkslategray', 0),
        ('#696969', 'dimgray', 0),
    ],
)
def test_nearest_css3_match(color, name, distance):
    assert acc.nearest_css3_match(color) == (name, distance)
    assert acc.nearest_css3_name(color) == name


def test_nearest_every_css3_name_matches_itself_with_alphabetical_tie_break():
    table = _css3_table()
    for rgb in table.values():
        name, distance = acc.nearest_css3_match(rgb)
        assert distance == 0
        same = sorted(n for n, other in table.items() if other == rgb)
        assert name == same[0]


def test_nearest_matches_brute_force_on_grid():
    table = _css3_table()
    levels = range(0, 256, 51)
    for r in levels:
        for g in levels:
            for b in levels:
                distances = {
                    n: (r - x) ** 2 + (g - y) ** 2 + (b - z) ** 2
                    for n, (x, y, z) in table.items()
                }
                best = min(distances.values())
                expected = min(n for n, d in distances.items() if d == best)
                assert acc.nearest_css3_match((r, g, b)) == (expected, best)


def test_nearest_result_is_a_css3_name():
    valid = set(webcolors.names(webcolors.CSS3))
    assert acc.nearest_css3_name('#123456') in valid
    assert acc.nearest_css3_name(('10%', '20%', '30%')) in valid


def test_nearest_table_covers_all_css3_names():
    assert len(acc._CSS3_TABLE) == len(webcolors.names(webcolors.CSS3))


def test_nearest_return_types():
    result = acc.nearest_css3_match('#123456')
    assert isinstance(result, tuple)
    assert isinstance(result[0], str)
    assert isinstance(result[1], int)


@pytest.mark.parametrize('bad', ['', 'nope', None, (1, 2), (0, 0, 256)])
def test_nearest_rejects_invalid(bad):
    with pytest.raises(ValueError):
        acc.nearest_css3_match(bad)
    with pytest.raises(ValueError):
        acc.nearest_css3_name(bad)


# best_text_color
# --------------------------------------------------------------------------------


@pytest.mark.parametrize(
    'background, expected',
    [
        ('white', 'black'),
        ('black', 'white'),
        ('yellow', 'black'),
        ('navy', 'white'),
        ('blue', 'white'),
        ('red', 'black'),
        ('gray', 'black'),
        ((117, 117, 117), 'white'),
        ((118, 118, 118), 'black'),
        ('#757575', 'white'),
        ('#767676', 'black'),
        (('0%', '0%', '0%'), 'white'),
    ],
)
def test_best_text_color(background, expected):
    assert acc.best_text_color(background) == expected


def test_default_threshold_constant():
    assert acc.DEFAULT_TEXT_THRESHOLD == 0.179


def test_best_text_color_custom_thresholds():
    assert acc.best_text_color('gray', threshold=0.3) == 'white'
    assert acc.best_text_color('gray', threshold=0.2) == 'black'


def test_best_text_color_threshold_comparison_is_strict():
    assert acc.best_text_color('black', threshold=0) == 'white'
    assert acc.best_text_color((0, 0, 1), threshold=0) == 'black'
    assert acc.best_text_color('white', threshold=1.0) == 'white'
    assert acc.best_text_color('white', threshold=0.999999) == 'black'


def test_best_text_color_prefers_higher_contrast_for_all_grays():
    for gray in range(256):
        color = (gray, gray, gray)
        chosen = acc.best_text_color(color)
        other = 'white' if chosen == 'black' else 'black'
        assert acc.contrast_ratio(color, chosen) >= acc.contrast_ratio(color, other)


@pytest.mark.parametrize('bad', [-0.1, 1.1, '0.5', None, True, float('nan')])
def test_best_text_color_rejects_bad_threshold(bad):
    with pytest.raises(ValueError, match='threshold'):
        acc.best_text_color('white', threshold=bad)


@pytest.mark.parametrize('bad', ['', 'nope', None, (1, 2, 3, 4)])
def test_best_text_color_rejects_bad_background(bad):
    with pytest.raises(ValueError):
        acc.best_text_color(bad)


# rank_by_contrast
# --------------------------------------------------------------------------------


def test_rank_by_contrast_orders_highest_first():
    result = acc.rank_by_contrast('white', ['black', 'gray', 'white'])
    assert result == [('#000000', 21.0), ('#808080', 3.94), ('#ffffff', 1.0)]


def test_rank_by_contrast_keeps_input_order_on_ties():
    result = acc.rank_by_contrast('black', ['#fff', 'white', '#000'])
    assert result == [('#ffffff', 21.0), ('#ffffff', 21.0), ('#000000', 1.0)]


def test_rank_by_contrast_ties_between_different_colors():
    forward = acc.rank_by_contrast('white', ['#fefefe', '#ffffff'])
    assert forward == [('#fefefe', 1.0), ('#ffffff', 1.0)]
    backward = acc.rank_by_contrast('white', ['#ffffff', '#fefefe'])
    assert backward == [('#ffffff', 1.0), ('#fefefe', 1.0)]


def test_rank_by_contrast_accepts_tuple_and_mixed_formats():
    result = acc.rank_by_contrast('white', (('0%', '0%', '0%'), (255, 255, 255)))
    assert result == [('#000000', 21.0), ('#ffffff', 1.0)]


def test_rank_by_contrast_does_not_modify_input():
    candidates = ['white', 'black']
    acc.rank_by_contrast('gray', candidates)
    assert candidates == ['white', 'black']


def test_rank_by_contrast_single_candidate():
    assert acc.rank_by_contrast('black', ['black']) == [('#000000', 1.0)]


@pytest.mark.parametrize('bad', ['red', 5, None, {'red'}, (x for x in 'ab')])
def test_rank_by_contrast_rejects_non_sequences(bad):
    with pytest.raises(ValueError, match='candidates'):
        acc.rank_by_contrast('white', bad)


@pytest.mark.parametrize('empty', [[], ()])
def test_rank_by_contrast_rejects_empty(empty):
    with pytest.raises(ValueError, match='at least one'):
        acc.rank_by_contrast('white', empty)


def test_rank_by_contrast_reports_bad_candidate_position():
    with pytest.raises(ValueError, match='candidates.1.'):
        acc.rank_by_contrast('white', ['black', 'nope'])


def test_rank_by_contrast_rejects_bad_background():
    with pytest.raises(ValueError):
        acc.rank_by_contrast('nope', ['black'])
