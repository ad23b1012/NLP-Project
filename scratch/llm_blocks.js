// Custom TurboWarp Extension for "The 5-Head Story Council"
// Load in TurboWarp Desktop:
//   1. Settings -> Desktop Settings -> enable "Allow extensions to access any website"
//   2. Add Extension -> Custom Extension -> paste http://127.0.0.1:8000/llm_blocks.js
//      (or load this file directly with the sandbox disabled).

(function (Scratch) {
  "use strict";

  if (!Scratch.extensions.unsandboxed) {
    throw new Error("Story Council AI must run unsandboxed in TurboWarp.");
  }

  class StoryCouncilExtension {
    constructor() {
      this.serverUrl = "http://127.0.0.1:8000";
      this.mutedHeads = new Set();
      this.lastStep = null;
      this.lastFriends = [];
    }

    getInfo() {
      return {
        id: "storyCouncilAI",
        name: "Story Council AI",
        color1: "#4C6EF5",
        color2: "#3B5BDB",
        color3: "#364FC7",
        blocks: [
          {
            opcode: "setServerUrl",
            blockType: Scratch.BlockType.COMMAND,
            text: "set AI server URL to [URL]",
            arguments: {
              URL: { type: Scratch.ArgumentType.STRING, defaultValue: "http://127.0.0.1:8000" },
            },
          },
          {
            opcode: "thinkNextWord",
            blockType: Scratch.BlockType.COMMAND,
            text: "ask 5 heads (always #1) for [PROMPT] temp [TEMP] mode [MODE] no-echo [PEN]",
            arguments: {
              PROMPT: {
                type: Scratch.ArgumentType.STRING,
                defaultValue: "Once upon a time, a little dog",
              },
              TEMP: { type: Scratch.ArgumentType.NUMBER, defaultValue: 0.8 },
              MODE: {
                type: Scratch.ArgumentType.STRING,
                menu: "modeMenu",
                defaultValue: "transformer",
              },
              PEN: { type: Scratch.ArgumentType.NUMBER, defaultValue: 1.2 },
            },
          },
          {
            opcode: "shakeCupNextWord",
            blockType: Scratch.BlockType.COMMAND,
            text: "shake cup & draw next word for [PROMPT] temp [TEMP] mode [MODE] no-echo [PEN]",
            arguments: {
              PROMPT: {
                type: Scratch.ArgumentType.STRING,
                defaultValue: "Once upon a time, a little dog",
              },
              TEMP: { type: Scratch.ArgumentType.NUMBER, defaultValue: 0.8 },
              MODE: {
                type: Scratch.ArgumentType.STRING,
                menu: "modeMenu",
                defaultValue: "transformer",
              },
              PEN: { type: Scratch.ArgumentType.NUMBER, defaultValue: 1.2 },
            },
          },
          "---",
          {
            opcode: "winningWord",
            blockType: Scratch.BlockType.REPORTER,
            text: "winning next word",
          },
          {
            opcode: "updatedStory",
            blockType: Scratch.BlockType.REPORTER,
            text: "updated story",
          },
          {
            opcode: "councilTopChoices",
            blockType: Scratch.BlockType.REPORTER,
            text: "council top choices",
          },
          "---",
          {
            opcode: "headTopWord",
            blockType: Scratch.BlockType.REPORTER,
            text: "head [HEAD] top word",
            arguments: {
              HEAD: { type: Scratch.ArgumentType.NUMBER, menu: "headMenu", defaultValue: "1" },
            },
          },
          {
            opcode: "headProbability",
            blockType: Scratch.BlockType.REPORTER,
            text: "head [HEAD] probability %",
            arguments: {
              HEAD: { type: Scratch.ArgumentType.NUMBER, menu: "headMenu", defaultValue: "1" },
            },
          },
          {
            opcode: "headLookedAt",
            blockType: Scratch.BlockType.REPORTER,
            text: "head [HEAD] looked at word",
            arguments: {
              HEAD: { type: Scratch.ArgumentType.NUMBER, menu: "headMenu", defaultValue: "1" },
            },
          },
          {
            opcode: "headSentence",
            blockType: Scratch.BlockType.REPORTER,
            text: "head [HEAD] readable sentence",
            arguments: {
              HEAD: { type: Scratch.ArgumentType.NUMBER, menu: "headMenu", defaultValue: "1" },
            },
          },
          {
            opcode: "setHeadSleeping",
            blockType: Scratch.BlockType.COMMAND,
            text: "put head [HEAD] to sleep? [SLEEPING]",
            arguments: {
              HEAD: { type: Scratch.ArgumentType.NUMBER, menu: "headMenu", defaultValue: "1" },
              SLEEPING: { type: Scratch.ArgumentType.STRING, menu: "sleepMenu", defaultValue: "yes" },
            },
          },
          {
            opcode: "resetSleepingHeads",
            blockType: Scratch.BlockType.COMMAND,
            text: "wake up all 5 heads",
          },
          {
            opcode: "isHeadSleeping",
            blockType: Scratch.BlockType.BOOLEAN,
            text: "is head [HEAD] sleeping?",
            arguments: {
              HEAD: { type: Scratch.ArgumentType.NUMBER, menu: "headMenu", defaultValue: "1" },
            },
          },
          {
            opcode: "areAllHeadsSleeping",
            blockType: Scratch.BlockType.BOOLEAN,
            text: "are all 5 heads sleeping?",
          },
          {
            opcode: "activeHeadCount",
            blockType: Scratch.BlockType.REPORTER,
            text: "awake heads count",
          },
          "---",
          {
            opcode: "layerPrediction",
            blockType: Scratch.BlockType.REPORTER,
            text: "layer [LAYER] top guess",
            arguments: {
              LAYER: { type: Scratch.ArgumentType.NUMBER, menu: "layerMenu", defaultValue: "1" },
            },
          },
          {
            opcode: "findWordFriends",
            blockType: Scratch.BlockType.REPORTER,
            text: "word friends for [WORD]",
            arguments: {
              WORD: { type: Scratch.ArgumentType.STRING, defaultValue: "dog" },
            },
          },
          {
            opcode: "appendWordToStory",
            blockType: Scratch.BlockType.REPORTER,
            text: "append [WORD] to story [STORY]",
            arguments: {
              WORD: { type: Scratch.ArgumentType.STRING, defaultValue: "ran" },
              STORY: { type: Scratch.ArgumentType.STRING, defaultValue: "The little dog" },
            },
          },
        ],
        menus: {
          modeMenu: {
            acceptReporters: true,
            items: [
              { text: "5-Head Brain (transformer)", value: "transformer" },
              { text: "Dice Book (ngram)", value: "ngram" },
            ],
          },
          headMenu: {
            acceptReporters: true,
            items: ["1", "2", "3", "4", "5"],
          },
          sleepMenu: {
            acceptReporters: true,
            items: ["yes", "no"],
          },
          layerMenu: {
            acceptReporters: true,
            items: ["1", "2", "3", "4"],
          },
        },
      };
    }

    setServerUrl(args) {
      this.serverUrl = String(args.URL || "http://127.0.0.1:8000").replace(/\/+$/, "");
    }

    async _callStep(args, selectionMode) {
      const payload = {
        prompt: String(args.PROMPT || "Once upon a time"),
        temperature: Number(args.TEMP ?? 0.8),
        mode: String(args.MODE || "transformer"),
        repetition_penalty: Number(args.PEN ?? 1.2),
        muted_heads: Array.from(this.mutedHeads),
        selection_mode: selectionMode,
      };
      try {
        const res = await Scratch.fetch(`${this.serverUrl}/step`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        this.lastStep = await res.json();
      } catch (err) {
        this.lastStep = {
          chosen_word: "(server offline)",
          updated_story: payload.prompt,
          heads: [],
          overall_top: [],
          layers: [],
          error: String(err),
        };
      }
    }

    async thinkNextWord(args) {
      await this._callStep(args, "most_likely");
    }

    async shakeCupNextWord(args) {
      await this._callStep(args, "sample");
    }

    winningWord() {
      return this.lastStep ? String(this.lastStep.chosen_word || "") : "";
    }

    updatedStory() {
      return this.lastStep ? String(this.lastStep.updated_story || "") : "";
    }

    councilTopChoices() {
      if (!this.lastStep || !Array.isArray(this.lastStep.overall_top)) return "";
      return this.lastStep.overall_top
        .slice(0, 3)
        .map((c) => `${c.word} (${c.probability}%)`)
        .join(", ");
    }

    _getHead(headArg) {
      const num = Math.max(1, Math.min(5, Number(headArg) || 1));
      if (!this.lastStep || !Array.isArray(this.lastStep.heads)) return null;
      return this.lastStep.heads.find((h) => h.head === num) || null;
    }

    headTopWord(args) {
      const num = Math.max(1, Math.min(5, Number(args.HEAD) || 1));
      if (this.mutedHeads.has(num)) return "Zzz...";
      const h = this._getHead(num);
      return h ? String(h.top_word) : "";
    }

    headProbability(args) {
      const num = Math.max(1, Math.min(5, Number(args.HEAD) || 1));
      if (this.mutedHeads.has(num)) return 0;
      const h = this._getHead(num);
      return h ? Number(h.probability) : 0;
    }

    headLookedAt(args) {
      const num = Math.max(1, Math.min(5, Number(args.HEAD) || 1));
      if (this.mutedHeads.has(num)) return "sleeping";
      const h = this._getHead(num);
      return h ? String(h.looked_at_word) : "";
    }

    headSentence(args) {
      const num = Math.max(1, Math.min(5, Number(args.HEAD) || 1));
      if (this.mutedHeads.has(num)) return `Head ${num} is taking a nap (Zzz).`;
      const h = this._getHead(num);
      if (!h) return "";
      return `Head ${num} looked at "${h.looked_at_word}" and guesses "${h.top_word}" (${h.probability}%).`;
    }

    setHeadSleeping(args) {
      const num = Math.max(1, Math.min(5, Number(args.HEAD) || 1));
      const val = String(args.SLEEPING || "yes").toLowerCase();
      if (val === "yes" || val === "true" || val === "1") {
        this.mutedHeads.add(num);
      } else {
        this.mutedHeads.delete(num);
      }
    }

    resetSleepingHeads() {
      this.mutedHeads.clear();
    }

    isHeadSleeping(args) {
      const num = Math.max(1, Math.min(5, Number(args.HEAD) || 1));
      return this.mutedHeads.has(num);
    }

    areAllHeadsSleeping() {
      return this.mutedHeads.size >= 5;
    }

    activeHeadCount() {
      return Math.max(0, 5 - this.mutedHeads.size);
    }

    layerPrediction(args) {
      const layerNum = Math.max(1, Math.min(4, Number(args.LAYER) || 1));
      if (!this.lastStep || !Array.isArray(this.lastStep.layers)) return "";
      const l = this.lastStep.layers.find((item) => item.layer === layerNum);
      return l ? `${l.top_word} (${l.probability}%)` : "";
    }

    async findWordFriends(args) {
      const word = encodeURIComponent(String(args.WORD || "").trim());
      if (!word) return "";
      try {
        const res = await Scratch.fetch(`${this.serverUrl}/neighbors?word=${word}&top_k=5`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        this.lastFriends = data.friends || [];
        return this.lastFriends.map((f) => `${f.word} (${f.similarity}%)`).join(", ");
      } catch (err) {
        return "server offline";
      }
    }

    appendWordToStory(args) {
      const story = String(args.STORY || "").trim();
      const word = String(args.WORD || "").trim();
      if (!story) return word;
      if (!word) return story;
      if (/^[.,!?;:]$/.test(word)) return `${story}${word}`;
      return `${story} ${word}`;
    }
  }

  Scratch.extensions.register(new StoryCouncilExtension());
})(Scratch);
