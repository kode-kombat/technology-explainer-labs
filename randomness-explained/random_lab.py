"""Original deterministic replay lab. Python standard library; no network or credentials."""
import json
import platform
import random
import secrets

SEED = 2026

def draws(generator, count=6):
    return [generator.randrange(100) for _ in range(count)]

def toy_step(state):
    """Tiny educational generator; not Python Random and not for security."""
    if not isinstance(state, int) or not 0 <= state < 16:
        raise ValueError('state must be an integer from 0 through 15')
    return (5 * state + 1) % 16

def main():
    first = draws(random.Random(SEED))
    repeat = draws(random.Random(SEED))
    assert first == repeat
    generator = random.Random(SEED)
    prefix = draws(generator, 3)
    saved = generator.getstate()
    continuation = draws(generator)
    generator.setstate(saved)
    replay = draws(generator)
    assert continuation == replay
    restart = draws(random.Random(SEED))
    assert restart != continuation  # This specific fixture, not a universal theorem.
    baseline = random.Random(SEED)
    extra = random.Random(SEED)
    extra.randrange(100)
    shifted = draws(extra)
    baseline_seven = draws(baseline, 7)
    assert shifted == baseline_seven[1:]
    state = 3
    cycle = []
    for _ in range(16):
        state = toy_step(state)
        cycle.append(state)
    assert cycle == [0, 1, 6, 15, 12, 13, 2, 11, 8, 9, 14, 7, 4, 5, 10, 3]
    assert len(set(cycle)) == 16 and toy_step(cycle[-1]) == cycle[0]
    assert toy_step(6) == 15
    sample = secrets.token_bytes(16)
    assert isinstance(sample, bytes) and len(sample) == 16
    print(json.dumps({
        'python': platform.python_version(), 'implementation': platform.python_implementation(),
        'seed': SEED, 'first': first, 'repeat': repeat,
        'prefix': prefix, 'continuation': continuation, 'restored': replay,
        'restart_from_seed': restart, 'extra_draw_sequence': shifted,
        'baseline_seven': baseline_seven, 'toy_start': 3, 'toy_cycle': cycle,
        'prediction_state_6': toy_step(6), 'secure_api_returned_bytes': len(sample),
        'security_quality_measured': False,
    }, indent=2))

if __name__ == '__main__':
    main()
