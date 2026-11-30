// The combat page's line helpers (app/static/js/combat_line.js).
const test = require('node:test');
const assert = require('node:assert');
const {compress, place} = require('../../app/static/js/combat_line.js');

const flat = {pcs: {1: 0, 2: 2, 3: 4}, npcs: {7: 0, 8: 2}};

test('compress: removes the rows no card covers and starts at 0', () => {
    assert.deepStrictEqual(compress({pcs: {1: 2, 2: 6}, npcs: {7: 3}}), {pcs: {1: 0, 2: 3}, npcs: {7: 1}});
    assert.deepStrictEqual(compress(flat), flat);
    assert.deepStrictEqual(compress({pcs: {}, npcs: {}}), {pcs: {}, npcs: {}});
});

test('place: half a step down staggers that card and pushes the rest of its side', () => {
    // The GM's Tuesday fight: each NPC between two PCs, from one drag.
    assert.deepStrictEqual(place(flat, 'npcs', 7, 1), {pcs: {1: 0, 2: 2, 3: 4}, npcs: {7: 1, 8: 3}});
});

test('place: the other side never moves', () => {
    const out = place(flat, 'pcs', 2, 3);
    assert.deepStrictEqual(out.npcs, flat.npcs);
    assert.deepStrictEqual(out.pcs, {1: 0, 2: 3, 3: 5});
});

test('place: a card passes another once its top is below that card\'s middle', () => {
    const pcs = {pcs: {1: 0, 2: 2, 3: 4}, npcs: {}};
    // Down: at 2 card 2 is still below (pushed down); at 3 it is above,
    // and card 1 lands under it (card 2 keeps its place).
    assert.deepStrictEqual(place(pcs, 'pcs', 1, 2).pcs, {1: 0, 2: 2, 3: 4});
    assert.deepStrictEqual(place(pcs, 'pcs', 1, 3).pcs, {2: 0, 1: 2, 3: 4});
    // Up: card 3 at 4 over card 2 at 2.
    assert.deepStrictEqual(place(pcs, 'pcs', 3, 3).pcs, {1: 0, 2: 2, 3: 4});
    assert.deepStrictEqual(place(pcs, 'pcs', 3, 2).pcs, {1: 0, 3: 2, 2: 4});
    // With the other side holding the top rows, the gap left above stays.
    assert.deepStrictEqual(place(flat, 'pcs', 1, 3).pcs, {2: 2, 1: 4, 3: 6});
});

test('place: never above the top, and the line stays compressed', () => {
    assert.deepStrictEqual(place({pcs: {1: 0}, npcs: {7: 1}}, 'npcs', 7, -1), {pcs: {1: 0}, npcs: {7: 0}});
    assert.deepStrictEqual(place({pcs: {1: 0}, npcs: {7: 0}}, 'npcs', 7, 9), {pcs: {1: 0}, npcs: {7: 2}});
});
