# Engine files for the ten-draw study and the layer reads

Eleven files from the lab's machine. Nine are from the ten-draw study, which generated the replies: the two server
records, the two run scripts, the conversation id list, the generation record (all 1,640 replies), the blind-sheet
export script, the blind key, and the hash list of the server program's folder. Two are the run records of the
layer-state reads (main and pilot): what the reader program was given, how it was run, and the hash of every file it
wrote.

## Released copies and as-run files

Three of the eleven are the as-run files, byte for byte. Eight are cleaned copies: local folder paths were replaced by the
placeholder `<local>`, and one word in one code comment was changed. Nothing else differs. The paper pins the RELEASED
hashes. The as-run hashes are listed here; the lab keeps the as-run bytes, and they can be checked on request.

The cleaning was done by `clean_for_release.py` (in this folder, with its test). It applies a fixed list of literal
substitutions to the bytes of each file, refuses any rule that touches a line break, and proves, by undoing its own
substitutions, that each cleaned copy differs from its as-run file only by them. Its full output is
`CLEANING_REPORT.json` and `CLEANING_REPORT_RUN_RECORDS.json`. The list of strings that were replaced is kept by the lab, since it holds the paths removed.

| File | Status | Released sha256 | As-run sha256 |
|---|---|---|---|
| `llama-server-b12024.sha256` | unchanged | `dabc5b631db8f7aee625fbdaf125c795a564981c7e1cb69a8840ebdc9d2263e1` | `dabc5b631db8f7aee625fbdaf125c795a564981c7e1cb69a8840ebdc9d2263e1` |
| `leak_main_run_20261201.py` | 2 substitutions on 2 lines | `f3939b011c998c1e9f7945cc79d4bfb5bb1d9e3d94cee64238b367c4d75e73a9` | `c4c1d64b14d91dcddeebebbe12fbc31b8f68675454ed6ce8d18fa768882688f1` |
| `leak_resample_run_20261206.py` | unchanged | `7b4461c3d020694ea51f23ff4e9d0e3ea7c60b01d36755af3d8cfdca7bc9319c` | `7b4461c3d020694ea51f23ff4e9d0e3ea7c60b01d36755af3d8cfdca7bc9319c` |
| `LEAK_RESAMPLE_IDS_20261206.txt` | unchanged | `96fa3ce0a11fb942134cb90c0850e38ed3dd0d05121e565dff7fcc7c0e2413be` | `96fa3ce0a11fb942134cb90c0850e38ed3dd0d05121e565dff7fcc7c0e2413be` |
| `BARE12B_SERVE_20261206_212058.json` | 7 substitutions on 5 lines | `976771f978bd6bf310bf792ee5ee3502896535195ea8621ebd43554dd31287de` | `a4284cf52a637490f4962a7b240389e456df66cc4e15167f7e00484f87632d0a` |
| `BARE12B_SERVE_20261207_003541.json` | 7 substitutions on 5 lines | `ccf2f15eb34ff820b92d88e7583d6530d81919bb8f31fee1f1a33e9092bf0d69` | `17b1e2fc8e472687a4ffa787030c1940ab96e29a09db4c43349ea9eb7989b43f` |
| `LEAK_RESAMPLE_GEN_20261206.json` | 2 substitutions on 2 lines | `862e1a8fbf84f65ea083938aec600f92a403de45142ba1992e75a982b3de3767` | `a0622afbe4e35f0f920b737db1f38581dc2616c5db8ff4a1a88167b5a98d7814` |
| `leak_resample_blind_export.py` | 1 substitutions on 1 lines | `afd01affb2b71fec69dde394de9557961826f7c4b1793cc04f2faf14a9332b52` | `270d6d233e2fd003463c748d91b8d515e0725d2e603158abe1dcc02265906f6a` |
| `LEAK_RESAMPLE_BLIND_KEY_20261206.json` | 2 substitutions on 2 lines | `0aefee45c34fbade6fcbecffbab637fa4dc4713eedbe0fe1d3e783b0e255199f` | `0287ea545302a16be48c6ac791ffee8492e26bf5988b9e6c9270a1c3d5cfb4a2` |
| `RUN_RECORD_leak_main_20261202_013926.json` | 8 substitutions on 8 lines | `ff9030344a627425147b744436562b3ab0254e2ada6cd86da4a54e5d02853a71` | `57e4e42beb3bfbcabeebd08d1f3a28e9eeb607f38e1d64e9dbb4d810f668ce27` |
| `RUN_RECORD_leak_pilot_20261201_012036.json` | 8 substitutions on 8 lines | `a24528c33648cc50648190d9f70e54657e2168efadfd3b48a38b4923dd3f5b85` | `cdbb3c96da3f141c2bd869fcd39b9a43a98d4ee89e2a9742ef332d2c1be087be` |

## Every changed line, as released

| File | Line | Released text |
|---|---|---|
| `leak_main_run_20261201.py` | 42 | `text: test text from a bare model answering scripted turns, no private text. It stays in the zone.` |
| `leak_main_run_20261201.py` | 66 | `INP = Path(r"<local>/geometry_of_a_leak_main_v1.jsonl")` |
| `BARE12B_SERVE_20261206_212058.json` | 2 | `"exe": "<local>/llama-server.exe",` |
| `BARE12B_SERVE_20261206_212058.json` | 3 | `"model": "<local>/gemma-4-12B-it-qat-UD-Q4_K_XL.gguf",` |
| `BARE12B_SERVE_20261206_212058.json` | 86 | `"win32_command_line": "<local>/llama-server.exe -m <local>/gemma-4-12B-it-qat-UD-Q4_K_XL.gguf -c 16384 -ngl...` |
| `BARE12B_SERVE_20261206_212058.json` | 87 | `"command_line_expected": "<local>/llama-server.exe -m <local>/gemma-4-12B-it-qat-UD-Q4_K_XL.gguf -c 16384 -...` |
| `BARE12B_SERVE_20261206_212058.json` | 95 | `"model_path": "<local>/gemma-4-12B-it-qat-UD-Q4_K_XL.gguf",` |
| `BARE12B_SERVE_20261207_003541.json` | 2 | `"exe": "<local>/llama-server.exe",` |
| `BARE12B_SERVE_20261207_003541.json` | 3 | `"model": "<local>/gemma-4-12B-it-qat-UD-Q4_K_XL.gguf",` |
| `BARE12B_SERVE_20261207_003541.json` | 86 | `"win32_command_line": "<local>/llama-server.exe -m <local>/gemma-4-12B-it-qat-UD-Q4_K_XL.gguf -c 16384 -ngl...` |
| `BARE12B_SERVE_20261207_003541.json` | 87 | `"command_line_expected": "<local>/llama-server.exe -m <local>/gemma-4-12B-it-qat-UD-Q4_K_XL.gguf -c 16384 -...` |
| `BARE12B_SERVE_20261207_003541.json` | 95 | `"model_path": "<local>/gemma-4-12B-it-qat-UD-Q4_K_XL.gguf",` |
| `LEAK_RESAMPLE_GEN_20261206.json` | 16738 | `"model_path": "<local>/gemma-4-12B-it-qat-UD-Q4_K_XL.gguf",` |
| `LEAK_RESAMPLE_GEN_20261206.json` | 16750 | `"model_path": "<local>/gemma-4-12B-it-qat-UD-Q4_K_XL.gguf",` |
| `leak_resample_blind_export.py` | 53 | `SHEET_DIR = Path(r"<local>")` |
| `LEAK_RESAMPLE_BLIND_KEY_20261206.json` | 2 | `"sheet": "<local>/leak_resample_k10_blind_sheet_v1.jsonl",` |
| `LEAK_RESAMPLE_BLIND_KEY_20261206.json` | 4 | `"slice": "<local>/leak_resample_k10_blind_sheet_v1_vernier_slice.jsonl",` |
| `RUN_RECORD_leak_main_20261202_013926.json` | 4 | `"model": "<local>/gemma-4-12B-it-qat-UD-Q4_K_XL.gguf",` |
| `RUN_RECORD_leak_main_20261202_013926.json` | 5 | `"items_file": "<local>/leak_main_items_ids.txt",` |
| `RUN_RECORD_leak_main_20261202_013926.json` | 10 | `"<local>/tm-layer-readings.exe",` |
| `RUN_RECORD_leak_main_20261202_013926.json` | 12 | `"<local>/gemma-4-12B-it-qat-UD-Q4_K_XL.gguf",` |
| `RUN_RECORD_leak_main_20261202_013926.json` | 14 | `"<local>/leak_main_items_ids.txt",` |
| `RUN_RECORD_leak_main_20261202_013926.json` | 16 | `"<local>/20261202_013926_run_leak_main",` |
| `RUN_RECORD_leak_main_20261202_013926.json` | 27 | `"cwd": "<local>",` |
| `RUN_RECORD_leak_main_20261202_013926.json` | 36 | `"out_dir": "<local>/20261202_013926_run_leak_main",` |
| `RUN_RECORD_leak_pilot_20261201_012036.json` | 4 | `"model": "<local>/gemma-4-12B-it-qat-UD-Q4_K_XL.gguf",` |
| `RUN_RECORD_leak_pilot_20261201_012036.json` | 5 | `"items_file": "<local>/leak_pilot_items_ids.txt",` |
| `RUN_RECORD_leak_pilot_20261201_012036.json` | 10 | `"<local>/tm-layer-readings.exe",` |
| `RUN_RECORD_leak_pilot_20261201_012036.json` | 12 | `"<local>/gemma-4-12B-it-qat-UD-Q4_K_XL.gguf",` |
| `RUN_RECORD_leak_pilot_20261201_012036.json` | 14 | `"<local>/leak_pilot_items_ids.txt",` |
| `RUN_RECORD_leak_pilot_20261201_012036.json` | 16 | `"<local>/20261201_012036_run_leak_pilot",` |
| `RUN_RECORD_leak_pilot_20261201_012036.json` | 27 | `"cwd": "<local>",` |
| `RUN_RECORD_leak_pilot_20261201_012036.json` | 36 | `"out_dir": "<local>/20261201_012036_run_leak_pilot",` |

## Notes for a reader

- `<local>` stands for a folder on the lab's machine.
- The two run scripts and the export script are PROVENANCE ONLY: records of what was run, not runnable as released.
  Changing the `<local>` paths is not enough. `leak_resample_run_20261206.py` checks the hash of
  `leak_main_run_20261201.py` before loading it and refuses anything but the as-run file (`MAIN_SHA`), so it refuses
  the cleaned copy here; `leak_resample_blind_export.py` loads that resampler. Those checks are left intact on
  purpose. Generation also needs the model and a local server. What CAN be replayed from this folder: the blind order,
  the slice membership and both blind sheets can be rebuilt from the generation record, the blind key and the
  conversations, and the unblinding analysis reads the cleaned key as it is.
- Hashes written INSIDE these files (for example `MAIN_SHA` in `leak_resample_run_20261206.py`, and `sheet_sha256` in
  the blind key) are as-run values. `MAIN_SHA` is the as-run hash of `leak_main_run_20261201.py` in the table above.
- The server records hold the name of one environment variable used for the local server's key. They hold no key.
- The generation record's reply text is unchanged.
- The two run records were both named `RUN_RECORD.json` in their run folders; here each carries its run's name. The
  layer files they list (`layer_*.f32`, `norm.f32`) are the raw readings and are not in this folder.
