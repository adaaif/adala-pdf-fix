"""Les règles du script sur une table ToUnicode écrite à la main : python3 -m pytest, ou python3 tests/test_cmap.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fix_tounicode import direction, fix  # noqa: E402

WORD = b"""2 beginbfchar
<0003> <0020>
<02F5> <06440627>
endbfchar
1 beginbfrange
<0300> <0301> [<06440623> <0628>]
endbfrange
"""


def test_a_word_table_is_to_repair():
    assert direction(WORD) == (2, 0)


def test_the_pair_is_turned_and_nothing_else():
    fixed, count = fix(WORD)
    assert count == 2
    assert b'<02F5> <06270644>' in fixed and b'[<06230644> <0628>]' in fixed
    assert b'<0003> <0020>' in fixed


def test_a_repaired_table_is_recognised():
    fixed, _ = fix(WORD)
    assert direction(fixed) == (0, 2)


if __name__ == '__main__':
    for name, test in list(globals().items()):
        if name.startswith('test_'):
            test()
            print('ok', name)
