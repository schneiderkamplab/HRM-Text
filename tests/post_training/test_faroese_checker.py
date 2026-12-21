import pytest
from post_training.faroese.checker import local_errors, merge_errors, check

@pytest.mark.parametrize('bad,good',[
 ('Hver morgun lesur hon.','Hvønn morgun lesur hon.'),
 ('Hvert morgun lesur hann.','Hvønn morgun lesur hann.'),
 ('Hon lesur hver morgun.','Hon lesur hvønn morgun.'),
 ('HVEr morgun lesur hon.','Hvønn morgun lesur hon.'),
 ('Hann øvdi sig.','Hann øvdi seg.'),
 ('Tey øvdu sig í at landa.','Tey øvdu seg í at landa.'),
 ('Hon hevur ein hjelm.','Hon hevur ein hjálm.'),
])
def test_minimal_corrections(bad,good):
 e=local_errors(bad);assert len(e)==1
 x=e[0];b=bad.encode('utf-16-le')
 fixed=(b[:2*x[1]]+x[5][0].encode('utf-16-le')+b[2*x[2]:]).decode('utf-16-le')
 assert fixed==good and local_errors(good)==[]

@pytest.mark.parametrize('text',[
 'Hvønn morgun lesur hon.', 'Hvør morgun er ymiskur.',
 'Hvat morgun er talan um?', 'Hann øvdi seg.', 'Hon hevur ein hjálm.',
 'Hann sá hvørjum morgni fram ímóti.', 'Hann legði bókina undir føtur hansara.',
 'Hver\nmorgun', 'Hver morgunstund', 'ein hjelmur', 'sig',
 'Hann segði: “Hver morgun”.', 'Orðið „sig“ er ikki rætt her.',
 '`Hann øvdi sig.`', '```Hver morgun```', '«ein hjelm»',
])
def test_near_misses(text):
 assert not local_errors(text)

def test_language_and_explicit_exclusion():
 assert not local_errors('Hver morgun',language='da')
 assert not local_errors('Hver morgun',excluded_ranges=[(0,11)])
 with pytest.raises(ValueError):local_errors('abc',excluded_ranges=[(0,4)])

def test_unicode_and_deduplication():
 text='🦆 Hver morgun.';local=local_errors(text);assert local[0][1:3]==[3,7]
 upstream=[['Hver',3,7,'typo','Unknown',['Hvar'],'spelling']]
 result=merge_errors(text,upstream,local)
 assert len(result['errs'])==1 and result['errs'][0][5]==['Hvønn']
 assert len(result['finding_groups'][0]['findings'])==2
 assert upstream==result['upstream_errors']
 with pytest.raises(ValueError):merge_errors(text,[['wrong',3,7,'typo','',[]]],[])

@pytest.mark.parametrize('text',['a\nb','a\rb','<STREAMCMD:FLUSH>','a\x00b'])
def test_invalid_cli_input_fails_before_invocation(text):
 with pytest.raises(ValueError):check(text)

@pytest.mark.parametrize('noun,form',[
 ('morgun','hvønn'),('dag','hvønn'),('seinnapart','hvønn'),
 ('kvøld','hvørt'),('ár','hvørt'),('nátt','hvørja'),('viku','hvørja'),
])
def test_temporal_gender_table(noun,form):
 for bad in ['hver','hvert']:
  found=local_errors(f'Hon arbeiðir {bad} {noun}.')
  assert len(found)==1 and found[0][5]==[form]
 assert not local_errors(f'Hon arbeiðir {form} {noun}.')

@pytest.mark.parametrize('text',[
 'Hvør dagur er ymiskur.', 'Hvør vika er ymisk.', 'Hvørt kvøld er gott.',
 'Hver vika', 'Hver morgni', 'Hver dagur', 'Hver ókendur',
 'Hann spurdi: “Hver dag?”', 'Hver dagbók', 'Hver\nseinnapart',
])
def test_ambiguous_time_cases_untouched(text):
 assert not local_errors(text)

@pytest.mark.parametrize('text',[
 'Eg øvdi sig.', 'Tú øvdi sig.', 'Vit øvdu sig.', 'Tit øvdu sig.',
 'Hann segði, at eg øvdi sig.', 'Hann bað meg at øva sig.',
 'Hann, sum eg sá, øvdi sig.', 'Øvdi sig.',
])
def test_reflexive_subject_ambiguity(text):
 assert not local_errors(text)

def test_third_person_coordinated_verb():
 assert local_errors('Hann lærdi um motorar, øvdu sig í at landa.')[0][5]==['seg']

@pytest.mark.parametrize('bad,good',[
 ('Hvørt morgun','Hvønn morgun'),('Hvørja dag','Hvønn dag'),
 ('Hvønn kvøld','Hvørt kvøld'),('Hvønn nátt','Hvørja nátt'),
 ('Hvørt viku','Hvørja viku'),('Hvørja ár','Hvørt ár'),
])
def test_wrong_native_accusative_agreement(bad,good):
 e=local_errors(bad);assert len(e)==1
 assert e[0][5][0]+bad[len(e[0][0]):]==good
 assert not local_errors(good)

def test_native_dala_integration():
 from pathlib import Path
 from post_training.faroese.checker import DALA_SPEC
 if not Path(DALA_SPEC,'pipespec.xml').exists():pytest.skip('Local Faroese bundle not installed')
 result=check('Eg hevur eina bók.',dala=True)
 assert any(e[3]=='local-dala-eg-hevur' and e[5]==['havi'] for e in result['local_errors'])
 assert not check('Eg havi eina bók.',dala=True)['local_errors']
 assert not check('Hann skrivaði: “Eg hevur eina bók.”',dala=True)['local_errors']

@pytest.mark.parametrize('bad,good',[
 ('Bilen er grøn.', 'Bilurin er grøn.'),
 ('Talar du føroyskt?', 'Talar tú føroyskt?'),
 ('Tú måst fara.', 'Tú mást fara.'),
 ('Hann var på sjúkrahúsinum.', 'Hann var á sjúkrahúsinum.'),
 ('Tað var meget gott.', 'Tað var sera gott.'),
 ('Báturin er grøn.', 'Báturin er grønur.'),
])
def test_full_run_rules(bad, good):
    from post_training.faroese.checker import FULL_RUN_CODES
    from post_training.faroese.dense_reward import dense_reward
    from post_training.faroese.reward import REWARD_CODES
    errors = local_errors(bad, full_run=True)
    assert len(errors) == 1 and errors[0][3] in FULL_RUN_CODES
    old,start,end,code,_,suggestions,_ = errors[0]
    assert bad[:start] + suggestions[0] + bad[end:] == good
    assert code not in {e[3] for e in local_errors(good, full_run=True)}
    assert not local_errors(bad)
    assert not local_errors('“'+bad+'”', full_run=True)
    args = ('A sentence.',bad,[['accept']*3],['accept']*3,merge_errors(bad,[],errors))
    assert dense_reward(*args)['grammar_errors'] == 0
    assert dense_reward(*args,reward_codes=REWARD_CODES|FULL_RUN_CODES)['grammar_errors'] == 1

@pytest.mark.parametrize('text',['Bókin er grøn.', 'Báturin er grøn orka.', 'Eg hoyrdi orðið “du”.',
                                 'Hann lesur dúgvuliga.', 'Tú mást lesa.', 'Hon er á sjúkrahúsi.'])
def test_full_run_near_misses(text):
    assert not local_errors(text, full_run=True)


def test_native_attached_percentage_preserves_surface_and_offsets():
    from pathlib import Path
    from post_training.faroese.checker import DEFAULT_ARCHIVE
    if not Path(DEFAULT_ARCHIVE).exists():
        pytest.skip('Native Faroese percent fix is not installed')
    text = '🦆 70%: 0% og 2,5%. Eg hevur eina bók.'
    result = check(text, dala=True)
    assert result['text'] == text
    agreement = next(e for e in result['local_errors'] if e[3] == 'local-dala-eg-hevur')
    assert text.encode('utf-16-le')[2 * agreement[1]:2 * agreement[2]].decode('utf-16-le') == 'hevur'
