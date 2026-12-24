// Link a test to the rule it proves. The quote must be the rule's exact words.
export const rule = (id, quote) => ({
  tag: `@${id}`,
  annotation: { type: 'rule', description: JSON.stringify({ id, quote }) },
});
