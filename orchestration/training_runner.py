from __future__ import annotations

from agents.llm.base import LLMProvider
from learning.improvement_log import ImprovementLogger
from learning.policy_store import PolicyStore
from news.providers.base import NewsProvider
from orchestration.config import TrainingConfig
from orchestration.preflight import run_preflight
from orchestration.round_runner import run_training_round
from orchestration.run_state import RunState, RunStateStore


class TrainingRunner:
    def __init__(
        self,
        config: TrainingConfig,
        news_provider: NewsProvider,
        creator_llm: LLMProvider,
        player_llm: LLMProvider,
    ) -> None:
        self.config = config
        self.news_provider = news_provider
        self.creator_llm = creator_llm
        self.player_llm = player_llm

    def run(self, resume: bool = False) -> RunState:
        pre = run_preflight(production_mode=self.config.production_mode)
        if not pre.passed:
            raise RuntimeError(
                f"Preflight failed (blocked={pre.blocked}, missing_env={pre.missing_env_vars}, errors={pre.errors})"
            )

        policy_store = PolicyStore(self.config.policy_path)
        logger = ImprovementLogger(self.config.improvement_log_path)
        state_store = RunStateStore(self.config.run_state_path)

        cfg_hash = self.config.config_hash()
        state = state_store.load() if resume else None
        if state is not None and state.config_hash != cfg_hash:
            raise RuntimeError("Cannot resume: configuration hash mismatch")
        if state is None:
            state = RunState(run_id=self.config.run_id, config_hash=cfg_hash)

        for idx, news_date in enumerate(self.config.training_dates, start=1):
            if idx in state.completed_rounds:
                continue
            puzzle, _, updated_policy = run_training_round(
                round_num=idx,
                news_date=news_date,
                news_provider=self.news_provider,
                creator_llm=self.creator_llm,
                player_llm=self.player_llm,
                policy_store=policy_store,
                logger=logger,
                output_dir=self.config.output_dir,
                max_grid_search_nodes=self.config.max_grid_search_nodes,
                production_mode=self.config.production_mode,
            )
            state.completed_rounds.append(idx)
            state.puzzle_paths[idx] = str(self.config.output_dir / f"{puzzle.puzzle_id}.json")
            state.policy_revisions[idx] = updated_policy.metadata.revision
            state_store.save(state)

        return state
