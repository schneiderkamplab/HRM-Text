import pytest
from scripts.prepare_dfm16_atlas_sources import messages,tree_records
from unittest.mock import patch

def test_chosen_only_preserves_complete_conversation():
 chosen=[{'role':'user','content':'Question'},{'role':'assistant','content':'Answer'}]
 assert messages({'chosen':chosen,'rejected':[{'role':'assistant','content':'Wrong'}]},'fixture')==chosen

def test_unsupported_tools_and_reversed_roles_hold():
 for r in [{'messages':[{'role':'assistant','content':'orphan'}]}, {'messages':[{'role':'user','content':'Q'},{'role':'assistant','content':'A','tool_calls':[{}]}]}]:
  with pytest.raises(ValueError):messages(r,'fixture')

def test_nynorsk_translation_has_explicit_request():
 assert messages(dict(prompt='bokmål',chosen='nynorsk',rejected='bad'),'NbAiLab/nynorsk_dpo')[0]['content'].startswith('Omset teksten til nynorsk:')

def test_tree_reconstructs_parents_and_excludes_orphans():
 rows=[dict(message_id='a',parent_id=None,role='prompter',text='Q',lang='en',message_tree_id='tree'),dict(message_id='b',parent_id='a',role='assistant',text='A',lang='en',message_tree_id='tree'),dict(message_id='c',parent_id='missing',role='assistant',text='orphan',lang='en',message_tree_id='other')]
 with patch('scripts.prepare_dfm16_atlas_sources.records',return_value=iter(rows)):
  result=list(tree_records(None))
 assert len(result)==1 and [m['content'] for m in result[0]['messages']]==['Q','A']
