import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';

const read = (path) => readFileSync(new URL(`../${path}`, import.meta.url), 'utf8');
const lines = (path) => read(path).split(/\r?\n/).filter(Boolean);

test('.env.example lists names without values', () => {
  for (const line of lines('.env.example')) assert.match(line, /^[A-Z_]+=$/);
});

test('.env is ignored by git', () => {
  assert.ok(lines('.gitignore').includes('.env'));
});

test('there are at least 30 eval cases with unique ids and existing files', () => {
  const cases = JSON.parse(read('evals/cases.json'));
  assert.ok(cases.length >= 30);
  assert.equal(new Set(cases.map((c) => c.id)).size, cases.length);
  for (const c of cases) {
    assert.ok(c.expect && c.rubric, c.id);
    if (c.file) assert.ok(existsSync(new URL(`../evals/${c.file}`, import.meta.url)), c.file);
  }
});
