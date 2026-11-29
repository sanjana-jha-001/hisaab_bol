// Run with: node --test tests/
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { messageFromResponse } from '../src/lib/errors.js';

test('simple string detail is shown as-is', () => {
  assert.equal(messageFromResponse(400, { detail: 'Please provide voice transcript or text.' }),
    'Please provide voice transcript or text.');
});

test('validation list shows readable messages, not [object Object]', () => {
  const body = { detail: [{ type: 'string_too_short', loc: ['body', 'employer'], msg: 'String should have at least 2 characters' }] };
  const message = messageFromResponse(422, body);
  assert.equal(message, 'String should have at least 2 characters');
  assert.ok(!message.includes('[object Object]'));
});

test('several validation errors are joined', () => {
  const body = { detail: [{ msg: 'A' }, { msg: 'B' }] };
  assert.equal(messageFromResponse(422, body), 'A; B');
});

test('empty or non-JSON body falls back to status code', () => {
  assert.equal(messageFromResponse(500, null), 'Request failed (500)');
  assert.equal(messageFromResponse(500, {}), 'Request failed (500)');
  assert.equal(messageFromResponse(503, { detail: '   ' }), 'Request failed (503)');
});
