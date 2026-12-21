import asyncio

import pytest

from post_training.faroese.checker import check
from post_training.faroese.inclusion import audited_policy, eligible_groups


def codes(text):
    groups = check(text, dala=True, full_run=True)["finding_groups"]
    return {f["error"][3] for group in eligible_groups(text, groups) for f in group["findings"]}


@pytest.mark.parametrize(("bad", "good", "code"), [
    ("Eg fekk boð frá alivinnunnar.", "Eg fekk boð frá alivinnuni.", "local-dala-preposition_case-726"),
    ("Eg sá alstórur mann.", "Eg sá alstóran mann.", "local-dala-adjective_case-240"),
    ("Hetta er ov líti pláss.", "Hetta er ov lítið pláss.", "lex-liti-litid"),
    ("Eg farið heim.", "Eg fari heim.", "msyn-imppl-sg1"),
    ("Hann hevur skriva brævið.", "Hann hevur skrivað brævið.", "msyn-inf-sup"),
    ("Eg sá góððar bøkur.", "Eg sá góðar bøkur.", "typo"),
])
def test_native_eligible_edit(bad, good, code):
    assert code in codes(bad)
    assert code not in codes(good)
    assert not codes(f'Hann skrivaði: “{bad}”')


@pytest.mark.parametrize("text", [
    "Hann og eg eru hennara vinir.", "Tom og eg eru góðir vinir.",
    "Eg biðji um umbering fyri hatta.", "Tom hevði illgruna til at Mary leyg.",
    "Vit skuldu havt noktað at gera hatta.",
])
def test_attested_counterexamples(text):
    assert not codes(text)


@pytest.mark.parametrize("profile", ["fo-full-v3", "fo-full-v4", "fo-full-v5", "fo-full-v6"])
def test_reward_worker_applies_audited_profile(tmp_path, monkeypatch, profile):
    from post_training.mimir_verl import faroese_reward as worker
    (tmp_path / 'grammar-profile.json').write_text('{"profile":"' + profile + '"}')
    (tmp_path / 'obligations.json').write_text('{"1":["I saw good books."]}')
    monkeypatch.setenv('MIMIR_FO_PILOT', str(tmp_path))
    monkeypatch.setenv('MIMIR_FO_JUDGE_URLS', 'http://localhost:8800/v1')
    class Votes:
        async def vote(self, *args):
            return 'accept'
    monkeypatch.setattr(worker, 'ReviewSession', Votes)
    monkeypatch.setattr(worker, '_sessions', {})
    worker.settings.cache_clear()
    try:
        async def score(text):
            return await worker.compute_score('faroese_translation', text, 1, {'english':'I saw good books.'})
        bad=asyncio.run(score('Eg sá góððar bøkur.'))
        good=asyncio.run(score('Eg sá góðar bøkur.'))
        assert bad['reward_valid'] and good['reward_valid']
        assert good['score'] - bad['score'] == pytest.approx(.4)
        assert len(audited_policy(profile)[0]) == {"fo-full-v3": 199, "fo-full-v4": 708, "fo-full-v5": 737, "fo-full-v6": 1000}[profile]
        mixed = asyncio.run(score("Det er ein konsert."))
        repaired = asyncio.run(score("Tað er ein konsert."))
        assert mixed["reward_valid"] and repaired["reward_valid"]
        assert (mixed["score"] < repaired["score"]) == (profile != "fo-full-v3")
        foreign = asyncio.run(score("Emily skrev setningin."))
        native = asyncio.run(score("Emily skreiv setningin."))
        assert foreign["reward_valid"] and native["reward_valid"]
        assert (foreign["score"] < native["score"]) == (profile in ("fo-full-v5", "fo-full-v6"))
        if profile == "fo-full-v6":
            monkeypatch.setenv("MIMIR_FO_LID_WEIGHT", "0.20")
            sample = asyncio.run(score("Hann keypti eina bók. This is an English sentence."))
            assert sample["reward_valid"] and sample["lid_non_fo_pct"] > 0
            assert sample["lid_penalty"] == pytest.approx(.002 * sample["lid_non_fo_pct"])
            assert sample["score"] == pytest.approx(sample["reward_before_lid"] - sample["lid_penalty"])
            assert native["lid_words"] == 3
            assert sum(native[k] for k in ("lid_fo_pct","lid_non_fo_pct","lid_unknown_pct")) == pytest.approx(100)
    finally:
        worker.settings.cache_clear()


@pytest.mark.parametrize(("bad", "good"), [
    ("Det er ein konsert.", "Tað er ein konsert."),
    ("Onkur hevur aldrig verið her.", "Onkur hevur ongantíð verið her."),
    ("Ein grein som skal verða lisin.", "Ein grein sum skal verða lisin."),
    ("Meir en 820.000 fólk.", "Meir enn 820.000 fólk."),
    ("Hann vildi udtale sig om hetta.", "Hann vildi úttala seg um hetta."),
    ("Hann segði it seems clear.", "Hann segði tað tykist greitt."),
    ("Hann er in the rest of Europe.", "Hann er í restini av Evropa."),
    ("Bókin liggur á bordinum.", "Bókin liggur á borðinum."),
    ("Hvat ferð tú at gera?", "Hvat fert tú at gera?"),
    ("Tað var ov seinni.", "Tað var ov seint."),
    ("Hvor meget kostar tað?", "Hvussu nógv kostar tað?"),
    ("Har du brævið?", "Hevur tú brævið?"),
    ("Du skalt lesa hesa bók.", "Tú skalt lesa hesa bók."),
    ("Bilurin er grå.", "Bilurin er gráur."),
    ("Bilurin er dårlig.", "Bilurin er vánaligur."),
])
def test_rollout_rules(bad, good):
    from post_training.faroese.checker import local_errors, merge_errors
    def changes(text):
        groups = merge_errors(text, [], local_errors(text, rollout_rules=True))["finding_groups"]
        return eligible_groups(text, groups)
    assert changes(bad)
    assert not changes(good)
    assert not changes(f'Hann skrivaði “{bad}”')


def test_v5_constructions_and_quote_controls():
    from pathlib import Path
    from post_training.faroese import checker

    fixtures = Path(checker.__file__).with_name("rules") / "rollout-constructions-v5.tsv"
    for line in fixtures.read_text().splitlines():
        if line.startswith("#"):
            continue
        name, _, replacement, example = line.split("\t")
        text = f"Hann segði {example}." if name.startswith("en-") else example
        code = "local-fo-" + name
        def matches(sentence):
            return [e for e in checker.local_errors(sentence, constructions=True) if e[3] == code]
        error, = matches(text)
        assert error[5][0].lower() == replacement
        assert not matches(text.replace(error[0], error[5][0]))
        assert not matches(f'Hann segði “{text}”')
        if name.startswith("en-"):
            assert not matches(example)


def test_v6_attested_spelling_context():
    text = "Strondirnar ligga á sandinum."
    raw = check(text, dala=True, full_run=True)["finding_groups"]
    assert any(f["error"][3] == "local-fo-spelling-ligga"
               for group in eligible_groups(text, raw) for f in group["findings"])
    assert not eligible_groups(text, raw, "fo-full-v5")
    assert not codes("Strondirnar liggja á sandinum.")
    assert not codes("‘ligga á sandinum’")


def test_language_shares():
    from post_training.faroese.language_id import language_shares
    fo = "Eg havi eina bók, sum eg fegin vil lesa."
    en = "I have a book that I want to read today."
    mixed = language_shares(fo + " " + en)
    assert 30 < mixed["lid_fo_pct"] < 65
    assert 30 < mixed["lid_non_fo_pct"] < 65
    assert mixed["lid_words"] == 19
    assert language_shares("123?!")["lid_words"] == 0
    assert language_shares("日本語")["lid_non_fo_pct"] == 100
