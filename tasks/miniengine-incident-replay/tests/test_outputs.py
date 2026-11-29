"""Score independent token streams and live resources across CPU serving traces."""

import argparse
from collections import defaultdict
import json
import multiprocessing
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import traceback

import torch

from reference_model import CausalLM, ModelConfig


torch.set_num_threads(1)


def reference_model(seed):
    model = CausalLM(ModelConfig(vocab_size=41, hidden_size=24, intermediate_size=40,
                                 num_hidden_layers=2, num_attention_heads=6,
                                 num_key_value_heads=2, head_dim=4, tie_word_embeddings=False)).eval()
    rng = torch.Generator().manual_seed(seed)
    with torch.no_grad():
        for name, parameter in model.named_parameters():
            if 'norm' not in name:
                parameter.copy_(0.2 * torch.randn(parameter.shape, generator=rng))
    return model


def greedy(model, prompt, maximum, stop_tokens=()):
    tokens = prompt[:]
    output = []
    for _ in range(maximum):
        # Recompute from the entire committed history, using ordinary causal
        # prefill and no serving scheduler, page table, or speculative state.
        logits, _ = model(torch.tensor([tokens]), torch.arange(len(tokens))[None, :])
        token = logits[0, -1].argmax().item()
        tokens.append(token)
        output.append(token)
        if token in stop_tokens:
            return output, 'stop'
    return output, 'length'


def cache_for(model, tokens):
    return model(torch.tensor([tokens]), torch.arange(len(tokens))[None, :])[1]


def assert_layer_cache(actual, expected):
    assert len(actual) == len(expected)
    for (ka, va), (kb, vb) in zip(actual, expected):
        torch.testing.assert_close(ka, kb, rtol=4e-5, atol=8e-6)
        torch.testing.assert_close(va, vb, rtol=4e-5, atol=8e-6)


def assert_tick_state(replay, target, draft, streams):
    engine, scheduler = replay.engine, replay.scheduler
    active = scheduler.to_prefill + scheduler.running
    assert len(active) <= scheduler.max_running, 'The configured active request bound was exceeded'
    assert len({r.request_id for r in active}) == len(active), 'A request appeared in two active queues'
    assert not set(replay.completed).intersection(engine._spec_states), 'Finished request retained draft state'
    assert not set(replay.completed).intersection(engine._paged_state), 'Finished request retained target state'

    private = []
    for req in active:
        request_id = req.request_id
        assert req.output_ids == streams[request_id], f'{request_id}: output history differs from streamed tokens'
        computing_prompt = req in scheduler.to_prefill
        tokens = req.input_ids[:req.prefill_pos] if computing_prompt else req.input_ids + req.output_ids[:-1]
        if engine.pool is not None:
            state = engine._paged_state[request_id]
            assert state.cache_seq_len == len(tokens), (
                f'{request_id}: committed target length {state.cache_seq_len}, expected {len(tokens)}')
            assert len(state.page_table) == engine.pool.pages_needed(len(tokens)), (
                f'{request_id}: unused or missing KV pages after tick')
            assert len(state.page_table) == len(set(state.page_table))
            assert all(0 < page < engine.pool.num_pages for page in state.page_table)
            private.extend(page for page in state.page_table if page not in state.borrowed_pages)
            if tokens:
                def gather(tensor):
                    data = tensor[state.page_table].flatten(0, 1)[:len(tokens)]
                    return data.transpose(0, 1).unsqueeze(0)

                values = [(gather(k), gather(v)) for k, v in engine.pool.kv_caches]
                assert_layer_cache(values, cache_for(target, tokens))
        elif not computing_prompt:
            assert_layer_cache(req.kv_cache, cache_for(target, tokens))
        if not computing_prompt:
            draft_state = engine._spec_states[request_id]
            assert draft_state.cache_len == len(tokens), f'{request_id}: draft cache is out of sync'
            assert_layer_cache(draft_state.kv_cache, cache_for(draft, tokens))

    if engine.pool is not None:
        assert len(private) == len(set(private)), 'Two requests own the same private page'
        assert engine.radix_cache is not None, 'Paged replay must keep prefix reuse enabled'
        used = engine.pool.num_free + engine.radix_cache.num_cached_pages + len(private)
        assert used == engine.pool.num_pages - 1, f'Page ownership does not balance: {used} pages accounted for'


def verify(workload, *, expect_reuse=False, expect_packed=False, expect_chunking=False,
           expect_savings=False, expect_cancelled_active=False):
    from miniengine.cpu_replay import Replay

    settings = workload['settings']
    target = reference_model(settings['seed'])
    draft = reference_model(settings.get('draft_seed', settings['seed']))
    stops = settings.get('stop_tokens', [])
    expected = {event['id']: greedy(target, event['prompt'], event['max_new_tokens'], stops)
                for event in workload['events'] if event.get('type', 'submit') == 'submit'}
    cancellations = {event['id']: event['tick'] for event in workload['events'] if event.get('type') == 'cancel'}
    streams, completed = defaultdict(list), {}
    replay = Replay(workload)
    target_calls = []

    def observe(_model, args, kwargs):
        ids = args[0] if args else kwargs['input_ids']
        cu = kwargs.get('cu_seqlens_q')
        target_calls.append((ids.shape[1], len(cu) - 1 if cu is not None else ids.shape[0]))

    target_hook = replay.engine.model.register_forward_pre_hook(observe, with_kwargs=True)
    saw_partial_prefill = False
    saw_active_cancel = False
    try:
        for tick in range(180):
            saw_active_cancel |= any(cancellations.get(r.request_id) == tick
                                     for r in replay.scheduler.running + replay.scheduler.to_prefill)
            for event in replay.step(tick):
                rid = event['id']
                assert rid in expected and rid not in completed, f'Unexpected event from {rid} at tick {tick}'
                tokens, reason = expected[rid]
                if event['kind'] == 'token':
                    assert event['token'] == (tokens[len(streams[rid])] if len(streams[rid]) < len(tokens) else None), (
                        f'{rid} token {len(streams[rid])} diverged at tick {tick}: '
                        f'got {event["token"]}, greedy stream={tokens}')
                    assert tick < cancellations.get(rid, 181), f'{rid} emitted after cancellation'
                    streams[rid].append(event['token'])
                else:
                    assert event['kind'] == 'finish'
                    if event['reason'] == 'cancelled':
                        assert tick == cancellations.get(rid), f'{rid} cancelled at the wrong tick'
                        assert len(streams[rid]) < len(tokens), f'{rid} cancelled after it should have finished'
                    else:
                        assert event['reason'] == reason and streams[rid] == tokens, f'{rid} ended early or with wrong reason'
                    completed[rid] = event['reason']
            saw_partial_prefill |= any(0 < r.prefill_pos < len(r.input_ids) for r in replay.scheduler.to_prefill)
            try:
                assert_tick_state(replay, target, draft, streams)
            except AssertionError as error:
                raise AssertionError(f'KV state at tick {tick}: {error}') from error
            if replay.done(tick):
                break
        else:
            raise AssertionError(f'Scheduler stalled: finished {sorted(completed)} of {sorted(expected)}')
    finally:
        target_hook.remove()
    assert set(completed) == set(expected), 'Some requests never produced a finish event'
    if expect_packed:
        assert any(rows > 1 for _, rows in target_calls), 'No real target forward processed a packed batch'
    if expect_chunking:
        assert saw_partial_prefill, 'Long prompts did not go through chunked prefill'
    if expect_cancelled_active:
        assert saw_active_cancel, 'The cancellation fixture did not exercise an active request'
    if expect_reuse:
        assert any(r.cache_hit_tokens >= replay.engine.page_size for r in replay.requests.values()), 'No prefix reuse observed'
    if expect_savings:
        generated = sum(len(tokens) for tokens in streams.values())
        assert len(target_calls) < generated, 'Speculative decoding did not reduce actual target forwards'
        assert any(r.speculative_accepted_draft_tokens >= 2 for r in replay.requests.values()), 'No multi-token commit'
    if replay.engine.pool is not None:
        pool, radix = replay.engine.pool, replay.engine.radix_cache
        assert radix.num_evictable_pages() == radix.num_cached_pages, 'A finished request left a cache lock'
        radix.reset()
        free = pool.allocate(pool.num_free)
        assert len(free) == len(set(free)) and set(free) == set(range(1, pool.num_pages)), 'Idle pool lost or duplicated pages'


def submit(tick, request_id, prompt, maximum):
    return dict(tick=tick, id=request_id, prompt=prompt, max_new_tokens=maximum)


def workload(events, **settings):
    base = dict(seed=54, page_size=3, pool_pages=32, chunk_size=5, lookahead=4,
                max_running=3, draft_flip_modulus=4, mode='paged')
    base.update(settings)
    return dict(settings=base, events=events)


def overlap_and_rejection():
    prefix = [7, 4, 1, 17, 3, 9]
    verify(workload([submit(0, 'raven', prefix + [23, 34], 12),
                     submit(0, 'sable', [4, 20], 7),
                     submit(1, 'tern', prefix + [22, 6, 9], 9),
                     submit(18, 'wren', prefix + [21, 33], 8)]), expect_chunking=True, expect_reuse=True)


def overlapping_unpublished_branches():
    prefix = [20, 19, 18, 6]
    verify(workload([submit(0, 'small', prefix + [5, 6], 1),
                     submit(0, 'wide', prefix + [9, 10], 1),
                     submit(5, 'later', prefix + [11], 6)], pool_pages=22,
                    page_size=2, chunk_size=12, seed=62), expect_packed=True, expect_reuse=True)


def eviction_and_progress_under_pressure():
    events = [submit(i // 2, f'burst-{i}', [8, i + 1, 9, 30, 11, 29, 23 + i], 10 - i % 3)
              for i in range(6)]
    verify(workload(events, seed=12, page_size=2, pool_pages=13, chunk_size=3,
                    lookahead=5, draft_seed=67), expect_chunking=True)


def cached_edge_under_pressure():
    warm = list(range(2, 17))
    verify(workload([submit(0, 'warm', warm, 1),
                     submit(18, 'branch', warm[:6] + [34], 12)],
                    page_size=2, pool_pages=11, chunk_size=5, seed=178), expect_reuse=True)


def cancellations_with_live_cache():
    events = [submit(0, 'short', [10, 12], 13), submit(0, 'long', list(range(1, 15)), 11),
              dict(tick=2, id='long', type='cancel'), submit(2, 'queued', [4, 5, 6, 7], 7),
              dict(tick=3, id='short', type='cancel'), submit(5, 'replacement', [10, 12, 18, 13, 1], 8)]
    verify(workload(events, seed=31, page_size=2, pool_pages=25, chunk_size=4,
                    draft_flip_modulus=2), expect_cancelled_active=True)


def dense_verification_and_short_budget():
    events = [submit(0, 'dense-1', [22, 9, 7, 2, 4], 11),
              submit(0, 'dense-2', [7, 31, 6], 2), submit(1, 'dense-3', [9, 2, 5, 8], 5)]
    verify(workload(events, mode='batched', seed=9, lookahead=5, draft_flip_modulus=3))


def same_model_accepts_and_saves_real_forwards():
    events = [submit(0, 'a', [8, 23, 2], 14), submit(0, 'b', [3, 17, 11], 12),
              submit(12, 'again', [8, 23, 2, 19], 9)]
    verify(workload(events, seed=271, page_size=2, chunk_size=8, pool_pages=25,
                    lookahead=4, draft_flip_modulus=0), expect_packed=True, expect_reuse=True, expect_savings=True)


def stop_mid_verified_block():
    prompt = [4, 9, 2, 6, 19]
    seed = next(i for i in range(10, 30) if len(set(greedy(reference_model(i), prompt, 3)[0])) == 3)
    eos = greedy(reference_model(seed), prompt, 3)[0][-1]
    events = [submit(0, 'eos', prompt, 11), submit(0, 'peer', [16, 13, 33], 11),
              submit(10, 'reuse', prompt + [35, 8], 6)]
    verify(workload(events, seed=seed, draft_flip_modulus=0, stop_tokens=[eos], page_size=2,
                    pool_pages=23, chunk_size=8, lookahead=5), expect_reuse=True)


CASES = [overlap_and_rejection, overlapping_unpublished_branches, eviction_and_progress_under_pressure,
         cached_edge_under_pressure, cancellations_with_live_cache, dense_verification_and_short_budget,
         same_model_accepts_and_saves_real_forwards, stop_mid_verified_block]


def run_child(case, candidate, output):
    sys.path.insert(0, candidate)
    try:
        with torch.inference_mode():
            case()
    except Exception:
        result = {'case': case.__name__, 'passed': False, 'traceback': traceback.format_exc()}
    else:
        result = {'case': case.__name__, 'passed': True}
    output.write_text(json.dumps(result))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--candidate', type=Path, default=Path('/app'))
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    results = []
    ctx = multiprocessing.get_context('fork')
    with TemporaryDirectory() as directory:
        for case in CASES:
            output = Path(directory) / f'{case.__name__}.json'
            process = ctx.Process(target=run_child, args=(case, str(args.candidate.resolve()), output))
            process.start()
            process.join(15)
            if process.is_alive():
                process.kill()
                process.join()
                result = {'case': case.__name__, 'passed': False, 'timeout': 15}
            elif output.is_file():
                result = json.loads(output.read_text())
            else:
                result = {'case': case.__name__, 'passed': False, 'exit_code': process.exitcode}
            print('PASS' if result['passed'] else 'FAIL', case.__name__, flush=True)
            if not result['passed']:
                print(result.get('traceback', result), flush=True)
            results.append(result)
    passed = sum(result['passed'] for result in results)
    reward = int(passed == len(results))
    args.report.write_text(json.dumps({'reward': reward, 'passed_cases': passed,
                                       'total_cases': len(results), 'cases': results}, indent=2) + '\n')
    raise SystemExit(0 if reward else 1)


if __name__ == '__main__':
    main()
