// The combat page's Alpine component (app/templates/group_combat.html,
// combat-design/design.md 4.5). Every NPC action is resolved on the server
// (app/routes/combat.py); this file only collects the GM's choices, posts
// them, and shows the result. The page polls its state every few seconds
// and redraws only when the server's `rev` moved.
(function () {
  "use strict";

  var POLL_MS = 4000;

  function pct(share) {
    return share == null ? "?" : Math.round(share * 100);
  }

  // op: what an Obsidian Portal lookup filled in (D46-D47), shown for the GM
  // to read before generating; null for an ordinary row.
  function newRow(share) {
    return {
      npc_type: "wave_man", count: 1, earned_xp: 50, roll_extra: true,
      combat_target: share.default, exact_share: false,
      op_ref: "", op: null, op_busy: false, op_error: "", op_candidates: [],
    };
  }

  // playerView: the GM's "Player view" tab (?view=player), shown as players
  // see it for screen sharing. It polls the public state, and keeps polling
  // while hidden: a shared window can count as hidden when it is covered.
  window.combatPage = function (groupId, gm, state, npcTypes, share, playerView) {
    return {
      groupId: groupId,
      gm: gm,
      playerView: !!playerView,
      state: state,
      npcTypes: npcTypes,
      share: share,
      busy: false,
      error: "",
      // What gm-assistant said about writing the last built NPCs' stats back
      // to Obsidian Portal: [{name, status, message}].
      backport: [],
      fightName: "",
      rows: [newRow(share)],
      roster: null,
      dlg: null,
      _timer: null,
      _roller: null,
      drag: null,
      lineMenu: null,

      start: function () {
        var self = this;
        this._timer = setInterval(function () { self.poll(); }, POLL_MS);
        // A tab coming back into view catches up at once, not a tick later.
        document.addEventListener("visibilitychange", function () {
          if (!document.hidden) self.poll();
        });
        // Striking lines follow every redraw, resize and card-height change.
        this.$watch("state", function () { self.$nextTick(function () { self.drawReach(); }); });
        window.addEventListener("resize", function () { self.drawReach(); });
        if (window.ResizeObserver && this.$refs.arena) {
          new ResizeObserver(function () { self.drawReach(); }).observe(this.$refs.arena);
        }
        this.$nextTick(function () { self.drawReach(); });
        window.addEventListener("message", function (e) {
          if (e.origin === window.location.origin && e.data && e.data.type === "l7r-npc-roller-closed") {
            self.onRollerClosed();
          }
        });
      },

      stateUrl: function () {
        return this.url("/state") + (this.playerView ? "?view=player" : "");
      },

      url: function (path) {
        return "/groups/" + this.groupId + "/combat" + (path || "");
      },

      poll: async function () {
        if (this.busy || this.drag || (document.hidden && !this.playerView)) return;
        try {
          var resp = await fetch(this.stateUrl(), { cache: "no-store" });
          if (!resp.ok) return;
          var data = await resp.json();
          if (data.rev !== this.state.rev) this.state = data;
        } catch (e) { /* the next tick tries again */ }
      },

      refresh: async function () {
        var resp = await fetch(this.stateUrl(), { cache: "no-store" });
        if (resp.ok) this.state = await resp.json();
      },

      // POST, then refresh the state. Returns the JSON body, or null on an
      // error (shown in the dialog if one is open, else on the page).
      post: async function (path, body) {
        this.busy = true;
        this.error = "";
        if (this.dlg) this.dlg.error = "";
        try {
          var resp = await fetch(this.url(path), {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(body || {}),
          });
          var data = await resp.json().catch(function () { return {}; });
          if (!resp.ok) {
            var msg = data.message || data.error || ("Request failed (" + resp.status + ")");
            if (this.dlg) this.dlg.error = msg; else this.error = msg;
            return null;
          }
          if (data.backport && data.backport.length) this.backport = data.backport;
          await this.refresh();
          return data;
        } finally {
          this.busy = false;
        }
      },

      // ---- helpers for the template ----
      pct: pct,
      // No page, or the backport switched off: most NPCs, so it stays quiet.
      backportQuiet: function (b) { return b.status === "no_record" || b.status === "off"; },
      voidText: function (c) {
        var extra = [];
        if (c.temp_void) extra.push("+" + c.temp_void + " temp");
        if (c.worldliness_void) extra.push("+" + c.worldliness_void + " worldliness");
        return c.void + "/" + c.void_max + (extra.length ? " (" + extra.join(", ") + ")" : "");
      },
      bonusText: function (b) {
        if (b.left !== undefined) return b.name + ": " + b.left + "/" + b.max;
        return b.name + (b.used ? ": used" : ": ready");
      },
      // A player's view of an NPC's dice: the spent ones (public, with
      // their values), then a "?" for each action known from earlier rounds.
      publicDice: function (npc) {
        var out = (npc.spent_dice || []).map(function (v) { return { value: v, spent: true }; });
        for (var i = 0; i < (npc.unknown_dice || 0); i++) out.push({ value: "?", spent: false });
        return out;
      },
      // Who at the table knows an NPC's next action, and why.
      nextActionTitle: function (npc) {
        var who = (npc.next_action && npc.next_action.known_by || []).join(", ");
        return "Its next action, known to " + who + " (Kakita 3rd Dan: anyone within striking range;"
          + " Kitsuki 4th Dan: everyone)";
      },
      // The GM's tooltip on an NPC's name: what it is and how its XP went.
      buildText: function (npc) {
        var s = npc.type + ", " + npc.earned_xp + " earned XP (" + npc.total_xp + " total)";
        if (npc.combat_share == null) return s;
        var combat = pct(npc.combat_share);
        return s + ", " + combat + "% combat / " + (100 - combat) + "% non-combat";
      },
      gmActionText: function (a) {
        var d = a.detail || {};
        var s = "R" + a.round + " " + a.npc + ": " + a.label;
        if (a.target) s += " on " + a.target;
        if (a.total !== null && a.total !== undefined) s += " " + a.total;
        if (d.effective_tn !== undefined) s += " vs " + d.effective_tn;
        if (d.outcome) s += " (" + d.outcome + ")";
        if (d.damage !== undefined) s += ", " + d.damage + " damage";
        if (d.serious_wounds) s += " + " + d.serious_wounds + " serious wound" + (d.serious_wounds === 1 ? "" : "s");
        if (d.void) s += ", " + d.void + " void";
        return s;
      },

      // ---- fight ----
      startFight: async function (replace) {
        var data = await this.post("/start", { name: this.fightName, replace: replace });
        if (data === null && /still going/.test(this.error)) {
          if (window.confirm(this.error)) {
            this.error = "";
            await this.startFight(true);
          }
        }
      },
      endFight: async function () {
        if (!window.confirm("End this fight? Its NPCs stay in the roster.")) return;
        await this.post("/end");
        if (this.roster !== null) await this.loadRoster();
      },
      newRound: async function () { await this.post("/new-round"); },
      rollInitiative: async function (npc) { await this.post("/npcs/" + npc.id + "/initiative"); },

      // ---- builder ----
      addRow: function () { this.rows.push(newRow(this.share)); },
      // Fill a row from an Obsidian Portal character: one NPC, its name, its
      // exact earned XP (no extra roll), traits and recorded stats. A school
      // the conventions cannot map leaves the type blank for the GM.
      lookUpOp: async function (row, ref) {
        if (ref !== undefined) row.op_ref = ref;
        if (!row.op_ref.trim()) return;
        row.op_busy = true;
        row.op_error = "";
        row.op_candidates = [];
        try {
          var resp = await fetch(this.url("/op-character?ref=" + encodeURIComponent(row.op_ref.trim())),
                                 { cache: "no-store" });
          var data = await resp.json().catch(function () { return {}; });
          if (!resp.ok) {
            row.op_error = data.error || ("Lookup failed (" + resp.status + ")");
            row.op_candidates = data.candidates || [];
            return;
          }
          var op = data.row;
          row.op = op;
          row.npc_type = op.npc_type || "";
          row.count = 1;
          row.roll_extra = false;
          if (op.earned_xp !== null) row.earned_xp = op.earned_xp;
        } finally {
          row.op_busy = false;
        }
      },
      clearOp: function (row) {
        Object.assign(row, newRow(this.share), {
          combat_target: row.combat_target, exact_share: row.exact_share,
        });
      },
      recordedText: function (recorded) {
        return Object.keys(recorded || {}).map(function (k) { return k + " " + recorded[k]; }).join(", ");
      },
      generate: async function () {
        var blank = this.rows.find(function (r) { return !r.npc_type; });
        if (blank) {
          this.error = "Pick a type for " + (blank.op ? blank.op.name : "every row") + " first.";
          return;
        }
        var rows = this.rows.map(function (r) {
          var row = {
            npc_type: r.npc_type, count: r.count, earned_xp: r.earned_xp,
            roll_extra: !!r.roll_extra, combat_target: r.combat_target,
          };
          if (r.exact_share) row.combat_share = r.combat_target;
          if (r.op) {
            row.names = [r.op.name];
            row.traits = r.op.traits;
            row.recorded = r.op.recorded;
            if (r.op.slug) row.op_slug = r.op.slug;  // the server fetches its portrait
          }
          return row;
        });
        var data = await this.post("/generate", { rows: rows });
        if (data !== null) {
          this.rows = [newRow(this.share)];
          if (this.roster !== null) await this.loadRoster();
        }
      },

      // ---- roster ----
      loadRoster: async function () {
        var resp = await fetch(this.url("/roster"), { cache: "no-store" });
        if (!resp.ok) return;
        var data = await resp.json();
        this.roster = data.npcs.map(function (r) { r.gained = 0; return r; });
      },
      bringBack: async function (r) {
        var data = await this.post("/roster/" + r.id + "/bring-back", { gained_xp: r.gained || 0 });
        if (data !== null) await this.loadRoster();
      },
      deleteNpc: async function (r) {
        if (!window.confirm("Delete " + r.name + " for good?")) return;
        var data = await this.post("/roster/" + r.id + "/delete");
        if (data !== null) await this.loadRoster();
      },

      // ---- NPC card controls ----
      // The portrait of the NPC's Obsidian Portal record, found by its name.
      headshotFromOp: async function (npc) {
        await this.post("/npcs/" + npc.id + "/headshot", {});
      },
      setStatus: async function (npc, status, closeAfter) {
        var data = await this.post("/npcs/" + npc.id + "/status", { status: status });
        if (data !== null && closeAfter) this.closeDialog();
      },
      removeNpc: async function (npc) {
        if (!window.confirm(npc.name + " leaves this fight (they stay in the roster)?")) return;
        await this.post("/npcs/" + npc.id + "/remove");
      },

      // ---- striking distance: undirected PC <-> NPC lines ----
      // The pairs to draw: the GM's while their switch is on; players only
      // ever receive them while it is on.
      reachPairs: function () {
        if (this.gm && !this.state.show_reach) return [];
        return this.state.reach || [];
      },
      reachShown: function () { return this.reachPairs().length > 0; },
      hasReach: function (pc, npc) {
        return (this.state.reach || []).some(function (p) { return p[0] === pc && p[1] === npc; });
      },
      reachNames: function (side, id) {
        var mine = side === "pcs" ? 0 : 1;
        var others = side === "pcs" ? this.state.npcs : this.state.pcs;
        var ids = this.reachPairs().filter(function (p) { return p[mine] === id; })
          .map(function (p) { return p[1 - mine]; });
        return others.filter(function (o) { return ids.indexOf(o.id) >= 0; })
          .map(function (o) { return o.name; });
      },
      toggleReach: async function (pc, npc, on) {
        await this.post("/reach", { pc_id: pc, npc_id: npc, on: on });
      },
      // The other duelist of a PC ("pcs") or an NPC ("npcs"), by id, or null.
      duelOf: function (side, id) {
        var mine = side === "pcs" ? 0 : 1;
        var pair = (this.state.duels || []).find(function (p) { return p[mine] === id; });
        return pair ? pair[1 - mine] : null;
      },
      duelName: function (side, id) {
        var other = this.duelOf(side, id);
        var list = side === "pcs" ? this.state.npcs : this.state.pcs;
        var found = list.find(function (o) { return o.id === other; });
        return found ? found.name : "";
      },
      // A Kitsune Warden's optional blessing entry for this phase, or null.
      optionalBlessing: function (pc) {
        return (pc.phase_abilities || []).find(function (a) { return a.kind === "blessing" && a.optional; }) || null;
      },
      movePhase: async function (delta) { await this.post("/phase", { delta: delta }); },
      // A Priest's "Bless a combat phase" pick for the current phase ("" takes it back).
      setBlessing: async function (pc, kind) {
        await this.post("/fight/" + pc.id + "/blessing", { kind: kind || null });
      },
      setDuel: async function (pc, npcId) {
        await this.post("/duel", { pc_id: pc.id, npc_id: npcId ? parseInt(npcId, 10) : null });
      },
      setWeapon: async function (pc, rolled, kept) {
        await this.post("/weapon", { pc_id: pc.id, rolled: rolled, kept: kept });
      },
      setShowReach: async function (visible) {
        this.closeLineMenu();
        await this.post("/reach-visible", { visible: visible });
      },
      closeLineMenu: function () {
        if (!this.lineMenu) return;
        this.lineMenu = null;
        this.drawReach();
      },
      removeLine: async function () {
        var m = this.lineMenu;
        this.lineMenu = null;
        if (m) await this.toggleReach(m.pc, m.npc, false);
      },
      // Draw each pair as a curve from the PC card's right edge to the NPC
      // card's left edge, across the strip between the columns. A card's
      // lines fan out along its edge in the order of the cards they reach,
      // so they do not meet in one point or cross needlessly.
      drawReach: function () {
        var svg = this.$refs.reachSvg, arena = this.$refs.arena;
        if (!svg || !arena) return;
        while (svg.firstChild) svg.removeChild(svg.firstChild);
        var pairs = this.reachPairs();
        if (!pairs.length || window.innerWidth < 1024) return;
        var self = this, NS = "http://www.w3.org/2000/svg";
        var box = arena.getBoundingClientRect();
        var card = function (side, id) {
          return arena.querySelector('[data-testid="' + side + '-card-' + id + '"]');
        };
        var rect = {};
        pairs.forEach(function (p) {
          [["pc", p[0]], ["npc", p[1]]].forEach(function (k) {
            var key = k[0] + k[1];
            if (!(key in rect)) { var el = card(k[0], k[1]); rect[key] = el ? el.getBoundingClientRect() : null; }
          });
        });
        var mid = function (r) { return r.top + r.height / 2; };
        var anchor = function (side, id, otherSide, otherId) {
          var mine = pairs.filter(function (p) { return p[side === "pc" ? 0 : 1] === id; })
            .map(function (p) { return p[side === "pc" ? 1 : 0]; })
            .filter(function (o) { return rect[otherSide + o]; })
            .sort(function (a, b) { return mid(rect[otherSide + a]) - mid(rect[otherSide + b]); });
          var r = rect[side + id], i = mine.indexOf(otherId);
          return r.top + r.height * (0.2 + 0.6 * (i + 1) / (mine.length + 1)) - box.top;
        };
        pairs.forEach(function (p) {
          var a = rect["pc" + p[0]], b = rect["npc" + p[1]];
          if (!a || !b) return;
          var x1 = a.right - box.left, x2 = b.left - box.left;
          var y1 = anchor("pc", p[0], "npc", p[1]), y2 = anchor("npc", p[1], "pc", p[0]);
          var mx = (x1 + x2) / 2;
          var d = "M " + x1 + " " + y1 + " C " + mx + " " + y1 + ", " + mx + " " + y2 + ", " + x2 + " " + y2;
          var on = self.lineMenu && self.lineMenu.pc === p[0] && self.lineMenu.npc === p[1];
          var line = document.createElementNS(NS, "path");
          line.setAttribute("d", d);
          line.setAttribute("fill", "none");
          // Theme colours go in style: SVG attributes do not resolve var().
          line.style.stroke = on ? "rgb(var(--color-accent))" : "rgb(var(--color-ink) / 0.45)";
          line.setAttribute("stroke-width", on ? "3.5" : "2");
          line.setAttribute("stroke-linecap", "round");
          line.setAttribute("data-testid", "reach-line-" + p[0] + "-" + p[1]);
          svg.appendChild(line);
          [[x1, y1], [x2, y2]].forEach(function (pt) {
            var dot = document.createElementNS(NS, "circle");
            dot.setAttribute("cx", pt[0]); dot.setAttribute("cy", pt[1]); dot.setAttribute("r", on ? "4" : "3");
            dot.style.fill = on ? "rgb(var(--color-accent))" : "rgb(var(--color-ink) / 0.45)";
            svg.appendChild(dot);
          });
          if (!self.gm) return;
          // The GM clicks a line (on a wide invisible stroke) to remove it.
          var hit = document.createElementNS(NS, "path");
          hit.setAttribute("d", d);
          hit.setAttribute("fill", "none");
          hit.setAttribute("stroke", "transparent");
          hit.setAttribute("stroke-width", "14");
          hit.setAttribute("data-testid", "reach-hit-" + p[0] + "-" + p[1]);
          hit.style.pointerEvents = "stroke";
          hit.style.cursor = "pointer";
          hit.addEventListener("click", function (e) {
            e.stopPropagation();
            var pc = self.state.pcs.find(function (c) { return c.id === p[0]; });
            var npc = self.state.npcs.find(function (c) { return c.id === p[1]; });
            self.lineMenu = { pc: p[0], npc: p[1], x: e.clientX - box.left, y: e.clientY - box.top,
                              label: (pc ? pc.name : "?") + " \u2194 " + (npc ? npc.name : "?") };
            self.drawReach();
          });
          svg.appendChild(hit);
        });
      },

      // ---- the line: where each card stands ----
      // Both sides stand in one line down the page (npcs.line_slots): a
      // card's slot is its top in half-card steps and a card is two steps
      // tall, so an NPC at slot 1 stands between the PCs at 0 and 2. On a
      // wide screen the arena is one grid and the sections are
      // display:contents, so a card's grid-row is its slot (row 1 holds the
      // headings). Inline style, not a class: a built class name is purged.
      cardStyle: function (side, c) {
        return "grid-row: " + ((c.slot || 0) + 2) + " / span 2; grid-column: " + (side === "pcs" ? 1 : 3);
      },

      // ---- standing order: the GM drags a card by its grip ----
      // Pointer events (mouse and touch alike). Each side moves only within
      // its own column, so a PC can never land among the NPCs. On a wide
      // screen the drag places the card anywhere in the line, half a card
      // at a time (shoulder to shoulder with the other side); stacked on a
      // narrow one, it only reorders its side.
      startDrag: function (event, side, id) {
        if (!this.gm) return;
        event.preventDefault();
        var self = this;
        var el = event.target.closest("[data-order-id]");
        this.drag = { side: side, id: id, line: window.innerWidth >= 1024,
                      offset: el ? event.clientY - el.getBoundingClientRect().top : 0 };
        // The line as it stood when the drag began: every move is placed
        // against THAT, or the card below, pushed ahead of the pointer,
        // could never be passed.
        if (this.drag.line) {
          this.drag.base = this.lineSlots();
          this.drag.rows = this.slotTops();
        }
        var move = function (e) { self.dragTo(e.clientY); };
        var up = function () {
          window.removeEventListener("pointermove", move);
          window.removeEventListener("pointerup", up);
          window.removeEventListener("pointercancel", up);
          self.endDrag();
        };
        window.addEventListener("pointermove", move);
        window.addEventListener("pointerup", up);
        window.addEventListener("pointercancel", up);
      },
      dragTo: function (y) {
        var d = this.drag;
        if (!d) return;
        if (d.line) return this.dragInLine(y);
        var list = this.state[d.side];
        var from = list.findIndex(function (c) { return c.id === d.id; });
        // The new place is how many OTHER cards on this side sit above the pointer.
        var cards = document.querySelectorAll('[data-order-side="' + d.side + '"] [data-order-id]');
        var to = 0;
        cards.forEach(function (el, i) {
          if (i === from) return;
          var r = el.getBoundingClientRect();
          if (y > r.top + r.height / 2) to++;
        });
        if (to === from || from < 0) return;
        var moved = list.splice(from, 1)[0];
        list.splice(to, 0, moved);
        d.moved = true;
        var self = this;
        this.$nextTick(function () { self.drawReach(); });
      },
      // Each slot's row top, relative to the arena (row 1 holds the headings),
      // from the grid's own track sizes.
      slotTops: function () {
        var css = window.getComputedStyle(this.$refs.arena);
        var rows = css.gridTemplateRows.split(" ").map(parseFloat).filter(function (n) { return !isNaN(n); });
        var gap = parseFloat(css.rowGap) || 0;
        var tops = [], at = 0;
        rows.forEach(function (h, r) {
          if (r >= 1) tops.push(at);
          at += h + gap;
        });
        tops.push(at);  // just past the end
        return tops;
      },
      // The slot whose row top (as the drag began) is nearest the dragged card's top.
      dragInLine: function (y) {
        var d = this.drag;
        var want = y - d.offset - this.$refs.arena.getBoundingClientRect().top;
        var best = 0, bestDist = Infinity;
        d.rows.forEach(function (top, slot) {
          var dist = Math.abs(want - top);
          if (dist < bestDist) { bestDist = dist; best = slot; }
        });
        var slots = window.L7RCombatLine.place(d.base, d.side, d.id, best);
        if (!this.lineChanged(slots)) return;
        var self = this;
        ["pcs", "npcs"].forEach(function (side) {
          self.state[side].forEach(function (c) { c.slot = slots[side][c.id]; });
          // The page order follows the line (the stacked narrow layout, tests).
          self.state[side].sort(function (a, b) { return a.slot - b.slot; });
        });
        d.moved = true;
        this.$nextTick(function () { self.drawReach(); });
      },
      lineChanged: function (slots) {
        var self = this;
        return ["pcs", "npcs"].some(function (side) {
          return self.state[side].some(function (c) { return c.slot !== slots[side][c.id]; });
        });
      },
      lineSlots: function () {
        var out = { pcs: {}, npcs: {} }, self = this;
        ["pcs", "npcs"].forEach(function (side) {
          self.state[side].forEach(function (c) { out[side][c.id] = c.slot || 0; });
        });
        return out;
      },
      endDrag: async function () {
        var d = this.drag;
        this.drag = null;
        if (!d || !d.moved) return;
        var data = d.line
          ? await this.post("/order", { slots: this.lineSlots() })
          : await this.post("/order", { side: d.side, ids: this.state[d.side].map(function (c) { return c.id; }) });
        if (data === null) await this.refresh();
      },

      // ---- Kakita Duelist phase-0 options (the card's kebab) ----
      // Why an option is greyed out, or "" when it can be taken: both are
      // phase 0 only; the interrupt costs the 2 highest unspent dice, the
      // 5th Dan contest is once per round.
      kakitaInterruptWhy: function (who) {
        if (!this.state.encounter || (this.state.encounter.phase || 0) !== 0) return "Only in phase 0";
        var free = (who.action_dice || []).filter(function (d) { return !d.spent && !d.athletics_only; });
        return free.length >= 2 ? "" : "Needs 2 unspent action dice";
      },
      kakitaFifthWhy: function (who) {
        if (!this.state.encounter || (this.state.encounter.phase || 0) !== 0) return "Only in phase 0";
        return who.kakita && who.kakita.fifth_dan_used ? "Already used this round" : "";
      },

      // ---- the NPC roll overlay ----
      // A character's dice, light wounds, initiative and rolls use the
      // sheet's OWN die menu, light-wounds modal, roll menu and roll modals
      // (one implementation): served for that character by /roller/{id} and
      // laid over this page in a full-window, transparent iframe. ``die``
      // opens that die's menu just under the clicked die; mode "initiative"
      // the initiative menu there; otherwise the light-wounds modal (its
      // wound check is the sheet's). The GM may open any NPC or PC; a
      // player only a PC they can edit. The overlay says when nothing is
      // open any more; then it goes and the state refreshes.
      openRoller: function (who, die, event, mode) {
        this.closeRoller();
        var r = event.currentTarget.getBoundingClientRect();
        var at = "&x=" + Math.round(r.left + r.width / 2) + "&y=" + Math.round(r.bottom);
        var query = mode === "initiative" ? "?initiative=1" + at
          : mode === "kakita_interrupt" ? "?kakita=interrupt" + at
          : mode === "kakita_5th" ? "?kakita=5th" + at
          : die !== null ? "?die=" + die + at : "?wounds=1";
        var frame = document.createElement("iframe");
        frame.src = this.url("/roller/" + who.id) + query;
        frame.title = who.name;
        frame.setAttribute("data-testid", "npc-roller-frame");
        frame.style.cssText = "position:fixed;inset:0;width:100vw;height:100vh;border:0;" +
          "z-index:60;background:transparent;color-scheme:normal";
        frame.allowTransparency = true;
        document.body.appendChild(frame);
        this._roller = { frame: frame, id: who.id };
      },
      closeRoller: function () {
        if (this._roller) this._roller.frame.remove();
        this._roller = null;
      },
      onRollerClosed: async function () {
        var npcId = this._roller && this._roller.id;
        this.closeRoller();
        await this.refresh();
        // At 2 x Earth serious wounds the GM says unconscious or dead (D9).
        var npc = (this.state.npcs || []).find(function (n) { return n.id === npcId; });
        if (npc && npc.status === "fighting" && npc.serious_wounds >= npc.max_serious_wounds) {
          this.promptDown(npc);
        }
      },

      // ---- dialogs ----
      openDialog: function (kind, npc) {
        var d = { kind: kind, npc: npc, error: "" };
        if (kind === "adjust") {
          d.light = npc.light_wounds; d.serious = npc.serious_wounds; d.voidPts = npc.void;
        }
        if (kind === "rebuild") { d.earned = npc.earned_xp; d.share = pct(npc.combat_share); }
        if (kind === "rename") d.name = npc.name;
        this.dlg = d;
      },
      closeDialog: function () { this.dlg = null; },
      dialogTitle: function () {
        if (!this.dlg) return "";
        var titles = {
          down: this.dlg.npc.name + " is down",
          adjust: "Adjust " + this.dlg.npc.name,
          rebuild: "Rebuild " + this.dlg.npc.name,
          rename: "Rename " + this.dlg.npc.name,
        };
        return titles[this.dlg.kind] || "";
      },

      promptDown: function (npc) {
        this.dlg = { kind: "down", npc: npc, error: "" };
      },
      saveAdjust: async function () {
        var d = this.dlg;
        var data = await this.post("/npcs/" + d.npc.id + "/tracking",
                                   { light: d.light, serious: d.serious, void: d.voidPts });
        if (data === null) return;
        if (data.down_prompt) this.promptDown(d.npc); else this.closeDialog();
      },
      saveRebuild: async function () {
        var d = this.dlg;
        var data = await this.post("/npcs/" + d.npc.id + "/rebuild",
                                   { earned_xp: d.earned, combat_share: d.share });
        if (data !== null) this.closeDialog();
      },
      saveRename: async function () {
        var d = this.dlg;
        var data = await this.post("/npcs/" + d.npc.id + "/rename", { name: d.name });
        if (data !== null) this.closeDialog();
      },
    };
  };
})();
