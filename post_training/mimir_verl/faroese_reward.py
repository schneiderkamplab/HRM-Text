"""Async veRL score entry point for the source-only translation pilot."""
import asyncio
import hashlib
import json
import logging
import os
from functools import lru_cache
from pathlib import Path

import httpx

from post_training.faroese.language_id import language_shares
from post_training.faroese.inclusion import AUDITED_PROFILE, AUDITED_PROFILES, audited_policy, eligible_groups
from post_training.faroese.reward import REWARD_CODES
from post_training.faroese.checker import FULL_RUN_CODES, FULL_RUN_PROFILE, check
from post_training.faroese.dense_reward import canonical_semantic_text, dense_reward
from post_training.faroese.judge_prompts import OBLIGATION, ADDITIONS

@lru_cache(maxsize=4)
def grammar_profile(root):
    path = Path(root) / "grammar-profile.json"
    profile = json.loads(path.read_text())["profile"] if path.is_file() else "pilot"
    if profile not in ("pilot", FULL_RUN_PROFILE, *AUDITED_PROFILES):
        raise ValueError(f"Unknown Faroese grammar profile {profile}")
    return profile


@lru_cache(maxsize=1)
def settings():
    root = Path(os.environ["MIMIR_FO_PILOT"])
    facts = json.loads((root / "obligations.json").read_text())
    urls = os.environ["MIMIR_FO_JUDGE_URLS"].split(",")
    return facts, urls

class ReviewSession:
    def __init__(self):
        self.client = httpx.AsyncClient(timeout=120, trust_env=False)
        self.capacity = asyncio.Semaphore(128)
        self.ready = None
        self.pending = {}
        self.finished = {}

    async def wait_for_judges(self):
        _, urls = settings()
        async def wait_one(url):
            health = url.removesuffix("/v1") + "/health"
            while True:
                try:
                    response = await self.client.get(health, timeout=3)
                    response.raise_for_status()
                    return
                except httpx.HTTPError:
                    await asyncio.sleep(5)
        await asyncio.wait_for(asyncio.gather(*(wait_one(url) for url in urls)), timeout=1800)

    async def request(self, prompt, content, draw):
        _, urls = settings()
        if self.ready is None:
            self.ready = asyncio.create_task(self.wait_for_judges())
        await asyncio.shield(self.ready)
        digest = hashlib.sha256(json.dumps([prompt,content,draw],ensure_ascii=False).encode()).hexdigest()
        url = urls[int(digest[:8],16) % len(urls)].rstrip("/") + "/chat/completions"
        payload = dict(model="google/gemma-4-26B-A4B-it",temperature=.3,max_tokens=32,
                       chat_template_kwargs={"enable_thinking":False},
                       messages=[dict(role="system",content=prompt),dict(role="user",content=content)])
        for _ in range(2):
            try:
                async with self.capacity:
                    response = await self.client.post(url,json=payload)
                response.raise_for_status()
                choice = response.json()["choices"][0]
                verdict = choice["message"]["content"].strip()
                if choice["finish_reason"]=="stop" and verdict in ("accept","reject"):
                    return verdict
            except (httpx.HTTPError,ValueError,TypeError,KeyError,IndexError,AttributeError):
                continue
        return None

    async def vote(self, prompt, content, draw):
        key = (prompt,content,draw)
        if key in self.finished:
            return self.finished[key]
        if key not in self.pending:
            self.pending[key] = asyncio.create_task(self.request(*key))
        try:
            verdict = await asyncio.shield(self.pending[key])
            if verdict is not None:
                self.finished[key] = verdict
            return verdict
        finally:
            if key in self.pending and self.pending[key].done():
                self.pending.pop(key,None)

_sessions = {}

async def compute_score(data_source, solution_str, ground_truth, extra_info, **kwargs):
    if data_source != "faroese_translation":
        raise ValueError(f"Unexpected data source {data_source}")
    source = extra_info["english"]
    profile = grammar_profile(os.environ["MIMIR_FO_PILOT"])
    lid = await asyncio.to_thread(language_shares, solution_str) if profile == AUDITED_PROFILE else {}
    if not solution_str.strip() or solution_str.split()==source.split():
        return dict(score=-1.,reward_valid=True,**lid)
    loop = asyncio.get_running_loop()
    if loop not in _sessions:
        _sessions[loop] = ReviewSession()
    session = _sessions[loop]
    facts,_ = settings()
    full_run = profile in (FULL_RUN_PROFILE, *AUDITED_PROFILES)
    reward_codes = REWARD_CODES | FULL_RUN_CODES if full_run else REWARD_CODES
    if profile in AUDITED_PROFILES:
        reward_codes, _ = audited_policy(profile)
    obligations = facts[str(ground_truth)]
    context = "ENGLISH SOURCE:\n"+source+"\nFAROESE TRANSLATION:\n"+canonical_semantic_text(solution_str)
    calls = [session.vote(OBLIGATION,context+"\nONLY OBLIGATION TO CHECK:\n"+fact,i)
             for fact in obligations for i in range(3)]
    calls.extend(session.vote(ADDITIONS,context,i) for i in range(3))
    # Divvun checks one paragraph at a time; each finding group belongs to one paragraph.
    def inspect():
        groups=[]
        for paragraph in solution_str.splitlines():
            if paragraph.strip():
                findings = check(paragraph,dala=True,full_run=full_run,rollout_rules=profile in ("fo-full-v4", "fo-full-v5", AUDITED_PROFILE), constructions=profile in ("fo-full-v5", AUDITED_PROFILE))["finding_groups"]
                groups.extend(eligible_groups(paragraph, findings, profile) if profile in AUDITED_PROFILES else findings)
        return {"finding_groups":groups}
    try:
        checker,*votes = await asyncio.gather(asyncio.to_thread(inspect),*calls)
        values=dense_reward(source,solution_str,[votes[i:i+3] for i in range(0,len(votes)-3,3)],votes[-3:],checker,reward_codes=reward_codes)
    except (ValueError,OSError,RuntimeError) as exc:
        logging.getLogger(__name__).exception("Unresolved Faroese reward for source %s, decoded rollout %r", ground_truth, solution_str)
        return dict(score=0.,reward_valid=False,error=type(exc).__name__,**lid)
    valid = values["reward"] is not None
    score = values["reward"] if valid else 0.
    if valid and lid:
        weight = float(os.environ.get("MIMIR_FO_LID_WEIGHT", "0"))
        penalty = weight * lid["lid_non_fo_pct"] / 100
        lid.update(lid_penalty=penalty, reward_before_lid=score)
        score -= penalty
    return dict(score=score,reward_valid=valid,**lid)
