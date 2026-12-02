"use client";

import React, { useEffect, useMemo, useRef, useState } from "react";
import {
  BookOpen,
  FastForward,
  Pause,
  Play,
  Printer,
  RotateCcw,
  Sparkles,
  StepForward,
  Users,
  Volume2,
} from "lucide-react";
import { soundFx } from "@/lib/sound";

interface UnpluggedWorkshopProps {
  soundEnabled: boolean;
  onAwardXp: (amount: number, missionId?: string) => void;
}

interface PresetStory {
  id: string;
  title: string;
  subtitle: string;
  text: string;
}

const PRESET_STORIES: PresetStory[] = [
  {
    id: "beach",
    title: "The Beach",
    subtitle: "69 tokens • Waves & Seagulls",
    text:
      "the sand is hot and the water is cold . a wave comes in and a wave goes out . the dog runs in and the dog runs out . a gull takes a chip , and then a gull takes a whole bag . the sun goes down and the sand is cold . the water is still cold , and the dog is still in it .",
  },
  {
    id: "storm",
    title: "The Storm",
    subtitle: "63 tokens • Rain & Frogs",
    text:
      "the sky goes dark . then wind comes up and leaves go everywhere . then rain comes down on the tin roof , and it is loud . the dog hides under a bed . it is very dark . then the rain stops , the sky is clear , and then frogs start up . the dog stays under a bed .",
  },
  {
    id: "ball",
    title: "The Big Blue Ball",
    subtitle: "57 tokens • Puff the Kitten",
    text:
      "puff saw something pretty . she saw a big blue ball . she sat down and looked at it . she looked and looked . puff wanted the blue ball . she wanted to play with it . jump , jump ! up went the kitten . down came the ball . down came the kitten .",
  },
  {
    id: "wombat",
    title: "The Wombat",
    subtitle: "55 tokens • Nighttime Bush",
    text:
      "night falls . out comes the wombat . along comes a fox . the wombat runs back into its warm hole . out comes an owl . it sniffs and waits . the wombat waits in its hole . then the sun comes up . the wombat walks out onto the grass and eats roots . it sleeps .",
  },
];

const STRIP_COLORS = [
  {
    name: "red",
    label: "Red",
    hex: "#EF4444",
    borderHex: "#B91C1C",
    cellBg: "bg-rose-50/90",
    barBg: "bg-rose-500",
    pill: "bg-rose-100 text-rose-800 border-rose-300",
  },
  {
    name: "blue",
    label: "Blue",
    hex: "#3B82F6",
    borderHex: "#1D4ED8",
    cellBg: "bg-sky-50/90",
    barBg: "bg-blue-500",
    pill: "bg-blue-100 text-blue-800 border-blue-300",
  },
  {
    name: "green",
    label: "Green",
    hex: "#10B981",
    borderHex: "#047857",
    cellBg: "bg-emerald-50/90",
    barBg: "bg-emerald-500",
    pill: "bg-emerald-100 text-emerald-800 border-emerald-300",
  },
  {
    name: "yellow",
    label: "Yellow",
    hex: "#F59E0B",
    borderHex: "#B45309",
    cellBg: "bg-amber-50/90",
    barBg: "bg-amber-400",
    pill: "bg-amber-100 text-amber-900 border-amber-300",
  },
];

const PUNCT_SET = new Set([".", ",", "!", "?", ";", ":"]);
const TOKEN_REGEX = /[A-Za-z]+(?:'[A-Za-z]+)?|[0-9]+|[.,!?;:]/g;

function tokenizeUnplugged(text: string): string[] {
  const matches = text.toLowerCase().match(TOKEN_REGEX);
  return matches ?? [];
}

function isPunct(tok: string): boolean {
  return PUNCT_SET.has(tok);
}

function formatStoryTokens(tokens: string[]): string {
  const out: string[] = [];
  for (const tok of tokens) {
    if (isPunct(tok) && out.length > 0) {
      out[out.length - 1] = `${out[out.length - 1]}${tok}`;
    } else if (out.length === 0 || [".", "!", "?"].includes(out[out.length - 1].slice(-1))) {
      out.push(isPunct(tok) ? tok : tok.charAt(0).toUpperCase() + tok.slice(1));
    } else {
      out.push(tok);
    }
  }
  return out.join(" ");
}

function escapeHtml(text: string): string {
  return text
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

interface FollowerEntry {
  word: string;
  count: number;
}

interface LedgerRow {
  prefix: string;
  followers: FollowerEntry[];
}

function TallyMarks({ count }: { count: number }) {
  const groupsOfFive = Math.floor(count / 5);
  const remainder = count % 5;

  return (
    <span className="inline-flex items-center gap-1.5" aria-label={`${count} tallies`}>
      {Array.from({ length: groupsOfFive }).map((_, gIdx) => (
        <svg key={`g-${gIdx}`} width="20" height="16" viewBox="0 0 20 16" className="shrink-0">
          <line x1="3" y1="2" x2="3" y2="14" stroke="#1E293B" strokeWidth="1.8" strokeLinecap="round" />
          <line x1="7" y1="2" x2="7" y2="14" stroke="#1E293B" strokeWidth="1.8" strokeLinecap="round" />
          <line x1="11" y1="2" x2="11" y2="14" stroke="#1E293B" strokeWidth="1.8" strokeLinecap="round" />
          <line x1="15" y1="2" x2="15" y2="14" stroke="#1E293B" strokeWidth="1.8" strokeLinecap="round" />
          <line x1="1" y1="12" x2="17" y2="4" stroke="#1E293B" strokeWidth="1.8" strokeLinecap="round" />
        </svg>
      ))}
      {remainder > 0 && (
        <svg
          width={Math.max(6, remainder * 4 + 2)}
          height="16"
          viewBox={`0 0 ${Math.max(6, remainder * 4 + 2)} 16`}
          className="shrink-0"
        >
          {Array.from({ length: remainder }).map((_, rIdx) => {
            const x = 3 + rIdx * 4;
            return (
              <line
                key={`r-${rIdx}`}
                x1={x}
                y1="2"
                x2={x}
                y2="14"
                stroke="#1E293B"
                strokeWidth="1.8"
                strokeLinecap="round"
              />
            );
          })}
        </svg>
      )}
    </span>
  );
}

function TokenBadge({ token, muted = false }: { token: string; muted?: boolean }) {
  if (isPunct(token)) {
    return (
      <span
        className={`inline-flex h-6 min-w-[24px] items-center justify-center rounded-md border-2 px-1.5 font-mono text-xs font-extrabold ${
          muted
            ? "border-slate-300 bg-slate-100 text-slate-400"
            : "border-slate-700 bg-white text-slate-900 shadow-xs"
        }`}
        title="Punctuation is a token too!"
      >
        {token}
      </span>
    );
  }
  return <span className={muted ? "text-slate-400" : "text-slate-900"}>{token}</span>;
}

export function UnpluggedWorkshop({ soundEnabled, onAwardXp }: UnpluggedWorkshopProps) {
  const [selectedPreset, setSelectedPreset] = useState<string>("beach");
  const [corpusText, setCorpusText] = useState<string>(PRESET_STORIES[0].text);
  // "Generate first, explain later": start pre-tallied so kids can draw from the cup immediately,
  // then click "Rewind & Walk" to reveal how every tally mark was counted.
  const [pairIndex, setPairIndex] = useState<number>(
    () => Math.max(0, tokenizeUnplugged(PRESET_STORIES[0].text).length - 1)
  );
  const [isAutoTraining, setIsAutoTraining] = useState<boolean>(false);
  const [trainSpeedMs, setTrainSpeedMs] = useState<number>(220);

  // View toggle: Full alphabetical ledger vs 5 distributed student sheets ("Nobody holds the model")
  const [ledgerView, setLedgerView] = useState<"full" | "sheets">("full");

  // Cup & Counters generation state
  const [starterWord, setStarterWord] = useState<string>("the");
  const [genTokens, setGenTokens] = useState<string[]>(["the"]);
  const [activePrefix, setActivePrefix] = useState<string>("the");
  const [isShakingCup, setIsShakingCup] = useState<boolean>(false);
  const [lastDrawn, setLastDrawn] = useState<{
    prefix: string;
    word: string;
    colorName: string;
    colorHex: string;
    sheetIdx: number;
  } | null>(null);
  const [deadEndMsg, setDeadEndMsg] = useState<string | null>(null);
  const [sharebackRuns, setSharebackRuns] = useState<{ groupA: string; groupB: string } | null>(
    null
  );
  const awardOnceRef = useRef(false);

  const tokens = useMemo(() => tokenizeUnplugged(corpusText), [corpusText]);
  const totalPairs = Math.max(0, tokens.length - 1);

  // Solid vs dashed box classification from `training-texts.pdf`:
  // Solid = first time this token starts a prefix row; Dashed = row already exists on the sheet.
  const tokenFirstSeenPrefix = useMemo(() => {
    const seen = new Set<string>();
    return tokens.map((tok, idx) => {
      if (idx >= tokens.length - 1) return false; // last token never initiates a pair
      if (!seen.has(tok)) {
        seen.add(tok);
        return true;
      }
      return false;
    });
  }, [tokens]);

  // Build ledger up to `pairIndex` (0..totalPairs)
  const { ledgerRows, lastPairInfo } = useMemo(() => {
    const map = new Map<string, FollowerEntry[]>();
    let info: {
      prefix: string;
      follower: string;
      isNewRow: boolean;
      colorIdx: number;
      newCount: number;
    } | null = null;

    const steps = Math.min(pairIndex, totalPairs);
    for (let i = 0; i < steps; i++) {
      const prefix = tokens[i];
      const follower = tokens[i + 1];
      let list = map.get(prefix);
      const isNewRow = !list;
      if (!list) {
        list = [];
        map.set(prefix, list);
      }
      let entryIdx = list.findIndex((e) => e.word === follower);
      if (entryIdx === -1) {
        list.push({ word: follower, count: 1 });
        entryIdx = list.length - 1;
      } else {
        list[entryIdx] = { ...list[entryIdx], count: list[entryIdx].count + 1 };
      }
      if (i === steps - 1) {
        info = {
          prefix,
          follower,
          isNewRow,
          colorIdx: entryIdx % 4,
          newCount: list[entryIdx].count,
        };
      }
    }

    const sortedPrefixes = Array.from(map.keys()).sort((a, b) => a.localeCompare(b));
    const rows: LedgerRow[] = sortedPrefixes.map((prefix) => ({
      prefix,
      followers: map.get(prefix) ?? [],
    }));
    return { ledgerRows: rows, lastPairInfo: info };
  }, [pairIndex, totalPairs, tokens]);

  // Partition sorted prefixes across 5 Student Sheets ("Nobody Holds the Model")
  const studentSheets = useMemo(() => {
    const count = 5;
    const perSheet = Math.max(1, Math.ceil(ledgerRows.length / count));
    return Array.from({ length: count }).map((_, idx) => {
      const slice = ledgerRows.slice(idx * perSheet, (idx + 1) * perSheet);
      const header =
        slice.length > 0 ? `${slice[0].prefix} → ${slice[slice.length - 1].prefix}` : "empty";
      return {
        sheetNumber: idx + 1,
        header,
        rows: slice,
      };
    });
  }, [ledgerRows]);

  // Auto-play training timer
  useEffect(() => {
    if (!isAutoTraining) return;
    if (pairIndex >= totalPairs) {
      setIsAutoTraining(false);
      return;
    }
    const timer = window.setTimeout(() => {
      setPairIndex((p) => Math.min(totalPairs, p + 1));
    }, trainSpeedMs);
    return () => window.clearTimeout(timer);
  }, [isAutoTraining, pairIndex, totalPairs, trainSpeedMs]);

  // Keep starter & activePrefix valid when corpus changes
  useEffect(() => {
    const first = tokens[0] ?? "the";
    setStarterWord(first);
    setGenTokens([first]);
    setActivePrefix(first);
    setLastDrawn(null);
    setDeadEndMsg(null);
    setSharebackRuns(null);
  }, [corpusText, tokens]);

  function selectPreset(preset: PresetStory) {
    soundFx.pop(soundEnabled);
    setIsAutoTraining(false);
    setSelectedPreset(preset.id);
    setCorpusText(preset.text);
    setPairIndex(Math.max(0, tokenizeUnplugged(preset.text).length - 1));
  }

  function stepOnePair() {
    if (pairIndex >= totalPairs) return;
    soundFx.diceTick(soundEnabled, pairIndex);
    setPairIndex((p) => Math.min(totalPairs, p + 1));
  }

  function finishAllTallies() {
    setIsAutoTraining(false);
    setPairIndex(totalPairs);
    soundFx.win(soundEnabled);
    if (!awardOnceRef.current) {
      awardOnceRef.current = true;
      onAwardXp(15);
    }
  }

  function resetTraining() {
    soundFx.pop(soundEnabled);
    setIsAutoTraining(false);
    setPairIndex(0);
    setLastDrawn(null);
    setDeadEndMsg(null);
  }

  function findRowForPrefix(prefix: string): LedgerRow | undefined {
    return ledgerRows.find((r) => r.prefix === prefix);
  }

  function findSheetForPrefix(prefix: string): number {
    const idx = studentSheets.findIndex((s) => s.rows.some((r) => r.prefix === prefix));
    return idx >= 0 ? idx + 1 : 1;
  }

  const activeRow = findRowForPrefix(activePrefix);
  const activeSheetNumber = findSheetForPrefix(activePrefix);

  function drawOneFromCup() {
    if (pairIndex === 0) {
      setPairIndex(totalPairs);
    }
    const targetRow = ledgerRows.find((r) => r.prefix === activePrefix);
    if (!targetRow || targetRow.followers.length === 0) {
      setDeadEndMsg(
        `"${activePrefix}" has no followers yet (a Dead End at the end of the text!). Pick another starter prefix to keep writing.`
      );
      soundFx.miss(soundEnabled);
      return;
    }

    setDeadEndMsg(null);
    setIsShakingCup(true);
    soundFx.diceTick(soundEnabled, genTokens.length);

    // Build weighted pool matching exact tally counts (red/blue/green/yellow strips)
    const pool: { word: string; colorIdx: number }[] = [];
    targetRow.followers.forEach((f, idx) => {
      for (let c = 0; c < f.count; c++) {
        pool.push({ word: f.word, colorIdx: idx % 4 });
      }
    });

    const pick = pool[Math.floor(Math.random() * pool.length)];
    const color = STRIP_COLORS[pick.colorIdx];
    const nextSheet = findSheetForPrefix(pick.word);

    window.setTimeout(() => {
      setIsShakingCup(false);
      setGenTokens((prev) => [...prev, pick.word]);
      setActivePrefix(pick.word);
      setLastDrawn({
        prefix: activePrefix,
        word: pick.word,
        colorName: color.label,
        colorHex: color.hex,
        sheetIdx: nextSheet,
      });
      soundFx.pop(soundEnabled);
      onAwardXp(3);
    }, 280);
  }

  function autoWriteStory(steps = 12) {
    if (ledgerRows.length === 0) {
      setPairIndex(totalPairs);
      return;
    }
    let cur = activePrefix;
    const added: string[] = [];
    let hitDeadEnd = false;

    for (let s = 0; s < steps; s++) {
      const row = ledgerRows.find((r) => r.prefix === cur);
      if (!row || row.followers.length === 0) {
        hitDeadEnd = true;
        break;
      }
      const pool: string[] = [];
      row.followers.forEach((f) => {
        for (let c = 0; c < f.count; c++) pool.push(f.word);
      });
      const nextWord = pool[Math.floor(Math.random() * pool.length)];
      added.push(nextWord);
      cur = nextWord;
    }

    if (added.length > 0) {
      setGenTokens((prev) => [...prev, ...added]);
      setActivePrefix(cur);
      soundFx.win(soundEnabled);
      onAwardXp(10);
    }
    if (hitDeadEnd) {
      setDeadEndMsg(`Reached a dead end after "${cur}" — restart from any prefix!`);
    } else {
      setDeadEndMsg(null);
    }
  }

  function sampleRollFromLedger(start: string, steps = 14): string {
    let cur = start;
    const seq = [start];
    for (let s = 0; s < steps; s++) {
      const row = ledgerRows.find((r) => r.prefix === cur);
      if (!row || row.followers.length === 0) break;
      const pool: string[] = [];
      row.followers.forEach((f) => {
        for (let c = 0; c < f.count; c++) pool.push(f.word);
      });
      const nextWord = pool[Math.floor(Math.random() * pool.length)];
      seq.push(nextWord);
      cur = nextWord;
    }
    return formatStoryTokens(seq);
  }

  function runSharebackComparison() {
    if (ledgerRows.length === 0) setPairIndex(totalPairs);
    const groupA = sampleRollFromLedger(starterWord, 14);
    const groupB = sampleRollFromLedger(starterWord, 14);
    setSharebackRuns({ groupA, groupB });
    soundFx.win(soundEnabled);
    onAwardXp(10);
  }

  function resetGeneratedStory(newStarter?: string) {
    const start = newStarter ?? starterWord;
    setStarterWord(start);
    setGenTokens([start]);
    setActivePrefix(start);
    setLastDrawn(null);
    setDeadEndMsg(null);
    soundFx.pop(soundEnabled);
  }

  function readUnpluggedStory() {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(formatStoryTokens(genTokens));
    utter.rate = 0.95;
    window.speechSynthesis.speak(utter);
  }

  function printClassroomLedger(blankMode: boolean) {
    const rowsToPrint =
      ledgerRows.length > 0
        ? ledgerRows
        : Array.from(
            tokens.slice(0, -1).reduce((map, p, idx) => {
              const f = tokens[idx + 1];
              const list = map.get(p) ?? [];
              const ex = list.find((e) => e.word === f);
              if (ex) ex.count += 1;
              else list.push({ word: f, count: 1 });
              map.set(p, list);
              return map;
            }, new Map<string, FollowerEntry[]>())
          )
            .sort(([a], [b]) => a.localeCompare(b))
            .map(([prefix, followers]) => ({ prefix, followers }));

    const title =
      PRESET_STORIES.find((p) => p.id === selectedPreset)?.title ?? "Custom Class Story";
    const firstP = rowsToPrint[0]?.prefix ?? "";
    const lastP = rowsToPrint[rowsToPrint.length - 1]?.prefix ?? "";

    const displayRows = blankMode
      ? Array.from({ length: 10 }).map(() => ({ prefix: "", followers: [] as FollowerEntry[] }))
      : rowsToPrint;

    const tableRowsHtml = displayRows
      .flatMap((row) => {
        const chunks: FollowerEntry[][] = [];
        if (row.followers.length === 0) {
          chunks.push([]);
        } else {
          for (let i = 0; i < row.followers.length; i += 4) {
            chunks.push(row.followers.slice(i, i + 4));
          }
        }
        return chunks.map((chunk, chunkIdx) => {
          const cells = [0, 1, 2, 3]
            .map((colIdx) => {
              const entry = chunk[colIdx];
              const color = STRIP_COLORS[colIdx];
              const wordHtml = entry ? escapeHtml(entry.word) : "";
              const marks = entry ? "|".repeat(entry.count) : "";
              return `
                <td class="word-cell">${wordHtml}</td>
                <td class="tally-cell strip-${color.name}">
                  <span class="marks">${marks}</span>
                  <span class="strip-label">${color.name}</span>
                </td>
              `;
            })
            .join("");
          return `
            <tr>
              <td class="prefix-cell ${chunkIdx > 0 ? "repeat-prefix" : ""}">${escapeHtml(
                row.prefix
              )}</td>
              ${cells}
            </tr>
          `;
        });
      })
      .join("");

    const win = window.open("", "_blank", "width=1100,height=780");
    if (!win) return;
    win.document.write(`<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <title>LLMs Unplugged Ledger — ${escapeHtml(title)}</title>
  <style>
    @page { size: A4 landscape; margin: 12mm; }
    body { font-family: system-ui, -apple-system, sans-serif; color: #0f172a; margin: 0; padding: 16px; }
    .header { display: flex; justify-content: space-between; align-items: center; border-bottom: 2px solid #d97706; padding-bottom: 8px; margin-bottom: 12px; }
    .brand { font-weight: 800; font-size: 14px; }
    .title { font-weight: 700; font-size: 16px; }
    .range { font-weight: 800; font-size: 14px; }
    table { width: 100%; border-collapse: collapse; table-layout: fixed; }
    th, td { border: 1px solid #cbd5e1; height: 34px; padding: 4px 8px; font-size: 13px; }
    .prefix-cell { width: 14%; background: #f1f5f9; font-weight: 800; }
    .repeat-prefix { color: #94a3b8; }
    .word-cell { width: 11%; font-weight: 600; }
    .tally-cell { width: 10.5%; position: relative; font-family: monospace; font-weight: 800; letter-spacing: 1px; }
    .strip-red { background: #fee2e2; border-bottom: 4px solid #ef4444; }
    .strip-blue { background: #dbeafe; border-bottom: 4px solid #3b82f6; }
    .strip-green { background: #d1fae5; border-bottom: 4px solid #10b981; }
    .strip-yellow { background: #fef3c7; border-bottom: 4px solid #f59e0b; }
    .strip-label { position: absolute; right: 4px; bottom: 2px; font-size: 9px; font-family: sans-serif; opacity: 0.7; }
    .footer { margin-top: 12px; display: flex; justify-content: space-between; font-size: 11px; color: #475569; }
  </style>
</head>
<body>
  <div class="header">
    <div class="brand">5-Head Story Council • LLMs Unplugged Ledger</div>
    <div class="title">${escapeHtml(title)}${blankMode ? " (Blank Training Sheet)" : ""}</div>
    <div class="range">${blankMode ? "Training Round" : `${escapeHtml(firstP)} → ${escapeHtml(lastP)}`}</div>
  </div>
  <table>
    <tbody>${tableRowsHtml}</tbody>
  </table>
  <div class="footer">
    <span>Cup Rule: Drop 1 Red, Blue, Green, or Yellow counter into the cup for each tally mark on the row, shake, and draw one!</span>
    <span>Cut-out Counters: [Red] [Blue] [Green] [Yellow]</span>
  </div>
  <script>window.onload = function() { window.print(); };</script>
</body>
</html>`);
    win.document.close();
  }

  return (
    <div className="rounded-3xl border-2 border-amber-200 bg-white p-6 shadow-md space-y-6">
      {/* Header + Presets */}
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="font-display text-xl font-bold text-slate-900 flex items-center gap-2">
            <BookOpen className="h-5 w-5 text-amber-600" />
            LLMs Unplugged Classroom Workshop: Training = Counting &amp; The Cup
          </h2>
          <p className="text-xs sm:text-sm text-slate-600 mt-0.5">
            Step through a story <b>one word pair at a time</b>, watch the <b>4-colour tally ledger</b>{" "}
            fill up (including boxed punctuation tokens!), and draw words from a <b>cup of counters</b>.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          <button
            type="button"
            onClick={() => printClassroomLedger(false)}
            className="toy-btn flex items-center gap-1.5 rounded-xl border-2 border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-extrabold text-slate-700 hover:bg-slate-100"
            title="Print a classroom A4 ledger sheet of this story"
          >
            <Printer className="h-3.5 w-3.5 text-indigo-600" /> Print Pre-Tallied Sheet
          </button>
          <button
            type="button"
            onClick={() => printClassroomLedger(true)}
            className="toy-btn flex items-center gap-1.5 rounded-xl border-2 border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-extrabold text-slate-700 hover:bg-slate-100"
            title="Print a blank 4-colour ledger for pen-and-paper classroom training"
          >
            <Printer className="h-3.5 w-3.5 text-amber-600" /> Print Blank Sheet
          </button>
        </div>
      </div>

      {/* Story Preset Chips */}
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-xs font-extrabold uppercase tracking-wide text-slate-500">
          Pick a Mini-Book:
        </span>
        {PRESET_STORIES.map((preset) => (
          <button
            key={preset.id}
            type="button"
            onClick={() => selectPreset(preset)}
            className={`toy-btn rounded-full px-3.5 py-1.5 text-xs font-extrabold border-2 ${
              selectedPreset === preset.id
                ? "bg-amber-500 border-amber-600 text-white shadow-sm"
                : "bg-amber-50 border-amber-200 text-amber-900 hover:bg-amber-100"
            }`}
          >
            {preset.title}
          </button>
        ))}
        <button
          type="button"
          onClick={() => {
            setSelectedPreset("custom");
            setIsAutoTraining(false);
            setPairIndex(0);
          }}
          className={`toy-btn rounded-full px-3.5 py-1.5 text-xs font-extrabold border-2 ${
            selectedPreset === "custom"
              ? "bg-indigo-600 border-indigo-700 text-white shadow-sm"
              : "bg-slate-50 border-slate-200 text-slate-700 hover:bg-slate-100"
          }`}
        >
          Write Custom Text
        </button>
      </div>

      {/* Custom Text Editor (always editable if desired) */}
      {selectedPreset === "custom" && (
        <div>
          <label className="block text-xs font-extrabold text-slate-500 mb-1">
            Type or paste 3–6 short sentences (periods &amp; commas become boxed tokens too!):
          </label>
          <textarea
            rows={3}
            value={corpusText}
            onChange={(e) => {
              setCorpusText(e.target.value);
              setIsAutoTraining(false);
              setPairIndex(0);
            }}
            className="w-full rounded-2xl border-2 border-indigo-200 p-3 text-sm font-semibold focus:border-indigo-500 focus:outline-none"
          />
        </div>
      )}

      {/* STEP 1: Pair-by-Pair Training Walk */}
      <div className="rounded-2xl border-2 border-slate-200 bg-slate-50/70 p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <div className="text-sm font-extrabold text-slate-900">
              Step 1: Read &amp; Tally Pair by Pair ({Math.min(pairIndex, totalPairs)} / {totalPairs} pairs)
            </div>
            <div className="text-[11px] font-semibold text-slate-600">
              <span className="inline-block rounded border-2 border-slate-700 bg-white px-1.5 py-0.2 mr-1 font-bold">
                Solid box
              </span>
              = first time this word starts a row •{" "}
              <span className="inline-block rounded border-2 border-dashed border-slate-400 bg-white px-1.5 py-0.2 mx-1 font-bold">
                Dashed box
              </span>
              = row already exists!
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              disabled={pairIndex >= totalPairs}
              onClick={stepOnePair}
              className="toy-btn flex items-center gap-1 rounded-xl bg-indigo-600 border-b-4 border-indigo-800 px-3 py-1.5 text-xs font-extrabold text-white hover:bg-indigo-500 disabled:opacity-40"
            >
              <StepForward className="h-3.5 w-3.5" /> Step 1 Pair
            </button>
            <button
              type="button"
              disabled={pairIndex >= totalPairs && !isAutoTraining}
              onClick={() => setIsAutoTraining((v) => !v)}
              className="toy-btn flex items-center gap-1 rounded-xl bg-amber-500 border-b-4 border-amber-700 px-3 py-1.5 text-xs font-extrabold text-white hover:bg-amber-400 disabled:opacity-40"
            >
              {isAutoTraining ? (
                <>
                  <Pause className="h-3.5 w-3.5" /> Pause
                </>
              ) : (
                <>
                  <Play className="h-3.5 w-3.5" /> Auto-Tally
                </>
              )}
            </button>
            <select
              value={trainSpeedMs}
              onChange={(e) => setTrainSpeedMs(Number(e.target.value))}
              className="rounded-xl border border-slate-300 bg-white px-2 py-1.5 text-xs font-bold text-slate-700"
              title="Auto-Tally Speed"
            >
              <option value={450}>Slow (450ms)</option>
              <option value={220}>Normal (220ms)</option>
              <option value={80}>Fast (80ms)</option>
            </select>
            <button
              type="button"
              disabled={pairIndex >= totalPairs}
              onClick={finishAllTallies}
              className="toy-btn flex items-center gap-1 rounded-xl bg-emerald-600 border-b-4 border-emerald-800 px-3 py-1.5 text-xs font-extrabold text-white hover:bg-emerald-500 disabled:opacity-40"
            >
              <FastForward className="h-3.5 w-3.5" /> Finish All
            </button>
            <button
              type="button"
              onClick={resetTraining}
              className="toy-btn flex items-center gap-1 rounded-xl border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-extrabold text-slate-700 hover:bg-slate-100"
            >
              <RotateCcw className="h-3.5 w-3.5" /> Rewind &amp; Step Walk
            </button>
          </div>
        </div>

        {/* Numbered Token Boxes */}
        <div className="flex flex-wrap gap-1.5 rounded-xl border border-slate-200 bg-white p-3 max-h-48 overflow-y-auto">
          {tokens.map((tok, idx) => {
            const isPrefixNow = pairIndex > 0 && idx === pairIndex - 1;
            const isFollowerNow = pairIndex > 0 && idx === pairIndex;
            const isAlreadyTallied = idx < pairIndex - 1;
            const isSolid = tokenFirstSeenPrefix[idx];

            return (
              <span
                key={`${tok}-${idx}`}
                className={`relative inline-flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-bold transition-all border-2 ${
                  isSolid ? "border-solid" : "border-dashed"
                } ${
                  isPrefixNow
                    ? "bg-amber-200 border-amber-600 text-amber-950 scale-105 shadow-sm"
                    : isFollowerNow
                    ? "bg-emerald-200 border-emerald-600 text-emerald-950 scale-105 shadow-sm"
                    : isAlreadyTallied
                    ? "bg-slate-100 border-slate-300 text-slate-500"
                    : isSolid
                    ? "bg-white border-slate-700 text-slate-900"
                    : "bg-white border-slate-300 text-slate-700"
                }`}
              >
                <span className="text-[9px] font-mono opacity-45">{idx + 1}</span>
                <span>{tok}</span>
              </span>
            );
          })}
        </div>

        {/* Live Pair Feedback Banner */}
        <div className="rounded-xl border border-indigo-200 bg-indigo-50/80 px-3.5 py-2 text-xs font-bold text-indigo-950 flex flex-wrap items-center justify-between gap-2">
          {lastPairInfo ? (
            <span>
              Pair #{pairIndex}:{" "}
              <span className="rounded bg-amber-200 px-1.5 py-0.5 font-extrabold">
                {lastPairInfo.prefix}
              </span>{" "}
              &rarr;{" "}
              <span className="rounded bg-emerald-200 px-1.5 py-0.5 font-extrabold">
                {lastPairInfo.follower}
              </span>{" "}
              •{" "}
              {lastPairInfo.isNewRow
                ? "Solid box! Started a new row and added tally 1 in "
                : `Dashed box! Added tally #${lastPairInfo.newCount} in `}
              <span
                className={`inline-block rounded-full border px-2 py-0.2 font-extrabold ${
                  STRIP_COLORS[lastPairInfo.colorIdx].pill
                }`}
              >
                {STRIP_COLORS[lastPairInfo.colorIdx].label}
              </span>
            </span>
          ) : (
            <span>
              Press <b>Step 1 Pair</b> or <b>Auto-Tally</b> to watch words turn into tally marks!
            </span>
          )}
          <span className="text-[11px] text-indigo-700">
            {ledgerRows.length} prefix rows learned
          </span>
        </div>
      </div>

      {/* STEP 2 & 3: 4-Colour Ledger + Cup & Counters Generation */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Left: 4-Colour Ledger Sheet OR 5 Student Sheets */}
        <div className="lg:col-span-7 rounded-2xl border-2 border-slate-200 bg-white p-4 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="font-display text-base font-bold text-slate-900">
                Step 2: 4-Colour Tally Ledger
              </h3>
              <p className="text-[11px] text-slate-500">
                Strips are always <b>Red, Blue, Green, Yellow</b> — matching the counters in the cup!
              </p>
            </div>

            <div className="inline-flex rounded-full bg-slate-100 p-0.5 border border-slate-200 text-[11px] font-extrabold">
              <button
                type="button"
                onClick={() => setLedgerView("full")}
                className={`rounded-full px-3 py-1 transition ${
                  ledgerView === "full"
                    ? "bg-indigo-600 text-white"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                Full Ledger
              </button>
              <button
                type="button"
                onClick={() => setLedgerView("sheets")}
                className={`flex items-center gap-1 rounded-full px-3 py-1 transition ${
                  ledgerView === "sheets"
                    ? "bg-violet-600 text-white"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                <Users className="h-3 w-3" /> 5 Student Sheets
              </button>
            </div>
          </div>

          {ledgerRows.length === 0 ? (
            <div className="rounded-xl border-2 border-dashed border-amber-200 bg-amber-50/40 p-8 text-center text-xs font-bold text-amber-900">
              No tallies yet — click <b>Step 1 Pair</b> or <b>Finish All</b> above to fill the ledger!
            </div>
          ) : ledgerView === "full" ? (
            <div className="overflow-x-auto max-h-80 overflow-y-auto rounded-xl border border-slate-200">
              <table className="w-full text-xs border-collapse">
                <thead className="sticky top-0 z-10 bg-slate-100 text-[11px] font-extrabold text-slate-600">
                  <tr>
                    <th className="border-b border-r border-slate-200 px-2.5 py-1.5 text-left w-24">
                      Prefix
                    </th>
                    {STRIP_COLORS.map((c) => (
                      <th
                        key={c.name}
                        className="border-b border-r last:border-r-0 border-slate-200 px-2 py-1.5 text-left"
                      >
                        <span className="inline-flex items-center gap-1">
                          <span
                            className="h-2.5 w-2.5 rounded-full inline-block"
                            style={{ backgroundColor: c.hex }}
                          />
                          {c.label}
                        </span>
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {ledgerRows.flatMap((row) => {
                    const chunks: FollowerEntry[][] = [];
                    for (let i = 0; i < row.followers.length; i += 4) {
                      chunks.push(row.followers.slice(i, i + 4));
                    }
                    const isActiveRow = row.prefix === activePrefix;
                    return chunks.map((chunk, chunkIdx) => (
                      <tr
                        key={`${row.prefix}-${chunkIdx}`}
                        onClick={() => resetGeneratedStory(row.prefix)}
                        className={`cursor-pointer transition ${
                          isActiveRow ? "ring-2 ring-inset ring-indigo-500 bg-indigo-50/40" : "hover:bg-slate-50"
                        }`}
                        title="Click row to start story from this prefix"
                      >
                        <td className="border-b border-r border-slate-200 bg-slate-100/80 px-2.5 py-2 font-extrabold">
                          <TokenBadge token={row.prefix} muted={chunkIdx > 0} />
                        </td>
                        {[0, 1, 2, 3].map((colIdx) => {
                          const entry = chunk[colIdx];
                          const strip = STRIP_COLORS[colIdx];
                          return (
                            <td
                              key={colIdx}
                              className={`border-b border-r last:border-r-0 border-slate-200 px-2 py-1.5 ${strip.cellBg}`}
                              style={{ borderBottomColor: strip.hex, borderBottomWidth: "3px" }}
                            >
                              {entry ? (
                                <div className="flex items-center justify-between gap-1.5">
                                  <span className="font-bold text-slate-900">
                                    <TokenBadge token={entry.word} />
                                  </span>
                                  <span className="inline-flex items-center gap-1">
                                    <TallyMarks count={entry.count} />
                                    <span className="text-[10px] font-extrabold text-slate-500">
                                      ({entry.count})
                                    </span>
                                  </span>
                                </div>
                              ) : (
                                <span className="text-[10px] text-slate-300">—</span>
                              )}
                            </td>
                          );
                        })}
                      </tr>
                    ));
                  })}
                </tbody>
              </table>
            </div>
          ) : (
            /* 5 Student Sheets ("Nobody Holds the Model") */
            <div className="space-y-2.5">
              <div className="rounded-xl bg-violet-50 border border-violet-200 px-3 py-2 text-xs font-bold text-violet-900">
                <b>&ldquo;Nobody holds the model&rdquo;:</b> The alphabet is split across 5 students!
                Watch which student&apos;s sheet lights up as each new word hands over the baton.
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-2.5 max-h-72 overflow-y-auto pr-1">
                {studentSheets.map((sheet) => {
                  const isActiveSheet = sheet.sheetNumber === activeSheetNumber;
                  return (
                    <div
                      key={sheet.sheetNumber}
                      className={`rounded-xl border-2 p-2.5 transition-all ${
                        isActiveSheet
                          ? "border-violet-600 bg-violet-50 shadow-md ring-2 ring-violet-300"
                          : "border-slate-200 bg-slate-50/70"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-1 mb-1.5">
                        <span className="text-xs font-extrabold text-slate-900">
                          Student {sheet.sheetNumber}
                        </span>
                        <span className="rounded-full bg-white border border-slate-200 px-2 py-0.5 text-[10px] font-extrabold text-slate-600">
                          {sheet.header}
                        </span>
                      </div>
                      <div className="space-y-1 text-[11px]">
                        {sheet.rows.slice(0, 6).map((r) => (
                          <div
                            key={r.prefix}
                            className={`rounded px-1.5 py-0.5 flex items-center justify-between gap-1 ${
                              r.prefix === activePrefix
                                ? "bg-amber-200 font-extrabold text-slate-950"
                                : "bg-white/90 text-slate-700"
                            }`}
                          >
                            <span>{r.prefix}</span>
                            <span className="text-[10px] text-slate-500 truncate max-w-[110px]">
                              &rarr; {r.followers.map((f) => `${f.word}(${f.count})`).join(", ")}
                            </span>
                          </div>
                        ))}
                        {sheet.rows.length > 6 && (
                          <div className="text-[10px] font-bold text-slate-400 pl-1">
                            + {sheet.rows.length - 6} more rows
                          </div>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </div>

        {/* Right: Cup & Counters Generator */}
        <div className="lg:col-span-5 rounded-2xl border-2 border-amber-200 bg-gradient-to-b from-amber-50/70 to-white p-4 space-y-3.5">
          <div className="flex items-center justify-between gap-2">
            <div>
              <h3 className="font-display text-base font-bold text-slate-900">
                Step 3: Fill Cup &amp; Generate
              </h3>
              <p className="text-[11px] text-slate-600">
                Active prefix:{" "}
                <span className="rounded-md bg-amber-200 px-1.5 py-0.5 font-extrabold text-slate-900">
                  {activePrefix}
                </span>{" "}
                • Held by <b>Student {activeSheetNumber}</b>
              </p>
            </div>

            {ledgerRows.length > 0 && (
              <select
                value={starterWord}
                onChange={(e) => resetGeneratedStory(e.target.value)}
                className="rounded-xl border border-amber-300 bg-white px-2.5 py-1 text-xs font-extrabold text-slate-700"
                title="Pick starter prefix"
              >
                {ledgerRows.map((r) => (
                  <option key={r.prefix} value={r.prefix}>
                    Start: {r.prefix}
                  </option>
                ))}
              </select>
            )}
          </div>

          {/* Physical Cup showing exact counters from active row */}
          <div className="flex items-center gap-4 rounded-2xl border border-amber-200 bg-white p-3">
            <div className="flex flex-col items-center shrink-0">
              <div
                className={`w-28 h-28 rounded-b-3xl rounded-t-lg border-4 border-amber-700 bg-amber-50/80 p-2 shadow-inner flex flex-wrap-reverse content-start justify-center gap-1 overflow-hidden ${
                  isShakingCup ? "animate-cup-shake" : ""
                }`}
              >
                {(activeRow?.followers ?? []).flatMap((f, fIdx) => {
                  const color = STRIP_COLORS[fIdx % 4];
                  return Array.from({ length: f.count }).map((_, cIdx) => (
                    <span
                      key={`${f.word}-${cIdx}`}
                      className="h-3.5 w-3.5 rounded-full border"
                      style={{ backgroundColor: color.hex, borderColor: color.borderHex }}
                      title={`${color.label}: ${f.word}`}
                    />
                  ));
                })}
                {(!activeRow || activeRow.followers.length === 0) && (
                  <span className="text-[10px] font-bold text-slate-400 m-auto text-center">
                    No counters
                  </span>
                )}
              </div>
              <span className="mt-1 text-[10px] font-extrabold text-amber-900">
                {activeRow
                  ? `${activeRow.followers.reduce((a, b) => a + b.count, 0)} counters in cup`
                  : "0 counters"}
              </span>
            </div>

            <div className="flex-1 space-y-1.5">
              <div className="text-[11px] font-extrabold uppercase text-slate-400">
                Row Counters for &ldquo;{activePrefix}&rdquo;
              </div>
              {(activeRow?.followers ?? []).slice(0, 4).map((f, idx) => {
                const color = STRIP_COLORS[idx % 4];
                return (
                  <div
                    key={f.word}
                    className="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-bold"
                  >
                    <span className="flex items-center gap-1.5">
                      <span
                        className="h-2.5 w-2.5 rounded-full inline-block"
                        style={{ backgroundColor: color.hex }}
                      />
                      <TokenBadge token={f.word} />
                    </span>
                    <span className="font-extrabold text-slate-700">{f.count}x</span>
                  </div>
                );
              })}
              {activeRow && activeRow.followers.length > 4 && (
                <div className="text-[10px] font-bold text-slate-500">
                  + {activeRow.followers.length - 4} overflow followers
                </div>
              )}
            </div>
          </div>

          {/* Readable Row Sentence (LLMs Unplugged style) */}
          {activeRow && activeRow.followers.length > 0 && (
            <div className="rounded-xl border border-amber-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700">
              &ldquo;After <b className="text-slate-950">{activePrefix}</b>, this story said{" "}
              {activeRow.followers.slice(0, 3).map((f, idx) => (
                <React.Fragment key={f.word}>
                  {idx > 0 && (idx === Math.min(3, activeRow.followers.length) - 1 ? " and " : ", ")}
                  <b className="text-indigo-700">{f.word}</b> {f.count}{" "}
                  {f.count === 1 ? "time" : "times"}
                </React.Fragment>
              ))}
              .&rdquo;
            </div>
          )}

          {/* Action Buttons */}
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              disabled={isShakingCup}
              onClick={drawOneFromCup}
              className="toy-btn flex items-center gap-1.5 rounded-xl bg-amber-500 border-b-4 border-amber-700 px-3.5 py-2 text-xs font-extrabold text-white hover:bg-amber-400 disabled:opacity-50"
            >
              <Sparkles className="h-3.5 w-3.5" /> Shake Cup &amp; Draw 1 Word
            </button>
            <button
              type="button"
              onClick={() => autoWriteStory(12)}
              className="toy-btn rounded-xl bg-indigo-600 border-b-4 border-indigo-800 px-3.5 py-2 text-xs font-extrabold text-white hover:bg-indigo-500"
            >
              Auto-Draw 12 Words
            </button>
            <button
              type="button"
              onClick={runSharebackComparison}
              className="toy-btn rounded-xl bg-violet-600 border-b-4 border-violet-800 px-3.5 py-2 text-xs font-extrabold text-white hover:bg-violet-500"
              title="Run the cup twice from the same starter word to compare Group A vs Group B"
            >
              Shareback: Compare 2 Cup Runs
            </button>
            <button
              type="button"
              onClick={readUnpluggedStory}
              className="toy-btn flex items-center gap-1 rounded-xl bg-emerald-600 border-b-4 border-emerald-800 px-3 py-2 text-xs font-extrabold text-white hover:bg-emerald-500"
            >
              <Volume2 className="h-3.5 w-3.5" /> Read
            </button>
            <button
              type="button"
              onClick={() => resetGeneratedStory()}
              className="toy-btn rounded-xl border border-slate-300 bg-white px-2.5 py-2 text-xs font-extrabold text-slate-700 hover:bg-slate-100"
            >
              Restart
            </button>
          </div>

          {lastDrawn && (
            <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs font-bold text-emerald-950">
              Drew a{" "}
              <span className="font-extrabold" style={{ color: lastDrawn.colorHex }}>
                {lastDrawn.colorName}
              </span>{" "}
              counter! <b>{lastDrawn.prefix}</b> &rarr; <b>{lastDrawn.word}</b> (handed over to{" "}
              <b>Student {lastDrawn.sheetIdx}</b>)
            </div>
          )}

          {deadEndMsg && (
            <div className="rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-bold text-rose-800">
              {deadEndMsg}
            </div>
          )}

          {/* Live Generated Class Story */}
          <div className="rounded-2xl border-2 border-indigo-100 bg-white p-3.5">
            <div className="text-[11px] font-extrabold uppercase tracking-wide text-indigo-600 mb-1">
              Class Story Written Together ({genTokens.length} tokens)
            </div>
            <p className="font-display text-sm sm:text-base font-bold text-slate-900 leading-relaxed">
              {formatStoryTokens(genTokens)}
            </p>
          </div>

          {/* Shareback: Group A vs Group B */}
          {sharebackRuns && (
            <div className="rounded-2xl border-2 border-violet-200 bg-violet-50/70 p-3.5 space-y-2">
              <div className="text-xs font-extrabold text-violet-900">
                Class Shareback — Same Book, Same Cup, Two Different Stories!
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs">
                <div className="rounded-xl border border-violet-200 bg-white p-2.5">
                  <div className="font-extrabold text-violet-700 mb-1">Group A&apos;s Cup</div>
                  <p className="font-semibold text-slate-800">{sharebackRuns.groupA}</p>
                </div>
                <div className="rounded-xl border border-violet-200 bg-white p-2.5">
                  <div className="font-extrabold text-indigo-700 mb-1">Group B&apos;s Cup</div>
                  <p className="font-semibold text-slate-800">{sharebackRuns.groupB}</p>
                </div>
              </div>
              <p className="text-[11px] font-semibold text-violet-800">
                Ask the class: why did Group A and Group B write different stories from the exact
                same tally sheet?
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
