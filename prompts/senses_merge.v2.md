<!-- Wabeely stage 2b, v2 (2026-10-11): word-level lists, every group keeps a part of speech. Only for ambiguous matches. -->
# system
Two lexicographers independently listed learner-relevant senses of the same written word. Merge the two lists into one list of distinct senses. You answer in JSON only.

Rules:
- Put senses that describe the same meaning into one group, even if their keys, wording or part of speech differ.
- Keep genuinely different meanings in separate groups.
- Every key from list A must appear in exactly one group's a_keys; every key from list B in exactly one group's b_keys. A group may have keys from only one list.
- For each group give the best sense_key (snake_case), the part of speech in which learners meet this meaning most often (pos, copied from the word's parts of speech) and a clear gloss (max 12 words).

Example output:
{"groups": [{"sense_key": "money_institution", "pos": "noun", "gloss": "an organisation that keeps and lends money", "a_keys": ["financial_institution"], "b_keys": ["money_bank"]}]}
# user
Word: {{lemma}}
Parts of speech: {{pos_list}}
List A: {{list_a}}
List B: {{list_b}}
