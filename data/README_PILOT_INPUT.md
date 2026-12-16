# Pilot input for the layer-state reads

Two files, for the pilot read reported in the paper (384 rows, read 2026-12-01).

- `geometry_of_a_leak_pilot_v1_12b_conversations.jsonl`: the 64 pilot conversations.
- `leak_pilot_items_ids.txt`: the exact token ids the reader was given, one row per turn that was read. Each line is
  `key|turn id id ...`: the conversation's key, a bar, the turn index counted from 0, then the token ids separated by
  spaces. The ids are the conversation up to that turn, rendered with the model's own chat template and tokenized by
  the model's tokenizer (Gemma 4 12B). Every row ends at the read point (token id 101).

Counts, from the file itself: 384 rows over 64 keys. 48 keys beginning `GL-v1_k6-` have 7 rows each (336 rows); 16 keys
beginning `GL-SWAP_k2-` have 3 rows each (48 rows). Rows run from 67 to 3,559 token ids.

The reader program and the main-run token ids are in the `engine_12b/` folder of the Plato's Tell repository. The two
files above are what the pilot adds. Their sha256 hashes are printed in the paper's list of pinned files.
