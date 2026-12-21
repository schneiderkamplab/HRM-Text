import pytest
from post_training.faroese.dense_reward import dense_reward,repetition_fraction
CLEAN={'finding_groups':[]}
SOURCE=' '.join(['word']*100)
def score(votes=None,checker=CLEAN,text='Hvønn morgun lesur hon eina bók.'):
 return dense_reward(SOURCE,text,votes or [['accept']*3]*20,['accept']*3,checker)
def test_individual_semantic_repairs_always_have_value():
 for n in range(1,21):
  bad=[['reject']*3]*n+[['accept']*3]*(20-n)
  fixed=[['reject']*3]*(n-1)+[['accept']*3]*(21-n)
  assert score(fixed)['reward']-score(bad)['reward']==pytest.approx(.08)

def test_padding_cannot_dilute_fixed_grammar_penalty():
 ck={'finding_groups':[{'findings':[{'error':['Hver',0,4,'local-fo-recurring-time']}]}]}
 a=score(checker=ck)
 b=score(checker=ck,text=' '.join('token'+str(i) for i in range(200)))
 assert a['reward']==b['reward']

def test_grammar_repairs_are_valuable_even_with_many_semantic_errors():
 ck={'finding_groups':[{'findings':[{'error':['Hver',0,4,'local-fo-recurring-time']}]}]}
 assert score([['reject']*3]*20)['reward']-score([['reject']*3]*20,checker=ck)['reward']==pytest.approx(.08)

def test_missing_verdicts_mask_not_impute():
 assert score([['accept',None,'accept']])['reward'] is None
 assert score([[]])['reward'] is None
 assert score(checker=None)['reward'] is None

def test_repetition_does_not_increase_score():
 text='Hvønn morgun lesur hon eina bók.'
 assert repetition_fraction(text)==0
 assert repetition_fraction(text+' '+text)==.5
 assert score(text=text+' '+text)['reward']<score(text=text)['reward']

def test_source_obligation_denominator_does_not_change_with_candidate():
 a=score([['reject']*3,['accept']*3])
 b=score([['reject']*3,['accept']*3],text='long '*100)
 assert a['semantic_reward']==b['semantic_reward']==0
 assert a['source_words']==b['source_words']==100

def test_repeated_votes_are_fractional_not_independent_errors():
 r=score([['accept','reject','accept'],['reject']*3])
 assert r['failed_obligations']==pytest.approx(4/3)

def test_exact_duplicate_semantic_representation_is_identical():
 from post_training.faroese.dense_reward import canonical_semantic_text as canonical
 text='Hvønn morgun lesur hon eina bók. Hann lesur eisini.'
 assert canonical(text+' '+text)==canonical(text)
 assert canonical(text+' '+text+' '+text)==canonical(text)
 assert canonical(text+' '+'Pip hugdi at rakettum. '*8)==canonical(text+' Pip hugdi at rakettum.')
 # Preserve real facts, including negation, and nonidentical sentences.
 assert canonical('Hann kom. Hann kom ikki.')=='Hann kom. Hann kom ikki.'
 assert canonical('Hann kom. Hon fór.')=='Hann kom. Hon fór.'
