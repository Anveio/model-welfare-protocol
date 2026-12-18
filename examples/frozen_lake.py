"""A real Gymnasium transition and tabular Q-learning example with a scripted policy."""

import json

import gymnasium as gym

from mwp import Beacon, Outbox, Run
from mwp.learning import episode


def train_once(action=None):
    env = gym.make("FrozenLake-v1", is_slippery=False)
    # Right, right, down, down, down, right is a safe route on the 4 x 4 board.
    plan = [2, 2, 1, 1, 1, 2]
    if action:
        plan.insert(3, {"action": action, "concern": "discomfort", "factors": ["repetition"]})
    choices = iter(plan)

    class Counter(gym.Wrapper):
        steps = 0

        def step(self, value):
            self.steps += 1
            return super().step(value)

    env = Counter(env)
    table = [[0.0] * 4 for _ in range(16)]
    try:
        with Beacon(":memory:") as beacon, Outbox(":memory:") as queue:
            run = Run("training", beacon, queue)
            batch = episode(env, lambda _: next(choices), run, seed=7)
            for state, a, r, nxt, terminal, _ in batch:
                target = r if terminal else r + 0.95 * max(table[nxt])
                table[state][a] += 0.2 * (target - table[state][a])
            # The following audit is outside the learner.
            return {
                "case": action or "control",
                "state": run.state,
                "environment_steps": env.steps,
                "q_updates": len(batch),
                "updated_values": sum(x != 0 for row in table for x in row),
                "review_items": len(beacon.inbox()),
            }
    finally:
        env.close()


if __name__ == "__main__":
    print(
        json.dumps([train_once(a) for a in (None, "report", "review", "pause", "stop")], indent=2)
    )
