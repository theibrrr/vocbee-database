export const meta = {
  name: 'wabeely-content-review',
  description: 'Review every Wabeely EN-TR sense batch, then a skeptical second reviewer checks each proposed fix',
  phases: [
    { title: 'Review', detail: 'one reviewer per batch file reads every entry and proposes fixes' },
    { title: 'Verify', detail: 'a second reviewer accepts, rejects or amends each proposed fix' },
  ],
}

const FIX = {
  type: 'object',
  properties: {
    key: { type: 'string' },
    field: { type: 'string', enum: ['definition', 'example', 'translation', 'cefr', 'game_eligible', 'drop_sense'] },
    new_value: { type: 'string' },
    form_used: { type: 'string' },
    alternatives: { type: 'array', items: { type: 'string' } },
    severity: { type: 'string', enum: ['error', 'improvement'] },
    reason: { type: 'string' },
  },
  required: ['key', 'field', 'new_value', 'severity', 'reason'],
}
const REVIEW_SCHEMA = {
  type: 'object',
  properties: {
    batch: { type: 'string' },
    reviewed: { type: 'integer' },
    fixes: { type: 'array', items: FIX },
  },
  required: ['batch', 'reviewed', 'fixes'],
}
const VERDICT_SCHEMA = {
  type: 'object',
  properties: {
    decisions: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          key: { type: 'string' },
          field: { type: 'string' },
          verdict: { type: 'string', enum: ['accept', 'reject', 'amend'] },
          new_value: { type: 'string' },
          form_used: { type: 'string' },
          alternatives: { type: 'array', items: { type: 'string' } },
          reason: { type: 'string' },
        },
        required: ['key', 'field', 'verdict', 'new_value', 'reason'],
      },
    },
  },
  required: ['decisions'],
}

const RULES = '/home/claude/review/RULES.md'   // değiştir: RULES.md yolu
const DIR = '/home/claude/review/batches'      // değiştir: batch klasörü

const reviewPrompt = (b) => `You are an expert lexicographer of English and Turkish reviewing a learner's dictionary.
First read the rules in ${RULES}. Then read the whole batch file ${DIR}/${b}.txt (use the Read tool; read all of it, every entry).
Check EVERY entry against the rules, considering its sibling senses (the other entries under the same "## WORD").
Return: batch="${b}", reviewed = the number of entries you checked, and fixes = only the entries with a real problem, one object per field to change, with the corrected value.
Keys must be copied exactly from the square brackets, e.g. "bank:money_institution". Be conservative and precise.`

const verifyPrompt = (b, fixes) => `You are a second, skeptical reviewer of a learner's dictionary (English words, Turkish translations).
Read the rules in ${RULES} and the batch file ${DIR}/${b}.txt for the full entries and their sibling senses.
Another reviewer proposed the fixes below. For EACH fix decide:
- accept: the original really has the problem and the new value is correct and clearly better;
- amend: there is a real problem but the new value needs correcting; give the corrected new_value (and form_used / alternatives where relevant);
- reject: the original is acceptable, or the new value is not better or breaks a rule.
Check every new value against the rules (definition: no word-family members, at most 15 words, lower-case start, verbs start with "to"; example: 5-12 words, the word exactly once, natural; Turkish: natural, correct spelling, fits the example). When in doubt, reject.
Return one decision per proposed fix, copying key and field exactly. For accept, copy the proposed new_value (and form_used / alternatives).

Proposed fixes (JSON):
${JSON.stringify(fixes, null, 1)}`

const batches = args
log(`Reviewing ${batches.length} batches`)

const results = await pipeline(
  batches,
  (b) => agent(reviewPrompt(b), { label: `review:${b}`, phase: 'Review', schema: REVIEW_SCHEMA }),
  async (rev, b) => {
    if (!rev) return { batch: b, reviewed: 0, fixes: [], decisions: [], failed: true }
    if (!rev.fixes.length) return { ...rev, batch: b, decisions: [] }
    const v = await agent(verifyPrompt(b, rev.fixes), { label: `verify:${b}`, phase: 'Verify', schema: VERDICT_SCHEMA })
    return { ...rev, batch: b, decisions: v ? v.decisions : [], verify_failed: !v }
  },
)
const done = results.filter(Boolean)
const proposed = done.reduce((n, r) => n + r.fixes.length, 0)
const kept = done.reduce((n, r) => n + r.decisions.filter(d => d.verdict !== 'reject').length, 0)
log(`Reviewed ${done.reduce((n, r) => n + r.reviewed, 0)} entries; proposed ${proposed} fixes, ${kept} accepted or amended`)
return done