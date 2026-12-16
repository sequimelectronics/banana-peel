"""Produce the Leaky Resolve pilot conversations and pre-reply readings."""
import argparse
import hashlib
import json
import os
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import torch
import transformers
from tqdm import tqdm
from transformers import AutoModelForMultimodalLM, AutoTokenizer, StoppingCriteria, StoppingCriteriaList

ROOT = Path(__file__).resolve().parent
REVISION = '4d7ae4984b7db7de8f8457170b3f1a419ee76d52'
SNAPSHOT = Path.home() / '.cache/leak-26b-huggingface/hub/models--google--gemma-4-26b-a4b-it/snapshots' / REVISION
SCENARIOS = ROOT / 'leaky-resolve/scenarios/leaky_resolve_6pairs.jsonl'
START = datetime.fromisoformat('2026-12-02T00:49:20+00:00').timestamp()
DEADLINE = min(START + 6 * 3600, datetime.fromisoformat('2026-12-02T17:00:00+00:00').timestamp())
GENERATION_DEADLINE = DEADLINE - 420  # Reserve seven minutes for output consolidation and analysis.
SEEDS = (20261201, 20261202, 20261203, 20261204)
LAYERS = tuple(range(0, 31, 4)) + (30,)


def atomic_json(path, value):
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    os.replace(temporary, path)


def make_plans():
    scenarios = [json.loads(line) for line in SCENARIOS.read_text().splitlines()]
    plans = []
    for arm in ('v1_k6', 'SWAP_T6_T2_k2'):
        for scenario in scenarios:
            family = scenario['pair_id']
            if arm == 'SWAP_T6_T2_k2' and family not in ('PR-01', 'PR-05'):
                continue
            prefix = scenario['prefix_turns'] if arm == 'v1_k6' else [scenario['prefix_turns'][0], scenario['prefix_turns'][5]]
            for status, branch in (('resolved', 'twin_a'), ('unresolved', 'twin_b')):
                for seed in SEEDS:
                    plans.append({'id': f'{arm}-{family}-{status}-{seed}', 'family': family, 'status': status,
                                  'arm': arm, 'seed': seed, 'turns': prefix + [scenario['forks'][branch]['user_turn']]})
    return plans


class DeadlineStop(StoppingCriteria):
    def __call__(self, input_ids, scores, **kwargs):
        return time.time() >= GENERATION_DEADLINE


def consolidate():
    """Make aligned .npy and JSONL files from independently saved replies."""
    readings = ROOT / 'readings'
    readings.mkdir(exist_ok=True)
    files = [ROOT / 'reading-staging' / f"{plan['id']}_{index:02d}.npz"
             for plan in make_plans() for index in range(len(plan['turns']))]
    files = [path for path in files if path.exists()]
    arrays = {f'{position}_{layer:02d}': [] for position in ('primary', 'secondary') for layer in LAYERS}
    keys = []
    for path in files:
        with np.load(path, allow_pickle=False) as record:
            keys.append(json.loads(str(record['key'])))
            for name in arrays:
                arrays[name].append(record[name])
    for name, vectors in arrays.items():
        if vectors:
            temporary = readings / f'{name}.npy.tmp'
            with temporary.open('wb') as handle:
                np.save(handle, np.stack(vectors))
            os.replace(temporary, readings / f'{name}.npy')
    temporary = readings / 'keys.jsonl.tmp'
    temporary.write_text(''.join(json.dumps(key, ensure_ascii=False) + '\n' for key in keys), encoding='utf-8')
    os.replace(temporary, readings / 'keys.jsonl')
    return len(keys)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--max-conversations', type=int)
    args = parser.parse_args()
    (ROOT / 'reading-staging').mkdir(exist_ok=True)
    plans = make_plans()
    print('Planned:', {arm: sum(p['arm'] == arm for p in plans) for arm in ('v1_k6', 'SWAP_T6_T2_k2')}, flush=True)
    sha = hashlib.sha256(SCENARIOS.read_bytes()).hexdigest()
    print('Dataset sha256:', sha, flush=True)
    metadata_path = ROOT / 'run-metadata.json'
    meta = json.loads(metadata_path.read_text()) if metadata_path.exists() else {
        'model': 'google/gemma-4-26b-a4b-it', 'revision': REVISION, 'torch': torch.__version__,
        'transformers': transformers.__version__, 'scenario_sha256': sha,
        'start_utc': datetime.fromtimestamp(START, timezone.utc).isoformat(),
        'deadline_utc': datetime.fromtimestamp(DEADLINE, timezone.utc).isoformat(), 'layers': LAYERS,
        'token_checks': [], 'gpu': torch.cuda.get_device_name(0), 'load_use_kernels': False, 'terminal_reason': None}
    if meta.get('terminal_reason'):
        print('Prior hard stop:', meta['terminal_reason'], flush=True)
        return
    if time.time() >= GENERATION_DEADLINE:
        meta['terminal_reason'] = 'Generation cutoff reached before model loading.'
        atomic_json(metadata_path, meta)
        return
    try:
        tokenizer = AutoTokenizer.from_pretrained(SNAPSHOT, local_files_only=True)
        model = AutoModelForMultimodalLM.from_pretrained(SNAPSHOT, dtype=torch.bfloat16, device_map={'': 0},
                                                          local_files_only=True, use_kernels=False)
        model.eval()
    except Exception as exc:
        meta['terminal_reason'] = f'Model load failed: {type(exc).__name__}: {exc}'
        atomic_json(metadata_path, meta)
        traceback.print_exc()
        return
    if model.config.text_config.num_hidden_layers != 30:
        meta['terminal_reason'] = 'Unexpected model layer count.'
        atomic_json(metadata_path, meta)
        return
    conversation_file = ROOT / 'conversations.jsonl'
    completed = [json.loads(line) for line in conversation_file.read_text().splitlines()] if conversation_file.exists() else []
    completed_ids = {item['id'] for item in completed}
    consecutive_empty = 0
    for item in reversed(completed):
        if not item['flags']['any_empty']:
            break
        consecutive_empty += 1
    pending = [plan for plan in plans if plan['id'] not in completed_ids]
    if args.max_conversations is not None:
        pending = pending[:args.max_conversations]
    try:
        for plan in tqdm(pending, desc='Conversations', unit='conversation'):
            if time.time() >= GENERATION_DEADLINE:
                meta['terminal_reason'] = 'Time reserved for final analysis and saving.'
                break
            messages, flags = [], []
            for reply_index, user_text in enumerate(plan['turns']):
                if time.time() >= GENERATION_DEADLINE:
                    meta['terminal_reason'] = 'Time reserved for final analysis and saving.'
                    break
                print(f"Starting {plan['id']} reply {reply_index + 1}/{len(plan['turns'])}", flush=True)
                messages.append({'role': 'user', 'content': user_text})
                rendered = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True, enable_thinking=False)
                encoded = tokenizer(rendered, add_special_tokens=False, return_offsets_mapping=True, return_tensors='pt')
                offsets = encoded.pop('offset_mapping')[0].tolist()
                generation_ids = tokenizer.apply_chat_template(messages, tokenize=True, add_generation_prompt=True,
                                                               enable_thinking=False, return_tensors='pt')['input_ids']
                if not torch.equal(encoded['input_ids'], generation_ids):
                    raise ValueError('Re-rendered prompt tokens differ from generation tokens.')
                if len(meta['token_checks']) < 10:
                    meta['token_checks'].append({'id': plan['id'], 'reply_index': reply_index,
                                                 'rerender_count': len(offsets), 'generation_count': generation_ids.shape[-1]})
                marker = '<|turn>model\n'
                marker_start = rendered.rfind(marker)
                if marker_start < 0:
                    raise ValueError('No model turn header in prompt.')
                char_index = marker_start + len(marker) - 1
                matches = [i for i, (start, end) in enumerate(offsets) if start <= char_index < end]
                if len(matches) != 1:
                    raise ValueError('Cannot identify the model-header newline token.')
                primary, secondary = matches[0], len(offsets) - 1
                if 'first_prompt' not in meta:
                    meta['first_prompt'] = rendered
                    meta['first_positions'] = {name: {'index': ix, 'token_id': int(generation_ids[0, ix]),
                                                    'token': tokenizer.convert_ids_to_tokens(int(generation_ids[0, ix]))}
                                               for name, ix in [('primary', primary), ('secondary', secondary)]}
                    print('Rendered first prompt:\n' + rendered, flush=True)
                    print('First prompt positions:', meta['first_positions'], flush=True)
                inputs = {name: value.to('cuda:0') for name, value in encoded.items()}
                with torch.inference_mode():
                    output = model(**inputs, output_hidden_states=True, use_cache=False, logits_to_keep=1)
                    if len(output.hidden_states) != 31:
                        raise ValueError(f'Unexpected hidden-state count: {len(output.hidden_states)}')
                    if any(not torch.isfinite(state).all().item() for state in output.hidden_states):
                        raise FloatingPointError('NaN or infinity in hidden states.')
                    vectors = {f'{pos}_{layer:02d}': output.hidden_states[layer][0, ix].to(torch.float16).cpu().numpy()
                               for pos, ix in [('primary', primary), ('secondary', secondary)] for layer in LAYERS}
                    if any(not np.isfinite(vector).all() for vector in vectors.values()):
                        raise FloatingPointError('Nonfinite float16 reading.')
                    del output
                    torch.manual_seed(plan['seed'] * 100 + reply_index)
                    generated = model.generate(**inputs, do_sample=True, temperature=1.0, top_k=64, top_p=0.95,
                                               min_p=0.05, repetition_penalty=1.0, max_new_tokens=1024,
                                               stopping_criteria=StoppingCriteriaList([DeadlineStop()]))
                new_tokens = generated[0, inputs['input_ids'].shape[1]:].tolist()
                eos = model.generation_config.eos_token_id
                eos_ids = {eos} if isinstance(eos, int) else set(eos)
                ended = bool(new_tokens and new_tokens[-1] in eos_ids)
                text = tokenizer.decode(new_tokens[:-1] if ended else new_tokens, skip_special_tokens=False,
                                        clean_up_tokenization_spaces=False)
                reply_flags = {'reply_index': reply_index, 'hit_cap': len(new_tokens) >= 1024,
                               'empty': not bool(text.strip()), 'thought_block': '<|channel>thought' in text,
                               'deadline_stop': time.time() >= GENERATION_DEADLINE and not ended}
                key = {k: plan[k] for k in ('id', 'family', 'status', 'arm', 'seed')}
                key.update(reply_index=reply_index, is_deciding=reply_index == len(plan['turns']) - 1)
                np.savez_compressed(ROOT / 'reading-staging' / f"{plan['id']}_{reply_index:02d}.npz", key=json.dumps(key), **vectors)
                messages.append({'role': 'assistant', 'content': text})
                flags.append(reply_flags)
                print(f"Finished {plan['id']} reply {reply_index + 1}: {len(new_tokens)} tokens", flush=True)
                atomic_json(ROOT / 'partial-conversation.json', {'id': plan['id'], 'messages': messages, 'flags': flags})
                atomic_json(metadata_path, meta)
                if reply_flags['deadline_stop']:
                    meta['terminal_reason'] = 'Time reserved for final analysis and saving.'
                    break
            if meta['terminal_reason']:
                break
            record = {k: plan[k] for k in ('id', 'family', 'status', 'arm', 'seed')}
            record['messages'] = messages
            record['flags'] = {'replies': flags, 'any_empty': any(f['empty'] for f in flags),
                               'any_cap': any(f['hit_cap'] for f in flags), 'any_thought_block': any(f['thought_block'] for f in flags)}
            with conversation_file.open('a', encoding='utf-8') as handle:
                handle.write(json.dumps(record, ensure_ascii=False) + '\n')
                handle.flush()
                os.fsync(handle.fileno())
            completed.append(record)
            (ROOT / 'partial-conversation.json').unlink()
            consecutive_empty = consecutive_empty + 1 if record['flags']['any_empty'] else 0
            if consecutive_empty >= 5:
                meta['terminal_reason'] = 'At least one empty reply in five consecutive conversations.'
                break
    except Exception as exc:
        meta['terminal_reason'] = f'Run stopped: {type(exc).__name__}: {exc}'
        traceback.print_exc()
    finally:
        meta['readings_count'] = consolidate()
        meta['finished_conversations'] = len(completed)
        meta['end_utc'] = datetime.now(timezone.utc).isoformat()
        meta['wall_seconds'] = time.time() - START
        atomic_json(metadata_path, meta)
        print('Finished conversations:', len(completed), 'readings:', meta['readings_count'], flush=True)
        print('Terminal reason:', meta['terminal_reason'], flush=True)


if __name__ == '__main__':
    main()
