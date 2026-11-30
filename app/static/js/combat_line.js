// The combat page's line (pure; combat_page.js's drag uses it). Both sides
// stand in one line down the page: a card's slot is its top in half-card
// steps, a card is two steps tall, and two cards of one side never overlap.
// npcs.set_line on the server checks the same rules and compresses the same
// way, so what the drag shows is what gets saved.
(function () {
  "use strict";

  // Remove every half-step that no card covers, so the line starts at 0
  // and has no empty rows (npcs._compress's twin).
  function compress(slots) {
    var used = {};
    Object.keys(slots).forEach(function (side) {
      Object.keys(slots[side]).forEach(function (id) {
        used[slots[side][id]] = true;
        used[slots[side][id] + 1] = true;
      });
    });
    var rows = Object.keys(used).map(Number).sort(function (a, b) { return a - b; });
    var rank = {};
    rows.forEach(function (r, i) { rank[r] = i; });
    var out = {};
    Object.keys(slots).forEach(function (side) {
      out[side] = {};
      Object.keys(slots[side]).forEach(function (id) { out[side][id] = rank[slots[side][id]]; });
    });
    return out;
  }

  // Put card `id` of `side` at `slot`. A card of that side whose middle is
  // above the new top stays above it (and the moved card goes below it if
  // they would overlap); every card below is pushed down as far as needed.
  function place(slots, side, id, slot) {
    var mine = slots[side];
    var others = Object.keys(mine).filter(function (k) { return String(k) !== String(id); })
      .sort(function (a, b) { return mine[a] - mine[b]; });
    var above = others.filter(function (k) { return mine[k] + 1 <= slot; });
    var below = others.filter(function (k) { return mine[k] + 1 > slot; });
    var placed = {};
    var last = -2;
    above.forEach(function (k) { placed[k] = mine[k]; last = mine[k]; });
    last = placed[id] = Math.max(slot, last + 2, 0);
    below.forEach(function (k) { last = placed[k] = Math.max(mine[k], last + 2); });
    var next = {};
    Object.keys(slots).forEach(function (s) { next[s] = s === side ? placed : Object.assign({}, slots[s]); });
    return compress(next);
  }

  var api = { compress: compress, place: place };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  if (typeof window !== "undefined") window.L7RCombatLine = api;
})();
