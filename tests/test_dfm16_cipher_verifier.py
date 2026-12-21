from scripts.dfm16_cipher_verifier import verify

def test_character_list_and_quoted_string():
 assert verify("[['PCD']]", "[['P', 'C', 'D']]")
 assert verify("[['P', 'C', 'D']]", "[['P', 'C', 'D']]")
 assert not verify("[['PCX']]", "[['P', 'C', 'D']]")

def test_unquoted_gold_binary_and_fenced_candidate():
 assert verify('```python\n[["00101"]]\n```','[[00101]]')
 assert not verify('[[101]]','[[00101]]')
 assert not verify('[[00101]]','[[00101]]')

def test_extra_output_or_code_rejects():
 assert not verify('[["ABC"]]\nexplanation','[[ABC]]')
 assert not verify('__import__("os").getcwd()', '[[ABC]]')
 assert not verify('[["ABC"],["wrong"]]', '[[ABC]]')

def test_numeric_ciphertext_is_text_not_integer():
 assert verify('[["382045211"]]','[[382045211]]')
 assert not verify('[[382045211]]','[[382045211]]')
