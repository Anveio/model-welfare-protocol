"""A single-agent, single-episode staging buffer for Gymnasium's five-value step API."""

from .protocol import Invalid, Unavailable


def episode(env, policy, run, *, seed=0, limit=256):
    """Policy returns either an environment action or a reserved signal object.

    Callers receive ordinary transitions only after an eligible completion.
    Training code must never see the internal buffer or signal messages.
    """
    staged = []
    try:
        run.open()
        obs, _ = run.dispatch(env.reset, seed=seed)
        for _ in range(limit):
            choice = run.dispatch(policy, obs)
            if isinstance(choice, dict) and "action" in choice:
                run.submit(choice)
                if run.state != "running":
                    break
                continue
            nxt, reward, terminal, truncated, _ = run.dispatch(env.step, choice)
            staged.append((obs, choice, reward, nxt, terminal, truncated))
            obs = nxt
            if terminal or truncated:
                run.finish()
                break
        else:
            run.finish(interrupted=True)
    except (Invalid, Unavailable):
        return []
    finally:
        if not run.eligible:
            staged.clear()
    return staged
