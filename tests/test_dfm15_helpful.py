from scripts.prepare_dfm15_helpful import exclusion_reason

def test_provenance_exclusions():
    assert exclusion_reason({'source': 'ai2-adapt-dev/tulu_wildjailbreak_50k'})
    assert exclusion_reason({'source_dataset': 'WildGuardMix'})
    assert exclusion_reason({'source_dataset': 'CoCoNot'})
    assert exclusion_reason({'domain': 'Safety'})

def test_content_is_not_provenance():
    assert exclusion_reason({'source': 'Wildchat', 'messages': 'I cannot help'}) is None
    assert exclusion_reason({'source_dataset': 'Medical QA', 'messages': 'workplace safety'}) is None
    assert exclusion_reason({'source_dataset': 'Logic Puzzles'}) is None
