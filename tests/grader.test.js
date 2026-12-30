import { test } from 'node:test';
import assert from 'node:assert/strict';
import { grade } from '../evals/grader.js';

test('passes when tools and text match', () => {
  const result = grade({ tools: ['get_product'], contains: ['48'] }, { tools: ['get_product'], text: '48 ₪' });
  assert.equal(result.pass, true);
});

test('fails on a missing tool and on forbidden text', () => {
  const result = grade({ tools: ['get_product'], notContains: ['42'] }, { tools: [], text: '42 ₪' });
  assert.equal(result.failures.length, 2);
});

test('fails when an unreadable invoice field is invented', () => {
  const result = grade({ fields: { unitCost: null } }, { fields: { unitCost: 25 } });
  assert.equal(result.pass, false);
});
