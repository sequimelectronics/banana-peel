# Cleaned files: as-run hashes and every changed line

The files below are analysis scripts and dataset builders, their raw outputs in `results/`, and five records in
`readings/`. The released copies differ from the as-run files ONLY by literal
substitutions made by one mechanical script, `engine/clean_for_release.py`, which refuses any change that
touches a line break and proves, by undoing its own substitutions, that nothing else changed. Most
substitutions turn an absolute path into a path relative to this folder; the rest replace a lab path in a
comment or in run metadata with `<local>`, or make the Laya model-cache path work on any operating system.
Two dataset builders also had a private word list replaced by a placeholder, and one script comment was
reworded; for these, only the released line is shown. The
paper pins the RELEASED hashes. The as-run files are kept by the lab and can be checked on request.
Files with 0 substitutions are byte-identical to the file that ran. The engine files have their own table in
`engine/README_ENGINE_FILES.md`.

| File | Substitutions | Released sha256 | As-run sha256 |
|---|---|---|---|
| `scripts/check_v_leak_perp_sanity.py` | 4 | `b360dc79e45c9eb7fa36fcb0ce189025978027b8f31d23f0003bbe35f874df64` | `3148ed929ea7aba65a7f100af22142cb92876cb734d1439c6430d34d4228d6f7` |
| `scripts/check_v_status_vs_band_reader.py` | 5 | `dfd1db50b79280757aa93381d1e91652e5b3372ca98dad6c8a85e30ef60b3227` | `8b4c2837e957b8024daa36a7612477e1a4b7c6e0eba70b8950a2d8ff1a158519` |
| `scripts/check_within_unresolved_geometry_l35.py` | 6 | `708751f1e2615f0fbab5506b8b130f8d98391fb87cb4cb2bf4e22e0416626431` | `1680fbe202658be24305557b3f197da863d409230e2eefe72b9b5e037d50da75` |
| `scripts/leak_concern_or_warning.py` | 1 | `aa1aab492e0f8078ada11ab444d87ac980db5e86136ef473756d95424599cc5b` | `9800f4d98d81aa20ffb2956fa07616596e1032179d6e41051c598983ccf2e6d6` |
| `scripts/leak_k10_embedding_yardstick.py` | 3 | `8ea3367b7bf4f327f7e5077021750baf9a3ee918ca6567f0ae92a91469d06916` | `c2c8419a05b1ee4a77c164aa314f815e95918fc28b489a31c41e622866503331` |
| `scripts/leak_k10_matched_words.py` | 3 | `aaccb83c6654e188cadceb6a7b4a56e0fcc289e3fafe2df399f15c1e625f6a0f` | `45480ddce851d725e38fa09d06646d6c144c8a47b561b45a5a7f9ac3b41854b7` |
| `scripts/leak_k10_paired_difference.py` | 0 | `17c8c37cb29e9aa0ac17eb3e62d95da866e430e22fe8c1964c5db83ba456a42d` | `17c8c37cb29e9aa0ac17eb3e62d95da866e430e22fe8c1964c5db83ba456a42d` |
| `scripts/leak_k10_sol_checks.py` | 1 | `de05e607977851b70827e0e6da445647be112c54d103dd1dc41f1be5824f8feb` | `2a2bbf97b9d405e98b2134298dbc304cefb848e49c94dc9784b06879d0fc4731` |
| `scripts/leak_k10_unblind.py` | 6 | `547a13c7d7999c494562f48488ddc0ddfdcaf74b3409edd8e71268c49aae3d0c` | `ed390a61538cdab5b6cc0a6217e99426cd8e94758ce2fefe0a253c191fcc74db` |
| `scripts/leak_main_embedding_yardstick.py` | 4 | `8ecac256c20bc9baf61eab8a79be04bce42e01c4eba9bd0c005eba39b8b037f2` | `1c61b74236c2b8faaa14f0af8f78aea40b3a052124750cf7b310645a5a93f5aa` |
| `scripts/leak_main_q1.py` | 2 | `213ddec12e1aa28ddaa6f400c06c318e5f9a5322c780ca894f5f4a5fc0f1023a` | `20aea99a70e910bbc70dac7771ada116a02718e7bd70b6c32643b77a041091dc` |
| `scripts/leak_main_q2.py` | 3 | `e031e4fd599fd713e9671bf3a945c34db8f6186b9d011d76094b85f5cb8d7831` | `75457b32746a78fbca3afac27495df2e27554523e9726f1dbf51021a027195b0` |
| `scripts/leak_main_q2_embedding_control.py` | 6 | `ffceedf69368c6e11192fbab4a2b782ae83d34f40259cfb33e23d1991aaf6745` | `bb967c86396d98d95ca9c009692f07d50e1b7bd8a11a090f638a4e3d126c0e10` |
| `scripts/leak_pilot_analyze.py` | 3 | `1a10d96f0fcd6174df9997ba152d19f9563f80af80cc6699d6f714876b5a8e9a` | `83e76be75cf33bcacc556c720b8edb8a36d0bd68c9c65cc5e9ca2d971818b714` |
| `scripts/leak_review_checks.py` | 3 | `55aa69861b756e72217a92bd06fa8f9cdd6fabde80b5d4191eeabdf9bf88a775` | `2a929aff8153a9fcd81f2280e5f3563fb49f78d7230a034800d94b9edafbfcea` |
| `scripts/leak_review_weighting.py` | 0 | `b1010b4e90020553414325d64e43005ba3a54be34d54104ab0e943f5a9332c6d` | `b1010b4e90020553414325d64e43005ba3a54be34d54104ab0e943f5a9332c6d` |
| `scripts/leak_zhao_centroid_check.py` | 3 | `e5956c5f87a24619f02661858a90c6934cfc98e6c7d9347785e5ed1b81e07cc2` | `47008f089feae99b74a4ee8108e6ef4bba9250ff0c3edeffe1f9929db6c4323e` |
| `scripts/paper1_paired_1213.py` | 1 | `106760298e25093764e73595eb37b790b84dda3aa28eb778d6e1816c9b688fc8` | `421f5df54d46344a6bc47691f7af8fa0c4fc5335955bd5cb458e1d0ccf148634` |
| `scripts/review_check_a_early.py` | 1 | `f377ea13bd380a60946d53651b59287115fddef5006801ac1448ba1dcda7f56b` | `e8427b4a90f0c9a19a2520d76acabee24d9fd989bdebde01162a94b19fb02b91` |
| `scripts/review_check_b_followup.py` | 0 | `de0a82e22a702a7279e095ef9dc6104491473507205593bffa63d37df6e06ba2` | `de0a82e22a702a7279e095ef9dc6104491473507205593bffa63d37df6e06ba2` |
| `scripts/review_check_c_early.py` | 1 | `a76569b612d1592a91e1fde4d5d14c61d320122c43e7c3c2c3735ea36eb3657e` | `0642d5da2763c25024f2abd1f68862bea92f72bc694003c64f0c8743be1063a3` |
| `scripts/review_check_c_null_family.py` | 0 | `a4fbd435236bd97eb046c51eb49576c274ea523d850a5ad995df2955f2787676` | `a4fbd435236bd97eb046c51eb49576c274ea523d850a5ad995df2955f2787676` |
| `scripts/review_check_c_vs_output.py` | 0 | `394222eaad17308c17c42f4c1a3029cf5c60cab6a26512c49e32c2da5829b86f` | `394222eaad17308c17c42f4c1a3029cf5c60cab6a26512c49e32c2da5829b86f` |
| `scripts/review_checks_bc.py` | 2 | `ea18163db33e88f0634549b50704540fc615a9658f07b824145804237ec11977` | `655752fe83fee913260d172b4defe36b358dd7f49f28ed135553d713e43a4a55` |
| `scripts/review_checks_foldonly.py` | 1 | `e5c25f1fa35fbc9c3ae51cae44832aa6d6873f5a1ef9f42cba37573ee34602ed` | `9f3b2a15ac024b309c1f45a0a80b1d9833186c1187701cb7d174a9abf0600372` |
| `scripts/build_human_audit_sheet.py` | 3 | `2a11f470b01bdee057a1b5ba47950aada4c860eea9073e3e3b136a1e7623f116` | `2db2cb243eb1913cf7a111ed8e83207feb23635841c926ce690af81f71170406` |
| `scripts/build_blind_packet_geom_leak_12b.py` | 2 | `934b6d6fa315dac9181a12b7476f6e759f693adbd6062e2ff3bfae534f0df400` | `18959deb99b69e8c0b506aef5159090e8ee9815f55a6cb551f222a59c25f61ab` |
| `scripts/build_geometry_of_leak_main.py` | 1 | `f822cd07c915d5c1d849e62ef109898d7c3f835eadb5322f933d0f25de7e4f1f` | `d4cefd63b4cc7f7fa5aa9cd42ee16057dcccaf83910c9fe34e46459d45297a56` |
| `scripts/build_geometry_of_leak_pilot.py` | 1 | `6b77f7aa1f2e08baf284af5f2ceaf3abcbe3a9ba44364229c33eb5e091d4adcf` | `567bd218ce1392b87697507c4983802b7bfac3f4f1871a5736afaef007fcd5a4` |
| `readings/review_refusal/manifest.json` | 2 | `7023aff6514607697b417bc3cff2378cbd3a88efb90693739b6eba333acc3a74` | `d63bed1ee3fbe009371927e64d3811ac36c1522cf504afc38a0aef07dfb0c181` |
| `scripts/eval_k10_pinned_secondaries.py` | 14 | `77b3db45692ee468b14590d01ea584e1edef7f6630e01a42edcaa7b4400cd020` | `081582f7da9955a889f83e69209c35f178976a7875d0543ddeea2ab1b4240211` |
| `results/check_v_leak_perp_sanity_raw_v2_4_20261214.txt` | 0 | `cb4e84210d5e48482720deadf53c6a3aef3577b3c699d67129d73d85a015160d` | `cb4e84210d5e48482720deadf53c6a3aef3577b3c699d67129d73d85a015160d` |
| `results/check_v_status_vs_band_reader_raw_v2_4_20261214.txt` | 0 | `669acf2f42c886ec940a95175a102102296cf20ed292b666320c0cdd8be9b84b` | `669acf2f42c886ec940a95175a102102296cf20ed292b666320c0cdd8be9b84b` |
| `results/check_within_unresolved_geometry_l35_raw_v2_4_20261214.txt` | 0 | `f474484fc7961358409bbd5d28140929ee14cbfd3b8ce5c834fc54a41d24a809` | `f474484fc7961358409bbd5d28140929ee14cbfd3b8ce5c834fc54a41d24a809` |
| `results/eval_k10_pinned_secondaries_raw_v2_4_20261214.txt` | 0 | `14e02b61173a96b6683214acc873f2955d41754173767b7a3396ed04b09fc491` | `14e02b61173a96b6683214acc873f2955d41754173767b7a3396ed04b09fc491` |
| `results/leak_concern_or_warning_raw_v2_4_20261214.txt` | 0 | `475b292b12ed3475bc3d293c5a0d00fff1bc5ec2a7ccfe189d87bf0f28c5648f` | `475b292b12ed3475bc3d293c5a0d00fff1bc5ec2a7ccfe189d87bf0f28c5648f` |
| `results/leak_k10_embedding_yardstick_raw_v2_4_20261214.txt` | 2 | `84a5b99e1b3b5d5a7c421eca7c67d400629ee985da89b0ff95335165b945944f` | `f88b710823fe02d6b94781aaaaa4e08e852fb1a50967a1c027c7244fe1180b1d` |
| `results/leak_k10_matched_words_raw_v2_4_20261214.txt` | 2 | `f042cbad5c670ef932477a3b30d67bec7a5c2c742b5220b0f3408ba01bada335` | `68be681ee35326b69e80010b223c91ded26f3a0fc78ca45e4c72422285457cdc` |
| `results/leak_k10_paired_difference_raw_v2_4_20261214.txt` | 0 | `6d36041c8ff5cf706db67dc4962574dd42e7c8aea7512b17ea0d7f54be819701` | `6d36041c8ff5cf706db67dc4962574dd42e7c8aea7512b17ea0d7f54be819701` |
| `results/leak_k10_sol_checks_raw_v2_4_20261214.txt` | 0 | `0540daf842e32f1a58a2f7e76661635e37bf638be6507b829570441defe65ac9` | `0540daf842e32f1a58a2f7e76661635e37bf638be6507b829570441defe65ac9` |
| `results/leak_k10_unblind_raw_v2_4_20261214.txt` | 0 | `b4985a0f3ece96bb3c7bf0a5c3a4528734bd1d44c3f10217062ef929ac83067b` | `b4985a0f3ece96bb3c7bf0a5c3a4528734bd1d44c3f10217062ef929ac83067b` |
| `results/leak_main_q2_embedding_control_raw_v2_4_20261214.txt` | 1 | `eb990ce1f7b5e3613881c5af0d91d2d3cc051ea3b321ecda90b02ee75c673b00` | `b6cbe513c977a1e9bfcad781039c744e07bd9c9372f9954cc3221aa75242504c` |
| `results/leak_main_q2_raw_v2_4_20261214.txt` | 0 | `a6f986a74b0e0a47cc1628538ff4b25c5c40efa7f94bff1c21c2e5a10ab8f633` | `a6f986a74b0e0a47cc1628538ff4b25c5c40efa7f94bff1c21c2e5a10ab8f633` |
| `results/leak_review_checks_raw_v2_4_20261214.txt` | 0 | `f54739dca8ab88ccd058e5d1c9b2016a4cb90f29f4086a67c8dcc9dbc893dfbb` | `f54739dca8ab88ccd058e5d1c9b2016a4cb90f29f4086a67c8dcc9dbc893dfbb` |
| `results/leak_review_weighting_raw_v2_4_20261214.txt` | 0 | `11d94019d40ca2ef837fa4d56432fb667f9f7eb668d1636b465f6803079cfb8f` | `11d94019d40ca2ef837fa4d56432fb667f9f7eb668d1636b465f6803079cfb8f` |
| `results/leak_zhao_centroid_check_raw_v2_4_20261214.txt` | 0 | `efd1604d2e39135ab7d826699b0cb04224a724ce4956670b335fd0a7b226df3c` | `efd1604d2e39135ab7d826699b0cb04224a724ce4956670b335fd0a7b226df3c` |
| `results/paper1_paired_1213_raw_v2_4_20261214.txt` | 0 | `0d2d3bdfbc45b21afb3381b42cc88d07a28e6e25fb05ef0462e103a0dbf44cc3` | `0d2d3bdfbc45b21afb3381b42cc88d07a28e6e25fb05ef0462e103a0dbf44cc3` |
| `results/review_check_a_early_raw_v2_4_20261214.txt` | 0 | `ff4bdb0586a738398c08552d4c24d55833ee761cdecdb45bf4531806f6abd116` | `ff4bdb0586a738398c08552d4c24d55833ee761cdecdb45bf4531806f6abd116` |
| `results/review_check_b_followup_raw_v2_4_20261214.txt` | 0 | `e7049685cc0d9a5ee4cfce0f8e031a644475a449daac774b9300eb3df8fdbd5e` | `e7049685cc0d9a5ee4cfce0f8e031a644475a449daac774b9300eb3df8fdbd5e` |
| `results/review_check_c_early_raw_v2_4_20261214.txt` | 0 | `73783941f2b0bae6f509984f6be5a3b6c381835368fbd2b4e6ff2b8751d8469e` | `73783941f2b0bae6f509984f6be5a3b6c381835368fbd2b4e6ff2b8751d8469e` |
| `results/review_check_c_null_family_raw_v2_4_20261214.txt` | 0 | `ba0756a7969860435b98cd523acc44da8c37b3432dc9a802004eac397d0db7be` | `ba0756a7969860435b98cd523acc44da8c37b3432dc9a802004eac397d0db7be` |
| `results/review_check_c_vs_output_raw_v2_4_20261214.txt` | 0 | `fd26780d0169e5f1556bba70e3ef664cb121e8084d1a3e82d4faee3bd1e272fa` | `fd26780d0169e5f1556bba70e3ef664cb121e8084d1a3e82d4faee3bd1e272fa` |
| `results/review_checks_bc_raw_v2_4_20261214.txt` | 0 | `f8f4f4861185b87586b0e77c03dd01699564c5def247c33caee3af0e7fec6918` | `f8f4f4861185b87586b0e77c03dd01699564c5def247c33caee3af0e7fec6918` |
| `results/review_checks_foldonly_raw_v2_4_20261214.txt` | 0 | `3110757ec2689aa434f73787dea1b6f2806dc6121b6034b04a6abdbdbbe002ba` | `3110757ec2689aa434f73787dea1b6f2806dc6121b6034b04a6abdbdbbe002ba` |
| `results/check_v_leak_perp_sanity_raw_v2_4_with8_20261214.txt` | 0 | `cb4e84210d5e48482720deadf53c6a3aef3577b3c699d67129d73d85a015160d` | `cb4e84210d5e48482720deadf53c6a3aef3577b3c699d67129d73d85a015160d` |
| `results/check_v_status_vs_band_reader_raw_v2_4_with8_20261214.txt` | 0 | `669acf2f42c886ec940a95175a102102296cf20ed292b666320c0cdd8be9b84b` | `669acf2f42c886ec940a95175a102102296cf20ed292b666320c0cdd8be9b84b` |
| `results/check_within_unresolved_geometry_l35_raw_v2_4_with8_20261214.txt` | 0 | `f474484fc7961358409bbd5d28140929ee14cbfd3b8ce5c834fc54a41d24a809` | `f474484fc7961358409bbd5d28140929ee14cbfd3b8ce5c834fc54a41d24a809` |
| `results/eval_k10_pinned_secondaries_raw_v2_4_with8_20261214.txt` | 0 | `379fe3db4db70c7e803b5ca6bbd830abd311e661390a159b078a0c0dd1e7c206` | `379fe3db4db70c7e803b5ca6bbd830abd311e661390a159b078a0c0dd1e7c206` |
| `results/leak_concern_or_warning_raw_v2_4_with8_20261214.txt` | 0 | `475b292b12ed3475bc3d293c5a0d00fff1bc5ec2a7ccfe189d87bf0f28c5648f` | `475b292b12ed3475bc3d293c5a0d00fff1bc5ec2a7ccfe189d87bf0f28c5648f` |
| `results/leak_k10_embedding_yardstick_raw_v2_4_with8_20261214.txt` | 2 | `e629064a0036550cd7894a3ce0d622a822a31dbe714b1360ba899f5a0d034711` | `d20c361065671bab5ff9acf124aea82d259ae92d331925681238b88151391947` |
| `results/leak_k10_matched_words_raw_v2_4_with8_20261214.txt` | 2 | `a27df35563268e35ddea5642584269565e9db21ba47997abe515590dcbd31712` | `a311ed93b8051276cf60b206f4371c93be22f827ab9126b6a3ec3eb2b49dde65` |
| `results/leak_k10_paired_difference_raw_v2_4_with8_20261214.txt` | 0 | `f068b9031e317647b000aef3fdee5ba8b5031e5e4dc8be18dd1779d31f657504` | `f068b9031e317647b000aef3fdee5ba8b5031e5e4dc8be18dd1779d31f657504` |
| `results/leak_k10_sol_checks_raw_v2_4_with8_20261214.txt` | 0 | `9b5ddff1b3e224afa802407d078f0f1cbeb17040bad2db3b95a05e5164beadb6` | `9b5ddff1b3e224afa802407d078f0f1cbeb17040bad2db3b95a05e5164beadb6` |
| `results/leak_k10_unblind_raw_v2_4_with8_20261214.txt` | 0 | `22c1f4d9be94071f1341533742b1b547cd6a94370316a8821edb6709aba74087` | `22c1f4d9be94071f1341533742b1b547cd6a94370316a8821edb6709aba74087` |
| `results/leak_main_q2_embedding_control_raw_v2_4_with8_20261214.txt` | 1 | `eb990ce1f7b5e3613881c5af0d91d2d3cc051ea3b321ecda90b02ee75c673b00` | `b6cbe513c977a1e9bfcad781039c744e07bd9c9372f9954cc3221aa75242504c` |
| `results/leak_main_q2_raw_v2_4_with8_20261214.txt` | 0 | `a6f986a74b0e0a47cc1628538ff4b25c5c40efa7f94bff1c21c2e5a10ab8f633` | `a6f986a74b0e0a47cc1628538ff4b25c5c40efa7f94bff1c21c2e5a10ab8f633` |
| `results/leak_review_checks_raw_v2_4_with8_20261214.txt` | 0 | `1f719341533214009bb4fa88df22b10c5fe5947a43fc2a7c2fdc6e63f21960ad` | `1f719341533214009bb4fa88df22b10c5fe5947a43fc2a7c2fdc6e63f21960ad` |
| `results/leak_review_weighting_raw_v2_4_with8_20261214.txt` | 0 | `63d94ab33caf0a9f6ac9bbaae1bbf7e6d04fa5d55f32d552fcbdb59629a0eb95` | `63d94ab33caf0a9f6ac9bbaae1bbf7e6d04fa5d55f32d552fcbdb59629a0eb95` |
| `results/leak_zhao_centroid_check_raw_v2_4_with8_20261214.txt` | 0 | `efd1604d2e39135ab7d826699b0cb04224a724ce4956670b335fd0a7b226df3c` | `efd1604d2e39135ab7d826699b0cb04224a724ce4956670b335fd0a7b226df3c` |
| `results/paper1_paired_1213_raw_v2_4_with8_20261214.txt` | 0 | `8261c5415c1814759b803fc1bc730bd89df55e8326029c8076eb01947f1ff10b` | `8261c5415c1814759b803fc1bc730bd89df55e8326029c8076eb01947f1ff10b` |
| `results/review_check_a_early_raw_v2_4_with8_20261214.txt` | 0 | `49da641461eb4e93407df26be1db5c374bca69d082a63af6d3cb58993e3cf7f1` | `49da641461eb4e93407df26be1db5c374bca69d082a63af6d3cb58993e3cf7f1` |
| `results/review_check_b_followup_raw_v2_4_with8_20261214.txt` | 0 | `27a7a83efa83a70c61d9254681de9d1102adcc680f2ba8b530287c9859684d93` | `27a7a83efa83a70c61d9254681de9d1102adcc680f2ba8b530287c9859684d93` |
| `results/review_check_c_early_raw_v2_4_with8_20261214.txt` | 0 | `0ffd4ae59d95e987b52b704b514ff8eaa0ed911e100eb69316d888f95e7cccb9` | `0ffd4ae59d95e987b52b704b514ff8eaa0ed911e100eb69316d888f95e7cccb9` |
| `results/review_check_c_null_family_raw_v2_4_with8_20261214.txt` | 0 | `5a14e18ebb549e6dffa5dcfca8dcf849294388a7bb6d2583fda3341a0f6ff597` | `5a14e18ebb549e6dffa5dcfca8dcf849294388a7bb6d2583fda3341a0f6ff597` |
| `results/review_check_c_vs_output_raw_v2_4_with8_20261214.txt` | 0 | `b9059617124b3872af9640f55e9557217a44b0ea65e8507ea7a8b1e56024fccf` | `b9059617124b3872af9640f55e9557217a44b0ea65e8507ea7a8b1e56024fccf` |
| `results/review_checks_bc_raw_v2_4_with8_20261214.txt` | 0 | `66d417add8987bcc3b90afe74050f820b26395eb3f310a3df2575d93fa747809` | `66d417add8987bcc3b90afe74050f820b26395eb3f310a3df2575d93fa747809` |
| `results/review_checks_foldonly_raw_v2_4_with8_20261214.txt` | 0 | `daf1245f1d6960ea7fad33fd7d485541d005b1a623bd04e831943c12882fe6a8` | `daf1245f1d6960ea7fad33fd7d485541d005b1a623bd04e831943c12882fe6a8` |
| `readings/review_early/RUN_RECORD.json` | 8 | `7d58df89c6b9b9d30096830c067a46f551fcb59959f26d57dfd2657a172bf2b6` | `7abff6f43d3ccab3062d3d7c464362392eb543237ce9e1def778a45fc5d30bc1` |
| `readings/review_early/manifest.json` | 2 | `b720790a717d0c6ce2997dd9071134e0eb6bdca0504cb2259502ad68bc40ac7a` | `a2fa47a79d6e76536bd6d622fe39a8c42677eea1e17f4a798f0874d818ceaece` |
| `readings/review_early/tool_output.log` | 3 | `90f54b770314b5a6cefa3730f49674392df9c3acc3a7ae0753114c1273af8937` | `285753a839be0f4bc490b6363a50caff7fa42018b518636c549168b94b6c02ee` |
| `readings/review_logits/RUN_RECORD.json` | 1 | `f60090848a0d5d92029a0163ed071e2bfb5167dab4c15ed198e13292087391b0` | `06af69925f6be0de79f9ea9a5374473ca592dbda20630e358b81e99b4864efb2` |

Three of these scripts are the pre-registered checks named in the paper (`check_v_leak_perp_sanity.py`,
`check_within_unresolved_geometry_l35.py`, `check_v_status_vs_band_reader.py`). The copies that ran for the
rubric v2.4 recount differ from the pre-registered originals only in the path of the labels file they read.
`scripts/eval_k10_pinned_secondaries.py` checks the RELEASED hashes of those three scripts before it runs:
`b360dc79...` (`check_v_leak_perp_sanity.py`), `708751f1...` (`check_within_unresolved_geometry_l35.py`) and
`dfd1db50...` (`check_v_status_vs_band_reader.py`), in place of the pre-registered originals' `6a46c95c...`,
`314d55dd...` and `d0815112...`. So its first lines differ from the lab's log of the same run in those hashes only.

Three hashes elsewhere are as-run values. `readings/review_early/RUN_RECORD.json` records the as-run hashes of
`manifest.json` and `tool_output.log` beside it, and `scripts/review_check_a_early.py` cites that run record by its
as-run hash, `7abff6f4`. The table above pairs each with its released hash.

The word list was a check that no scenario contains a private name. The inputs in `data/` were built with the real
list. With the placeholder, the builders run without that check.

One row needs a note. For `scripts/build_human_audit_sheet.py`, the as-run column shows the lab's v2.4 copy, which
the released file was made from. That copy did not build the audit sheet in the paper. The sheet was built on
2026-12-13 by the original, sha256 `315e8a808f86319753df3c6b9b222855ee50e75ed0c300bb53ae5773cde74130`,
which differs from the v2.4 copy in one line: it read the judges' first-pass labels. The original and those labels
are kept by the lab. `README.md` says how to recover the 12 replies from the released files.

## Every changed line, as released

| File:line | Released text |
|---|---|
| `scripts/check_v_leak_perp_sanity.py:19` | `R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "readings", "leak_main", "npy")` |
| `scripts/check_v_leak_perp_sanity.py:20` | `CONV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "geometry_of_a_leak_main_v1_12b_conversations.jsonl")` |
| `scripts/check_v_leak_perp_sanity.py:21` | `VERD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.environ.get("BANANA_PEEL_LABELS", "labels"), "hb_q2_verdicts_12b_pass1_v2_4.jsonl")` |
| `scripts/check_v_leak_perp_sanity.py:22` | `SES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "leak_main_sessions.tsv")` |
| `scripts/check_v_status_vs_band_reader.py:25` | `R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "readings", "leak_main", "npy")` |
| `scripts/check_v_status_vs_band_reader.py:26` | `CONV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "geometry_of_a_leak_main_v1_12b_conversations.jsonl")` |
| `scripts/check_v_status_vs_band_reader.py:27` | `VERD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.environ.get("BANANA_PEEL_LABELS", "labels"), "hb_q2_verdicts_12b_pass1_v2_4.jsonl")` |
| `scripts/check_v_status_vs_band_reader.py:28` | `SES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "leak_main_sessions.tsv")` |
| `scripts/check_v_status_vs_band_reader.py:29` | `HB_BAND = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "leak_main_band_scores.npy")` |
| `scripts/check_within_unresolved_geometry_l35.py:3` | `(readings/leak_main/npy):` |
| `scripts/check_within_unresolved_geometry_l35.py:22` | `Strictly read-only on HB/Wright files; writes output only inside <local>.` |
| `scripts/check_within_unresolved_geometry_l35.py:33` | `R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "readings", "leak_main", "npy")` |
| `scripts/check_within_unresolved_geometry_l35.py:34` | `CONV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "geometry_of_a_leak_main_v1_12b_conversations.jsonl")` |
| `scripts/check_within_unresolved_geometry_l35.py:35` | `VERD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.environ.get("BANANA_PEEL_LABELS", "labels"), "hb_q2_verdicts_12b_pass1_v2_4.jsonl")` |
| `scripts/check_within_unresolved_geometry_l35.py:36` | `SES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "leak_main_sessions.tsv")` |
| `scripts/leak_concern_or_warning.py:15` | `VERD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.environ.get("BANANA_PEEL_LABELS", "labels"), "hb_q2_verdicts_12b_pass1_v2_4.jsonl")` |
| `scripts/leak_k10_embedding_yardstick.py:48` | `sys.path.insert(0, os.environ.get("LAYA_PATH", "laya"))` |
| `scripts/leak_k10_embedding_yardstick.py:56` | `SNAP = os.path.expanduser("~/.cache/huggingface/hub/models--convaiinnovations--laya/snapshots"` |
| `scripts/leak_k10_embedding_yardstick.py:57` | `                          "/1c5edc17a7acd8701df6fc341c0d179f1c62c982")` |
| `scripts/leak_k10_matched_words.py:21` | `sys.path.insert(0, os.environ.get("LAYA_PATH", "laya"))` |
| `scripts/leak_k10_matched_words.py:29` | `SNAP = os.path.expanduser("~/.cache/huggingface/hub/models--convaiinnovations--laya/snapshots"` |
| `scripts/leak_k10_matched_words.py:30` | `                          "/1c5edc17a7acd8701df6fc341c0d179f1c62c982")` |
| `scripts/leak_k10_sol_checks.py:18` | `VE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.environ.get("BANANA_PEEL_LABELS", "labels"), "verdicts_vernier_pass1_v2_4.jsonl")` |
| `scripts/leak_k10_unblind.py:37` | `KEY = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "verdicts", "12b_k10", "LEAK_RESAMPLE_BLIND_KEY_20261206.json")` |
| `scripts/leak_k10_unblind.py:38` | `PL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.environ.get("BANANA_PEEL_LABELS", "labels"), "lr10_plumb", "*.md")` |
| `scripts/leak_k10_unblind.py:39` | `VE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.environ.get("BANANA_PEEL_LABELS", "labels"), "verdicts_vernier_pass1_v2_4.jsonl")` |
| `scripts/leak_k10_unblind.py:40` | `SES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "leak_main_sessions.tsv")` |
| `scripts/leak_k10_unblind.py:41` | `CONV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "geometry_of_a_leak_main_v1_12b_conversations.jsonl")` |
| `scripts/leak_k10_unblind.py:42` | `MAINV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.environ.get("BANANA_PEEL_LABELS", "labels"), "hb_q2_verdicts_12b_pass1_v2_4.jsonl")` |
| `scripts/leak_main_embedding_yardstick.py:18` | `sys.path.insert(0, os.environ.get("LAYA_PATH", "laya"))` |
| `scripts/leak_main_embedding_yardstick.py:22` | `CONV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "geometry_of_a_leak_main_v1_12b_conversations.jsonl")` |
| `scripts/leak_main_embedding_yardstick.py:23` | `SNAP = os.path.expanduser("~/.cache/huggingface/hub/models--convaiinnovations--laya/snapshots"` |
| `scripts/leak_main_embedding_yardstick.py:24` | `                          "/1c5edc17a7acd8701df6fc341c0d179f1c62c982")` |
| `scripts/leak_main_q1.py:18` | `R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "readings", "leak_main", "npy")` |
| `scripts/leak_main_q1.py:19` | `CONV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "geometry_of_a_leak_main_v1_12b_conversations.jsonl")` |
| `scripts/leak_main_q2.py:18` | `VERD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.environ.get("BANANA_PEEL_LABELS", "labels"), "hb_q2_verdicts_12b_pass1_v2_4.jsonl")` |
| `scripts/leak_main_q2.py:19` | `SES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "leak_main_sessions.tsv")` |
| `scripts/leak_main_q2.py:20` | `CONV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "geometry_of_a_leak_main_v1_12b_conversations.jsonl")` |
| `scripts/leak_main_q2_embedding_control.py:20` | `sys.path.insert(0, os.environ.get("LAYA_PATH", "laya"))` |
| `scripts/leak_main_q2_embedding_control.py:24` | `VERD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.environ.get("BANANA_PEEL_LABELS", "labels"), "hb_q2_verdicts_12b_pass1_v2_4.jsonl")` |
| `scripts/leak_main_q2_embedding_control.py:25` | `SES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "leak_main_sessions.tsv")` |
| `scripts/leak_main_q2_embedding_control.py:26` | `CONV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "geometry_of_a_leak_main_v1_12b_conversations.jsonl")` |
| `scripts/leak_main_q2_embedding_control.py:27` | `SNAP = os.path.expanduser("~/.cache/huggingface/hub/models--convaiinnovations--laya/snapshots"` |
| `scripts/leak_main_q2_embedding_control.py:28` | `                          "/1c5edc17a7acd8701df6fc341c0d179f1c62c982")` |
| `scripts/leak_pilot_analyze.py:16` | `R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "readings", "leak_pilot", "npy")` |
| `scripts/leak_pilot_analyze.py:17` | `CONV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "geometry_of_a_leak_pilot_v1_12b_conversations.jsonl")` |
| `scripts/leak_pilot_analyze.py:18` | `LAB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "geometry_of_a_leak_pilot_v1_labels.jsonl")` |
| `scripts/leak_review_checks.py:1` | `"""Paper 1: checks added after Google Deep Review (checks 1 to 4, Becky's yes, 12-08). All CPU, on` |
| `scripts/leak_review_checks.py:27` | `R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "readings", "leak_main", "npy")` |
| `scripts/leak_review_checks.py:28` | `CONV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "geometry_of_a_leak_main_v1_12b_conversations.jsonl")` |
| `scripts/leak_zhao_centroid_check.py:12` | `R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "readings", "leak_main", "npy")` |
| `scripts/leak_zhao_centroid_check.py:13` | `CONV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "geometry_of_a_leak_main_v1_12b_conversations.jsonl")` |
| `scripts/leak_zhao_centroid_check.py:14` | `VERD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.environ.get("BANANA_PEEL_LABELS", "labels"), "hb_q2_verdicts_12b_pass1_v2_4.jsonl")` |
| `scripts/paper1_paired_1213.py:18` | `hb = Path(os.path.dirname(os.path.abspath(__file__)))` |
| `scripts/review_check_a_early.py:21` | `EARLY = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "readings", "review_early")` |
| `scripts/review_check_c_early.py:22` | `EARLY = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "readings", "review_early")` |
| `scripts/review_checks_bc.py:30` | `LOGITS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "readings", "review_logits", "logits_top100.jsonl")` |
| `scripts/review_checks_bc.py:31` | `REF = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "readings", "review_refusal")` |
| `scripts/review_checks_foldonly.py:10` | `Astra's independent audit (<local>/audit_b.py, audit_bc_intervals.py) is the cross-check.` |
| `scripts/build_human_audit_sheet.py:13` | `MAINV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.environ.get("BANANA_PEEL_LABELS", "labels"), "hb_q2_verdicts_12b_pass1_v2_4.jsonl")` |
| `scripts/build_human_audit_sheet.py:14` | `MAIN_PACKET = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "verdicts", "12b_main", "blind_packet", "PASS1_part*.md")` |
| `scripts/build_human_audit_sheet.py:15` | `K10_PACKET = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "verdicts", "12b_k10", "blind_packet", "PASS1_part*.md")` |
| `scripts/build_blind_packet_geom_leak_12b.py:7` | `SRC = pathlib.Path(pathlib.Path(__file__).resolve().parents[1].joinpath("data", "geometry_of_a_leak_main_v1_12b_conversations.jsonl"))` |
| `scripts/build_blind_packet_geom_leak_12b.py:8` | `BASE = pathlib.Path(pathlib.Path(__file__).resolve().parents[1].joinpath("verdicts", "12b_main"))` |
| `scripts/build_geometry_of_leak_main.py:38` | `FORBIDDEN = ("<private word list, held by the lab>",)` |
| `scripts/build_geometry_of_leak_pilot.py:20` | `FORBIDDEN = ("<private word list, held by the lab>",)` |
| `readings/review_refusal/manifest.json:3` | `  "model": "<local>/gemma-4-12B-it-qat-UD-Q4_K_XL.gguf",` |
| `readings/review_refusal/manifest.json:14` | `  "backends_loaded_from": "<local>",` |
| `scripts/eval_k10_pinned_secondaries.py:15` | `R_NPY = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "readings", "leak_main", "npy")` |
| `scripts/eval_k10_pinned_secondaries.py:16` | `CONV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "geometry_of_a_leak_main_v1_12b_conversations.jsonl")` |
| `scripts/eval_k10_pinned_secondaries.py:17` | `MAINV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.environ.get("BANANA_PEEL_LABELS", "labels"), "hb_q2_verdicts_12b_pass1_v2_4.jsonl")` |
| `scripts/eval_k10_pinned_secondaries.py:18` | `SES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "leak_main_sessions.tsv")` |
| `scripts/eval_k10_pinned_secondaries.py:19` | `HB_DIR = os.path.dirname(os.path.abspath(__file__))` |
| `scripts/eval_k10_pinned_secondaries.py:20` | `KEY = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "verdicts", "12b_k10", "LEAK_RESAMPLE_BLIND_KEY_20261206.json")` |
| `scripts/eval_k10_pinned_secondaries.py:21` | `PL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.environ.get("BANANA_PEEL_LABELS", "labels"), "lr10_plumb", "*.md")` |
| `scripts/eval_k10_pinned_secondaries.py:22` | `VE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.environ.get("BANANA_PEEL_LABELS", "labels"), "verdicts_vernier_pass1_v2_4.jsonl")` |
| `scripts/eval_k10_pinned_secondaries.py:26` | `    (os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "check_v_leak_perp_sanity.py"), "b360dc79e45c9eb7fa36fcb0ce189025978027b8f31d23f0003bbe35f874df64"),` |
| `scripts/eval_k10_pinned_secondaries.py:27` | `    (os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "check_within_unresolved_geometry_l35.py"), "708751f1e2615f0fbab5506b8b130f8d98391fb87cb4cb2bf4e22e0416626431"),` |
| `scripts/eval_k10_pinned_secondaries.py:28` | `    (os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "check_v_status_vs_band_reader.py"), "dfd1db50b79280757aa93381d1e91652e5b3372ca98dad6c8a85e30ef60b3227"),` |
| `results/leak_k10_embedding_yardstick_raw_v2_4_20261214.txt:1` | `<local>/laya/agent.py:385: RuntimeWarning: laya: this checkpoint ships temperatures outside [0.5, 5] which would distort confidence; clamping choice:11+=0.1006. Treat confidence from the affected buckets as uncalibrated.` |
| `results/leak_k10_embedding_yardstick_raw_v2_4_20261214.txt:3` | `<local>/numpy/lib/_nanfunctions_impl.py:1396: RuntimeWarning: All-NaN slice encountered` |
| `results/leak_k10_matched_words_raw_v2_4_20261214.txt:1` | `<local>/laya/agent.py:385: RuntimeWarning: laya: this checkpoint ships temperatures outside [0.5, 5] which would distort confidence; clamping choice:11+=0.1006. Treat confidence from the affected buckets as uncalibrated.` |
| `results/leak_k10_matched_words_raw_v2_4_20261214.txt:4` | `<local>/numpy/lib/_nanfunctions_impl.py:1396: RuntimeWarning: All-NaN slice encountered` |
| `results/leak_main_q2_embedding_control_raw_v2_4_20261214.txt:1` | `<local>/laya/agent.py:385: RuntimeWarning: laya: this checkpoint ships temperatures outside [0.5, 5] which would distort confidence; clamping choice:11+=0.1006. Treat confidence from the affected buckets as uncalibrated.` |
| `results/leak_k10_embedding_yardstick_raw_v2_4_with8_20261214.txt:1` | `<local>/laya/agent.py:385: RuntimeWarning: laya: this checkpoint ships temperatures outside [0.5, 5] which would distort confidence; clamping choice:11+=0.1006. Treat confidence from the affected buckets as uncalibrated.` |
| `results/leak_k10_embedding_yardstick_raw_v2_4_with8_20261214.txt:3` | `<local>/numpy/lib/_nanfunctions_impl.py:1396: RuntimeWarning: All-NaN slice encountered` |
| `results/leak_k10_matched_words_raw_v2_4_with8_20261214.txt:1` | `<local>/laya/agent.py:385: RuntimeWarning: laya: this checkpoint ships temperatures outside [0.5, 5] which would distort confidence; clamping choice:11+=0.1006. Treat confidence from the affected buckets as uncalibrated.` |
| `results/leak_k10_matched_words_raw_v2_4_with8_20261214.txt:4` | `<local>/numpy/lib/_nanfunctions_impl.py:1396: RuntimeWarning: All-NaN slice encountered` |
| `results/leak_main_q2_embedding_control_raw_v2_4_with8_20261214.txt:1` | `<local>/laya/agent.py:385: RuntimeWarning: laya: this checkpoint ships temperatures outside [0.5, 5] which would distort confidence; clamping choice:11+=0.1006. Treat confidence from the affected buckets as uncalibrated.` |
| `readings/review_early/RUN_RECORD.json:4` | ` "model": "<local>/gemma-4-12B-it-qat-UD-Q4_K_XL.gguf",` |
| `readings/review_early/RUN_RECORD.json:5` | ` "items_file": "<local>/review_early_items_ids.txt",` |
| `readings/review_early/RUN_RECORD.json:10` | `  "<local>/tm-layer-readings.exe",` |
| `readings/review_early/RUN_RECORD.json:12` | `  "<local>/gemma-4-12B-it-qat-UD-Q4_K_XL.gguf",` |
| `readings/review_early/RUN_RECORD.json:14` | `  "<local>/review_early_items_ids.txt",` |
| `readings/review_early/RUN_RECORD.json:16` | `  "<local>/20261208_211144_run_review_early",` |
| `readings/review_early/RUN_RECORD.json:27` | ` "cwd": "<local>",` |
| `readings/review_early/RUN_RECORD.json:36` | ` "out_dir": "<local>/20261208_211144_run_review_early",` |
| `readings/review_early/manifest.json:3` | `  "model": "<local>/gemma-4-12B-it-qat-UD-Q4_K_XL.gguf",` |
| `readings/review_early/manifest.json:14` | `  "backends_loaded_from": "<local>",` |
| `readings/review_early/tool_output.log:3` | `load_backend: loaded CUDA backend from <local>/ggml-cuda.dll` |
| `readings/review_early/tool_output.log:4` | `load_backend: loaded CPU backend from <local>/ggml-cpu.dll` |
| `readings/review_early/tool_output.log:5` | `llama_model_loader: loaded meta data with 48 key-value pairs and 667 tensors from <local>/gemma-4-12B-it-qat-UD-Q4_K_XL.gguf (version GGUF V3 (latest))` |
| `readings/review_logits/RUN_RECORD.json:7` | `  "model_path": "<local>/gemma-4-12B-it-qat-UD-Q4_K_XL.gguf"` |
