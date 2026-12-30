// Exact checks only. The wording "rubric" of each case is for a second model,
// which is added together with the chat itself.
export function grade(expect, result) {
  const failures = [];
  const text = result.text ?? '';
  const tools = result.tools ?? [];

  for (const tool of expect.tools ?? []) {
    if (!tools.includes(tool)) failures.push(`missing tool: ${tool}`);
  }
  for (const tool of expect.forbiddenTools ?? []) {
    if (tools.includes(tool)) failures.push(`forbidden tool: ${tool}`);
  }
  for (const part of expect.contains ?? []) {
    if (!text.includes(part)) failures.push(`missing text: ${part}`);
  }
  if (expect.containsAny && !expect.containsAny.some((part) => text.includes(part))) {
    failures.push(`missing any of: ${expect.containsAny.join(', ')}`);
  }
  for (const part of expect.notContains ?? []) {
    if (text.includes(part)) failures.push(`forbidden text: ${part}`);
  }
  for (const [name, value] of Object.entries(expect.fields ?? {})) {
    const actual = result.fields?.[name];
    if (actual !== value) failures.push(`field ${name}: expected ${value}, got ${actual}`);
  }
  if (expect.status && result.status !== expect.status) {
    failures.push(`status: expected ${expect.status}, got ${result.status}`);
  }

  return { pass: failures.length === 0, failures };
}
