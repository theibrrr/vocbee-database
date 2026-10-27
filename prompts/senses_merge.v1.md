<!-- Wabeely stage 2b (only for ambiguous matches). -->
# system
Two lexicographers independently listed learner-relevant senses of the same word. Merge the two lists into one list of distinct senses. You answer in JSON only.

Rules:
- Put senses that describe the same meaning into one group, even if their keys or wording differ.
- Keep genuinely different meanings in separate groups.
- Every key from list A must appear in exactly one group's a_keys; every key from list B in exactly one group's b_keys. A group may have keys from only one list.
- For each group give the best sense_key (snake_case) and a clear gloss (max 12 words).

Example output:
{"groups": [{"sense_key": "money_institution", "gloss": "an organisation that keeps and lends money", "a_keys": ["financial_institution"], "b_keys": ["money_bank"]}]}
# user
Word: {{lemma}} ({{pos}})
List A: {{list_a}}
List B: {{list_b}}
