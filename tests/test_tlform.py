"""The translator's form of script rows (tools/tlform.py) and back to engine tokens."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import batches  # noqa: E402
import grids  # noqa: E402
import tlform  # noqa: E402
import tlrows  # noqa: E402


def row(jp, notes, box='dialogue'):
    return {'id': 'T_0001', 'jp': jp, 'en': '', 'box': box, 'notes': '|'.join(notes), 'status': 'todo', '_plates': {}}


NOTES = ['clearAll', 'TCWAIT', 'KCWAIT', 'hitAnyKey', 'newLine', 'smile', '名字']


def test_view_hides_pauses_and_keeps_waits():
    r = row('{cmd0}「あの、{cmd1}ね。{cmd2}{cmd4}　うん」{cmd3}「はい」{cmd3}', NOTES)
    assert tlform.view(r) == '「あの、ね。　うん」[P]「はい」'


def test_compile_makes_speech_quotes_and_pauses():
    r = row('{cmd0}「あの、{cmd1}ね。{cmd2}{cmd4}　うん」{cmd3}「はい」{cmd3}', NOTES)
    made = tlform.compile(r, '"Um, you know. Yeah."[P]"Yes."')
    assert made == '{cmd0}\uff62Um, {cmd1}you know. {cmd2}Yeah.\uff63{cmd3}\uff62Yes.\uff63{cmd3}'


def test_narration_keeps_plain_quotes():
    r = row('{cmd0}彼は「はい」と言った{cmd3}', NOTES)
    assert tlform.compile(r, 'He said "yes" to me') == '{cmd0}He said "yes" to me{cmd3}'


def test_quote_closed_after_a_face_change():
    r = row('{cmd0}「うん{cmd5}」{cmd3}', NOTES)
    assert tlform.view(r) == '「うん[E]」'
    assert tlform.compile(r, '"Yeah[E]"') == '{cmd0}\uff62Yeah{cmd5}\uff63{cmd3}'


@pytest.mark.parametrize('en', ['"Yes."', 'Yes.[P]"No."', '"Yes.[P]"No."', '"He said "no"."[P]"No."', '"Yes."[P]'])
def test_problems_are_found(en):
    r = row('{cmd0}「はい」{cmd3}「いや」{cmd3}', NOTES)
    assert tlform.problems(r, en)
    with pytest.raises(ValueError):
        tlform.compile(r, en)


def test_inserted_text_must_stay_in_its_piece():
    r = row('{cmd0}「{var:06}さん」{cmd3}「はい」{cmd3}', NOTES)
    assert not tlform.problems(r, '"[SURNAME]-san."[P]"Yes."')
    assert tlform.problems(r, '"Hey."[P]"Yes, [SURNAME]."')
    assert '{var:06}-san' in tlform.compile(r, '"[SURNAME]-san."[P]"Yes."')


def test_quiz_rows_need_three_separators():
    entry = {'id': 'Q', 'jp': '問題！Ａ！Ｂ！Ｃ', 'box': 'quiz', 'max': 54, '_row': row('問題！Ａ！Ｂ！Ｃ', [], 'quiz')}
    assert not tlrows.problems(entry, 'Question?!A!B!C')
    assert tlrows.problems(entry, 'Question?!A!B')
    assert tlrows.problems(entry, 'One/two/three?!A!B!C')


def test_every_english_dialogue_row_compiles_with_its_commands():
    seen = 0
    for entry in batches.index().values():
        if entry['en'] and entry['_row']['box'] == 'dialogue':
            assert not tlrows.problems(entry, entry['en']), entry['id']
            seen += 1
    assert seen > 100


def test_grid_rows_have_their_fixed_size():
    sizes = {'results': 280, 'month': 96, 'day': 192}
    found = 0
    for path in (ROOT / 'script').glob('PL_*.json'):
        for r in json.loads(path.read_text('utf8')):
            kind = tlrows.group(r)
            if kind in sizes:
                found += 1
                assert len(r['en']) == sizes[kind] == len(r['jp'].encode('cp932')), r['id']
    assert found == 38
    assert not grids.main(check=True)
