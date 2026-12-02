"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  Brain,
  Compass,
  Dices,
  Flame,
  Info,
  Layers,
  RotateCcw,
  Rocket,
  Sparkles,
  Sun,
  Trophy,
  Volume2,
  VolumeX,
  Wand2,
} from "lucide-react";
import confetti from "canvas-confetti";
import {
  HealthResponse,
  StepResponse,
  fetchHealth,
  fetchStep,
  formatTokenLabel,
  getApiBase,
} from "@/lib/api";
import { soundFx } from "@/lib/sound";
import { DetectiveCard } from "@/components/DetectiveAvatar";
import { ProbabilityWheel } from "@/components/ProbabilityWheel";
import { PredictionJourney } from "@/components/PredictionJourney";
import { StoryBookCanvas } from "@/components/StoryBookCanvas";
import { UnpluggedWorkshop } from "@/components/UnpluggedWorkshop";
import { WordGalaxy } from "@/components/WordGalaxy";
import { MISSIONS, QuestMissions } from "@/components/QuestMissions";

type TabId = "arena" | "compare" | "galaxy" | "missions";

const STARTER_PRESETS = [
  { label: "Little Dog", text: "Once upon a time, a little dog" },
  {
    label: 'Apple vs Ball ("eat" Demo!)',
    text: "Lily wanted to eat a big red",
  },
  {
    label: "Tiny Rabbit",
    text: "One sunny morning, a tiny rabbit hopped through the",
  },
  { label: "Ocean Fish", text: "Deep in the ocean, a blue fish" },
];

function getLevelInfo(xp: number) {
  if (xp >= 250) return { level: 4, title: "LLM Wizard", next: 400 };
  if (xp >= 140) return { level: 3, title: "Attention Master", next: 250 };
  if (xp >= 60) return { level: 2, title: "Word Detective", next: 140 };
  return { level: 1, title: "Story Apprentice", next: 60 };
}

export default function StoryCouncilAcademyPage() {
  const [tab, setTab] = useState<TabId>("arena");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [offlineError, setOfflineError] = useState(false);

  const [story, setStory] = useState("Once upon a time, a little dog");
  const [customDraft, setCustomDraft] = useState("Once upon a time, a little dog");
  const [mode, setMode] = useState<"transformer" | "ngram">("transformer");
  const [temperature, setTemperature] = useState(0.8);
  const [repPenalty, setRepPenalty] = useState(1.2);
  const [mutedHeads, setMutedHeads] = useState<number[]>([]);
  const [allowBlind, setAllowBlind] = useState(false);

  const [preview, setPreview] = useState<StepResponse | null>(null);
  const [previewKey, setPreviewKey] = useState<string | null>(null);
  const previewRequestId = useRef(0);
  const [hoveredHead, setHoveredHead] = useState<number | null>(null);
  const [selectedBet, setSelectedBet] = useState<string | null>(null);
  const [lastRolled, setLastRolled] = useState<string | null>(null);
  const [lastCommitProbability, setLastCommitProbability] = useState<number | null>(null);
  const [betFeedback, setBetFeedback] = useState<string>("");
  const [isSpinning, setIsSpinning] = useState(false);
  const [showLayers, setShowLayers] = useState(true);
  const [speakingIndex, setSpeakingIndex] = useState<number | null>(null);

  // Gamification HUD state
  const [xp, setXp] = useState(10);
  const [streak, setStreak] = useState(0);
  const [soundEnabled, setSoundEnabled] = useState(true);
  const [completedMissions, setCompletedMissions] = useState<string[]>([]);
  const [toastMsg, setToastMsg] = useState<string | null>(null);

  // Dice vs Brain Lab state
  const [compareResults, setCompareResults] = useState<{
    ngramStory: string;
    robotStory: string;
    transformerStory: string;
  } | null>(null);
  const [comparing, setComparing] = useState(false);

  const getPredictionKey = useCallback(
    (
      prompt: string,
      requestedMode: "transformer" | "ngram",
      requestedTemperature: number,
      requestedPenalty: number,
      requestedMutedHeads: number[]
    ) =>
      JSON.stringify({
        prompt,
        mode: requestedMode,
        temperature: requestedTemperature,
        repetitionPenalty: requestedPenalty,
        mutedHeads: [...requestedMutedHeads].sort((a, b) => a - b),
      }),
    []
  );

  const awardXp = useCallback((amount: number, missionId?: string) => {
    setXp((prev) => prev + amount);
    if (missionId) {
      setCompletedMissions((prev) => {
        if (prev.includes(missionId)) return prev;
        const m = MISSIONS.find((item) => item.id === missionId);
        const bonus = m ? m.xp : 0;
        if (bonus > 0) {
          setXp((cur) => cur + bonus);
        }
        setToastMsg(`Mission Unlocked: ${m?.title || missionId} (+${bonus} XP!)`);
        setTimeout(() => setToastMsg(null), 4200);
        return [...prev, missionId];
      });
    }
  }, []);

  const refreshPreview = useCallback(
    async (
      promptText: string,
      curMode: "transformer" | "ngram",
      curTemp: number,
      curPen: number,
      curMuted: number[]
    ) => {
      const key = getPredictionKey(promptText, curMode, curTemp, curPen, curMuted);
      const requestId = ++previewRequestId.current;
      try {
        const res = await fetchStep({
          prompt: promptText,
          mode: curMode,
          temperature: curTemp,
          repetition_penalty: curPen,
          muted_heads: curMuted,
          top_k: 5,
          selection_mode: "most_likely",
        });
        // React effects can finish out of order when settings change quickly.
        // Never let an older prediction replace the one on screen.
        if (requestId !== previewRequestId.current) return;
        setPreview(res);
        setPreviewKey(key);
        setOfflineError(false);

        // Auto-detect Mission 2: Head 1 ablation on "eat a big red"!
        if (
          promptText.toLowerCase().includes("eat a big red") &&
          curMuted.includes(1)
        ) {
          awardXp(0, "head_ablation");
        }
      } catch {
        setOfflineError(true);
      }
    },
    [awardXp, getPredictionKey]
  );

  useEffect(() => {
    fetchHealth()
      .then((h) => {
        setHealth(h);
        setOfflineError(false);
      })
      .catch(() => setOfflineError(true));
  }, []);

  useEffect(() => {
    // While the new prediction is loading, do not display candidates from a
    // different prompt or set of controls.
    setPreview(null);
    setPreviewKey(null);
    refreshPreview(story, mode, temperature, repPenalty, mutedHeads);
  }, [story, mode, temperature, repPenalty, mutedHeads, refreshPreview]);

  function toggleHeadSleep(headNum: number) {
    setMutedHeads((prev) => {
      const next = prev.includes(headNum)
        ? prev.filter((h) => h !== headNum)
        : [...prev, headNum];
      if (next.includes(headNum)) soundFx.sleep(soundEnabled);
      else soundFx.wake(soundEnabled);
      return next;
    });
  }

  async function handleRollNextWord() {
    if (mutedHeads.length >= 5 && !allowBlind) return;
    setIsSpinning(true);
    soundFx.diceTick(soundEnabled, 1);

    try {
      const currentKey = getPredictionKey(story, mode, temperature, repPenalty, mutedHeads);
      // Commit the exact prediction the learner inspected. The Story Arena
      // never makes a second random draw after showing its candidates.
      const stepRes =
        preview && previewKey === currentKey
          ? preview
          : await fetchStep({
              prompt: story,
              mode,
              temperature,
              repetition_penalty: repPenalty,
              muted_heads: mutedHeads,
              top_k: 5,
              selection_mode: "most_likely",
            });

      if (stepRes.chosen_word !== stepRes.overall_top[0]?.word) {
        throw new Error("Generated word does not match the displayed top choice.");
      }

      setTimeout(() => {
        setIsSpinning(false);
        const winner = stepRes.chosen_word;
        setLastRolled(winner);
        setLastCommitProbability(stepRes.overall_top[0]?.probability ?? null);

        if (selectedBet !== null) {
          const top3 = stepRes.overall_top.slice(0, 3).map((c) => c.word);
          if (selectedBet === winner) {
            soundFx.win(soundEnabled);
            setStreak((s) => s + 1);
            awardXp(20, "first_bet");
            confetti({ particleCount: 50, spread: 60, origin: { y: 0.7 } });
            setBetFeedback(
              `Bullseye! "${formatTokenLabel(winner)}" won just as you predicted! (+20 XP)`
            );
          } else if (top3.includes(selectedBet)) {
            soundFx.pop(soundEnabled);
            setStreak((s) => s + 1);
            awardXp(10, "first_bet");
            setBetFeedback(
              `Close! "${formatTokenLabel(winner)}" won, and your bet "${formatTokenLabel(
                selectedBet
              )}" was in the Top 3! (+10 XP)`
            );
          } else {
            soundFx.miss(soundEnabled);
            setStreak(0);
            setBetFeedback(
              `The council chose "${formatTokenLabel(winner)}" instead of "${formatTokenLabel(
                selectedBet
              )}". Try another bet!`
            );
          }
          setSelectedBet(null);
        } else {
          soundFx.pop(soundEnabled);
          awardXp(5);
          setBetFeedback(
            `Added "${formatTokenLabel(winner)}" — it was the #1 displayed choice (${stepRes.overall_top[0]?.probability ?? 0}%).`
          );
        }

        setPreview(null);
        setPreviewKey(null);
        setStory(stepRes.updated_story);
        setCustomDraft(stepRes.updated_story);
      }, 320);
    } catch {
      setIsSpinning(false);
      setOfflineError(true);
      setBetFeedback("No word was added because the prediction did not pass the consistency check.");
    }
  }

  async function handleWriteBurst(count = 5) {
    if (mutedHeads.length >= 5 && !allowBlind) return;
    let running = story;
    for (let i = 0; i < count; i++) {
      soundFx.diceTick(soundEnabled, i);
      const res = await fetchStep({
        prompt: running,
        mode,
        temperature,
        repetition_penalty: repPenalty,
        muted_heads: mutedHeads,
        selection_mode: "most_likely",
      });
      if (res.chosen_word !== res.overall_top[0]?.word) {
        throw new Error("Generated word does not match the displayed top choice.");
      }
      running = res.updated_story;
      setStory(running);
      setCustomDraft(running);
      setLastRolled(res.chosen_word);
      setLastCommitProbability(res.overall_top[0]?.probability ?? null);
    }
    soundFx.win(soundEnabled);
    awardXp(15);
  }

  function handleSelectStarter(text: string) {
    soundFx.pop(soundEnabled);
    setStory(text);
    setCustomDraft(text);
    setSelectedBet(null);
    setLastRolled(null);
    setLastCommitProbability(null);
    setBetFeedback("");
  }

  function handleDramaticReading() {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    const tokens = preview?.context_tokens ?? story.split(/\s+/);
    const utter = new SpeechSynthesisUtterance(story);
    utter.rate = 0.94;
    utter.pitch = 1.05;

    let step = 0;
    const timer = window.setInterval(() => {
      setSpeakingIndex(step);
      step += 1;
      if (step >= tokens.length) {
        window.clearInterval(timer);
      }
    }, 340);

    utter.onend = () => {
      window.clearInterval(timer);
      setSpeakingIndex(null);
    };
    window.speechSynthesis.speak(utter);
    awardXp(10);
  }

  async function runCompareLab(starter: string) {
    setComparing(true);
    try {
      const rollN = async (
        cMode: "transformer" | "ngram",
        cTemp: number,
        cPen: number
      ): Promise<string> => {
        let cur = starter;
        for (let i = 0; i < 16; i++) {
          const r = await fetchStep({
            prompt: cur,
            mode: cMode,
            temperature: cTemp,
            repetition_penalty: cPen,
            muted_heads: [],
            selection_mode: cTemp <= 0.05 ? "most_likely" : "sample",
          });
          cur = r.updated_story;
        }
        return cur;
      };
      const [ngramStory, robotStory, transformerStory] = await Promise.all([
        rollN("ngram", 0.8, 1.0),
        rollN("transformer", 0.0, 1.0),
        rollN("transformer", 0.8, 1.25),
      ]);
      setCompareResults({ ngramStory, robotStory, transformerStory });
      soundFx.win(soundEnabled);
      awardXp(20, "robot_loop");
    } finally {
      setComparing(false);
    }
  }

  const levelInfo = getLevelInfo(xp);
  const activeHeadCount = 5 - mutedHeads.length;
  const allSleeping = activeHeadCount === 0;
  const topWinnerWord = preview?.overall_top?.[0]?.word ?? null;

  return (
    <div className="min-h-screen pb-12">
      {/* Top Academy HUD */}
      <header className="sticky top-0 z-30 border-b-2 border-indigo-100 bg-white/90 backdrop-blur-md">
        <div className="mx-auto max-w-7xl px-4 py-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-br from-indigo-600 to-violet-600 text-white shadow-md">
              <Wand2 className="h-6 w-6" />
            </div>
            <div>
              <h1 className="font-display text-xl font-bold text-slate-900 leading-tight">
                Story Council Academy
              </h1>
              <p className="text-xs font-semibold text-slate-500">
                From-Scratch 5-Head Story Transformer &amp; <i>LLMs Unplugged</i>
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            {/* Level & XP Bar */}
            <div className="flex items-center gap-2 rounded-2xl border-2 border-amber-200 bg-amber-50 px-3 py-1.5">
              <Trophy className="h-4 w-4 text-amber-600" />
              <div>
                <div className="text-[11px] font-extrabold text-amber-900 leading-none">
                  Lv.{levelInfo.level} {levelInfo.title}
                </div>
                <div className="mt-1 flex items-center gap-1.5">
                  <div className="h-1.5 w-20 rounded-full bg-amber-200 overflow-hidden">
                    <div
                      className="h-full bg-amber-500 transition-all duration-300"
                      style={{ width: `${Math.min(100, (xp / levelInfo.next) * 100)}%` }}
                    />
                  </div>
                  <span className="text-[10px] font-extrabold text-amber-800">{xp} XP</span>
                </div>
              </div>
            </div>

            {/* Streak */}
            <div className="flex items-center gap-1 rounded-full border-2 border-orange-200 bg-orange-50 px-3 py-1.5 text-xs font-extrabold text-orange-700">
              <Flame className="h-4 w-4 text-orange-500" /> {streak} Streak
            </div>

            {/* Model Pill */}
            <div
              className={`rounded-full px-3 py-1.5 text-xs font-extrabold border-2 ${
                offlineError
                  ? "bg-rose-50 border-rose-200 text-rose-700"
                  : "bg-emerald-50 border-emerald-200 text-emerald-700"
              }`}
            >
              {offlineError
                ? "Backend Offline"
                : mode === "ngram"
                ? "Dice Book (N-Gram) Mode"
                : health?.transformer_ready
                ? `5-Head Transformer (${(health.transformer_params / 1e6).toFixed(2)}M)`
                : "Transformer Unavailable"}
            </div>

            {/* Sound Toggle */}
            <button
              type="button"
              onClick={() => setSoundEnabled((s) => !s)}
              className="toy-btn rounded-full border-2 border-slate-200 bg-white p-2 text-slate-700 hover:bg-slate-100"
              title={soundEnabled ? "Mute sound effects" : "Enable sound effects"}
            >
              {soundEnabled ? <Volume2 className="h-4 w-4" /> : <VolumeX className="h-4 w-4" />}
            </button>
          </div>
        </div>

        {/* Navigation Tabs */}
        <div className="mx-auto max-w-7xl px-4 pb-2.5 flex flex-wrap gap-2">
          {[
            { id: "arena" as TabId, label: "1. 5-Head Story Arena", icon: Brain },
            { id: "compare" as TabId, label: "2. Dice vs. Brain Lab", icon: Dices },
            { id: "galaxy" as TabId, label: "3. Word Galaxy", icon: Compass },
            {
              id: "missions" as TabId,
              label: `4. Missions & Quiz (${completedMissions.length}/${MISSIONS.length})`,
              icon: Rocket,
            },
          ].map((item) => {
            const Icon = item.icon;
            const active = tab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => {
                  soundFx.pop(soundEnabled);
                  setTab(item.id);
                }}
                className={`toy-btn flex items-center gap-1.5 rounded-2xl px-4 py-2 text-xs sm:text-sm font-extrabold border-2 ${
                  active
                    ? "bg-indigo-600 border-indigo-800 border-b-4 text-white shadow"
                    : "bg-slate-50 border-slate-200 text-slate-700 hover:bg-indigo-50"
                }`}
              >
                <Icon className="h-4 w-4" />
                {item.label}
              </button>
            );
          })}
        </div>
      </header>

      {/* Achievement Toast */}
      {toastMsg && (
        <div className="fixed bottom-5 right-5 z-50 rounded-2xl border-2 border-emerald-400 bg-emerald-600 px-4 py-3 text-sm font-extrabold text-white shadow-xl animate-pop-in flex items-center gap-2">
          <Sparkles className="h-5 w-5 text-amber-300" />
          {toastMsg}
        </div>
      )}

      <main className="mx-auto max-w-7xl px-4 pt-5 space-y-5">
        {offlineError && (
          <div className="rounded-2xl border-2 border-rose-300 bg-rose-50 px-4 py-3 text-sm font-bold text-rose-800">
            Cannot reach the AI engine at <code>{getApiBase() || "this server"}</code>. If running
            locally, start it with <code>python -m backend.server --port 8000</code>!
          </div>
        )}

        {/* TAB 1: STORY ARENA */}
        {tab === "arena" && (
          <>
            <StoryBookCanvas
              story={story}
              previewPrompt={preview?.prompt}
              tokens={preview?.context_tokens ?? []}
              unknownWords={preview?.unknown_words ?? []}
              heads={preview?.heads ?? []}
              hoveredHead={hoveredHead}
              allHeadsSleeping={allSleeping}
              speakingIndex={speakingIndex}
            />

            <PredictionJourney
              mode={mode}
              heads={preview?.heads ?? []}
              candidates={preview?.overall_top ?? []}
              ready={preview !== null}
            />

            {/* Controls Bar */}
            <div className="rounded-3xl border-2 border-slate-200 bg-white p-4 shadow-md space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap gap-1.5">
                  {STARTER_PRESETS.map((preset) => (
                    <button
                      key={preset.label}
                      type="button"
                      onClick={() => handleSelectStarter(preset.text)}
                      className={`toy-btn rounded-full px-3 py-1 text-xs font-extrabold border ${
                        story.startsWith(preset.text)
                          ? "bg-amber-200 border-amber-400 text-amber-950"
                          : "bg-slate-100 border-slate-200 text-slate-700 hover:bg-amber-50"
                      }`}
                    >
                      {preset.label}
                    </button>
                  ))}
                </div>

                <label className="flex items-center gap-2 text-xs font-bold text-slate-600 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={allowBlind}
                    onChange={(e) => setAllowBlind(e.target.checked)}
                    className="h-4 w-4 accent-rose-600"
                  />
                  Allow Blind 1-Word Mode (0 heads)
                </label>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-12 gap-3 items-end">
                <div className="md:col-span-5">
                  <label className="block text-xs font-extrabold text-slate-500 mb-1">
                    Custom Story Prompt
                  </label>
                  <div className="flex gap-1.5">
                    <input
                      type="text"
                      value={customDraft}
                      onChange={(e) => setCustomDraft(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === "Enter" && customDraft.trim()) {
                          setStory(customDraft.trim());
                        }
                      }}
                      className="flex-1 rounded-xl border-2 border-slate-200 px-3 py-2 text-sm font-bold focus:border-indigo-500 focus:outline-none"
                    />
                    <button
                      type="button"
                      onClick={() => {
                        if (!customDraft.trim()) return;
                        setStory(customDraft.trim());
                        setSelectedBet(null);
                        setLastRolled(null);
                        setLastCommitProbability(null);
                        setBetFeedback("");
                      }}
                      className="toy-btn rounded-xl border-2 border-slate-300 bg-slate-100 px-3 py-2 text-xs font-extrabold text-slate-800 hover:bg-slate-200"
                    >
                      Set
                    </button>
                  </div>
                </div>

                <div className="md:col-span-3">
                  <label className="block text-xs font-extrabold text-slate-500 mb-1">
                    AI Brain Mode
                  </label>
                  <select
                    value={mode}
                    onChange={(e) => setMode(e.target.value as "transformer" | "ngram")}
                    className="w-full rounded-xl border-2 border-slate-200 bg-white px-3 py-2 text-sm font-bold focus:border-indigo-500 focus:outline-none"
                  >
                    <option value="transformer">5-Head Transformer</option>
                    <option value="ngram">Dice Book (N-Gram)</option>
                  </select>
                </div>

                <div className="md:col-span-2">
                  <label className="block text-xs font-extrabold text-slate-500 mb-1">
                    Score sharpness (Temp): <span className="text-indigo-700">{temperature}</span>
                  </label>
                  <input
                    type="range"
                    min={0}
                    max={1.5}
                    step={0.1}
                    value={temperature}
                    onChange={(e) => setTemperature(parseFloat(e.target.value))}
                    className="w-full accent-indigo-600"
                  />
                  <p className="mt-1 text-[10px] font-semibold text-slate-400">Changes score spread here; dice sampling lives in the comparison lab.</p>
                </div>

                <div className="md:col-span-2">
                  <label className="block text-xs font-extrabold text-slate-500 mb-1">
                    No-Echo Guard: <span className="text-indigo-700">{repPenalty}</span>
                  </label>
                  <input
                    type="range"
                    min={1.0}
                    max={1.8}
                    step={0.1}
                    value={repPenalty}
                    onChange={(e) => setRepPenalty(parseFloat(e.target.value))}
                    className="w-full accent-indigo-600"
                  />
                </div>
              </div>

              <div className="flex flex-wrap items-center gap-2.5">
                <button
                  type="button"
                  disabled={isSpinning || (allSleeping && !allowBlind)}
                  onClick={handleRollNextWord}
                  className="toy-btn flex items-center gap-2 rounded-2xl bg-indigo-600 border-b-4 border-indigo-800 px-5 py-2.5 text-sm font-extrabold text-white hover:bg-indigo-500 disabled:opacity-50"
                >
                  <Sparkles className="h-4 w-4" />{" "}
                  Add Most-Likely Word
                </button>
                <button
                  type="button"
                  disabled={allSleeping && !allowBlind}
                  onClick={() => handleWriteBurst(6)}
                  className="toy-btn rounded-2xl bg-amber-500 border-b-4 border-amber-700 px-4 py-2.5 text-sm font-extrabold text-white hover:bg-amber-400 disabled:opacity-50"
                >
                  Write 6 Words
                </button>
                <button
                  type="button"
                  onClick={handleDramaticReading}
                  className="toy-btn flex items-center gap-1.5 rounded-2xl bg-emerald-600 border-b-4 border-emerald-800 px-4 py-2.5 text-sm font-extrabold text-white hover:bg-emerald-500"
                >
                  <Volume2 className="h-4 w-4" /> Dramatic Reading
                </button>
                <button
                  type="button"
                  onClick={() => {
                    soundFx.wake(soundEnabled);
                    setMutedHeads([]);
                  }}
                  className="toy-btn flex items-center gap-1.5 rounded-2xl bg-slate-100 border-b-4 border-slate-300 px-4 py-2.5 text-sm font-extrabold text-slate-800 hover:bg-slate-200"
                >
                  <Sun className="h-4 w-4 text-amber-500" /> Wake All Heads
                </button>
                <button
                  type="button"
                  onClick={() => handleSelectStarter(STARTER_PRESETS[0].text)}
                  className="toy-btn flex items-center gap-1.5 rounded-2xl bg-slate-100 border-b-4 border-slate-300 px-4 py-2.5 text-sm font-extrabold text-slate-800 hover:bg-slate-200"
                >
                  <RotateCcw className="h-4 w-4" /> Reset
                </button>
              </div>

              {allSleeping && (
                <div className="rounded-2xl border border-rose-200 bg-rose-50 px-3.5 py-2 text-xs font-bold text-rose-800">
                  {allowBlind
                    ? "Blind 1-Word Mode Active: Earlier story words are hidden from the AI. Notice how it turns into a disconnected 1-word Markov chain!"
                    : "All 5 Detectives are napping! Wake at least 1 Detective (or tick 'Allow Blind 1-Word Mode') to keep generating."}
                </div>
              )}

              <div className="flex items-start gap-2 rounded-2xl border border-sky-200 bg-sky-50 px-3.5 py-2 text-xs font-semibold text-sky-950">
                <Info className="mt-0.5 h-4 w-4 shrink-0 text-sky-700" />
                <span>
                  <b>Reality check:</b> this is a small story model trained on a limited word book. Its scores show what it learned from that data—not facts or a promise of a sensible sentence.
                </span>
              </div>

              {betFeedback && (
                <div className="rounded-2xl border border-indigo-200 bg-indigo-50 px-3.5 py-2 text-xs sm:text-sm font-extrabold text-indigo-900 animate-pop-in">
                  {betFeedback}
                </div>
              )}
            </div>

            {/* 5 Expressive Detective Heads */}
            <div className="space-y-2.5">
              <div className="flex flex-wrap items-center justify-between gap-2 px-1">
                <span className="text-xs font-extrabold text-slate-600">
                  {mode === "transformer"
                    ? "5 last-layer attention-head readouts (the full model uses 20 heads across 4 layers)"
                    : "5 Dice Book Context Columns (word-pattern counters, not Transformer heads)"}
                </span>
                <span className="text-[11px] font-semibold text-slate-500">
                  Full-model next-word scores. Deterministic mode always adds rank #1.
                </span>
              </div>

              {preview && preview.overall_top.length > 0 && (
                <div className="flex flex-wrap items-center gap-2 rounded-2xl border border-indigo-200 bg-white/90 px-3.5 py-2 shadow-sm">
                  <span className="text-xs font-extrabold text-indigo-800">
                    Full-model top next-word scores (rank #1 is added):
                  </span>
                  {preview.overall_top.map((c) => {
                    const isBet = selectedBet === c.word;
                    return (
                      <button
                        key={`bar-${c.word}`}
                        type="button"
                        onClick={() => {
                          soundFx.pop(soundEnabled);
                          setSelectedBet((cur) => (cur === c.word ? null : c.word));
                        }}
                        className={`toy-btn rounded-full px-2.5 py-0.5 text-xs font-extrabold border ${
                          isBet
                            ? "bg-amber-300 border-amber-500 text-amber-950"
                            : "bg-indigo-50 border-indigo-200 text-indigo-900 hover:bg-indigo-100"
                        }`}
                      >
                        {formatTokenLabel(c.word)} {c.probability}%
                      </button>
                    );
                  })}
                </div>
              )}

              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3.5">
              {(preview?.heads ?? []).map((h) => (
                <DetectiveCard
                  key={h.head}
                  head={h}
                  matchesFinalChoice={h.top_word === topWinnerWord}
                  selectedBet={selectedBet}
                  isHovered={hoveredHead === h.head}
                  onToggleSleep={toggleHeadSleep}
                  onHover={setHoveredHead}
                  onSelectBet={(w) => {
                    soundFx.pop(soundEnabled);
                    setSelectedBet((cur) => (cur === w ? null : w));
                  }}
                />
              ))}
              </div>
            </div>

            {/* Bottom Row: Probability Roulette + Layer X-Ray */}
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
              <div className="lg:col-span-6">
                <ProbabilityWheel
                  candidates={preview?.overall_top ?? []}
                  temperature={temperature}
                  isSpinning={isSpinning}
                  lastWinner={lastRolled}
                  lastWinnerProbability={lastCommitProbability}
                  selectedBet={selectedBet}
                  onSelectBet={(w) => {
                    soundFx.pop(soundEnabled);
                    setSelectedBet((cur) => (cur === w ? null : w));
                  }}
                />
              </div>

              <div className="lg:col-span-6 rounded-3xl border-2 border-indigo-100 bg-white p-4 shadow-md">
                <div className="flex items-center justify-between mb-2">
                  <div>
                    <h3 className="font-display text-base font-bold text-slate-800 flex items-center gap-1.5">
                      <Layers className="h-4 w-4 text-indigo-600" /> 4 Rounds of Discussion (Layers 1–4)
                    </h3>
                    <p className="text-xs text-slate-500">
                      Each layer is like a team discussion round—watch the best guess sharpen from
                      Round 1 to Round 4!
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => setShowLayers((s) => !s)}
                    className="rounded-full bg-slate-100 px-3 py-1 text-xs font-bold text-slate-700"
                  >
                    {showLayers ? "Hide" : "Show"}
                  </button>
                </div>

                {showLayers && (
                  <div className="space-y-2 mt-3">
                    {preview?.layers && preview.layers.length > 0 ? (
                      preview.layers.map((layer) => (
                        <div
                          key={layer.layer}
                          className="flex items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-slate-50 px-3.5 py-2"
                        >
                          <div className="flex items-center gap-2">
                            <span className="rounded-lg bg-indigo-600 px-2 py-0.5 text-xs font-extrabold text-white">
                              Round {layer.layer} (L{layer.layer})
                            </span>
                            <span className="font-display text-sm font-bold text-slate-900">
                              {formatTokenLabel(layer.top_word)}
                            </span>
                          </div>
                          <div className="flex items-center gap-2">
                            <div className="h-2 w-24 rounded-full bg-slate-200 overflow-hidden">
                              <div
                                className="h-full bg-indigo-500"
                                style={{ width: `${Math.min(100, layer.probability)}%` }}
                              />
                            </div>
                            <span className="w-11 text-right text-xs font-extrabold text-slate-700">
                              {layer.probability}%
                            </span>
                          </div>
                        </div>
                      ))
                    ) : (
                      <div className="rounded-2xl bg-amber-50 border border-amber-200 p-4 text-xs font-bold text-amber-900">
                        Dice Book (N-Gram) mode counts word pairs directly without hidden neural
                        rounds!
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>

            {/* Training Scale + Honest Classroom Analogy Note */}
            <div className="rounded-2xl border border-indigo-200 bg-white/85 px-4 py-3 text-xs text-slate-700 flex flex-wrap items-center justify-between gap-2 shadow-sm">
              <span>
                <b className="text-indigo-900">How I learned:</b> I read{" "}
                <b className="text-indigo-700">200,000 short stories</b> (42.3 million word cards!)
                and tuned 6.33 million number dials.
              </span>
              <span className="text-slate-500 font-semibold">
                Analogy Note: &ldquo;5 Detectives&rdquo;, &ldquo;4 Rounds&rdquo;, and &ldquo;Cup of
                Counters&rdquo; help us picture the math—inside the computer, it is matrix math on
                word numbers.
              </span>
            </div>
          </>
        )}

        {/* TAB 2: DICE VS BRAIN LAB */}
        {tab === "compare" && (
          <div className="space-y-5">
            <div className="rounded-3xl border-2 border-indigo-200 bg-white p-6 shadow-md space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h2 className="font-display text-xl font-bold text-slate-900">
                    Dice Book vs. Greedy Robot vs. 5-Head Brain
                  </h2>
                  <p className="text-sm text-slate-600">
                    See side-by-side why <i>LLMs Unplugged</i> N-grams forget the plot, why Greedy
                    Robots repeat themselves forever, and how your 5-Head Transformer solves both!
                  </p>
                </div>
                <button
                  type="button"
                  disabled={comparing}
                  onClick={() => runCompareLab("Once upon a time, a little dog")}
                  className="toy-btn rounded-2xl bg-indigo-600 border-b-4 border-indigo-800 px-5 py-2.5 text-sm font-extrabold text-white hover:bg-indigo-500 disabled:opacity-50"
                >
                  {comparing ? "Generating 3 Stories..." : "Run Live 3-Way Comparison!"}
                </button>
              </div>

              {compareResults ? (
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div className="rounded-2xl border-2 border-amber-200 bg-amber-50/70 p-4">
                    <div className="text-xs font-extrabold uppercase text-amber-800 mb-1">
                      1. LLMs Unplugged Dice Book (N-Gram)
                    </div>
                    <p className="text-sm font-semibold text-slate-800 leading-relaxed">
                      {compareResults.ngramStory}
                    </p>
                  </div>
                  <div className="rounded-2xl border-2 border-rose-200 bg-rose-50/70 p-4">
                    <div className="text-xs font-extrabold uppercase text-rose-800 mb-1">
                      2. Greedy Robot (Temp 0.0, Echo Guard 1.0)
                    </div>
                    <p className="text-sm font-semibold text-slate-800 leading-relaxed">
                      {compareResults.robotStory}
                    </p>
                  </div>
                  <div className="rounded-2xl border-2 border-emerald-300 bg-emerald-50/80 p-4">
                    <div className="text-xs font-extrabold uppercase text-emerald-800 mb-1">
                      3. 5-Head Brain (Temp 0.8, Echo Guard 1.25)
                    </div>
                    <p className="text-sm font-semibold text-slate-800 leading-relaxed">
                      {compareResults.transformerStory}
                    </p>
                  </div>
                </div>
              ) : (
                <div className="rounded-2xl border-2 border-dashed border-slate-200 bg-slate-50 p-8 text-center text-sm font-bold text-slate-500">
                  Click <b>&ldquo;Run Live 3-Way Comparison!&rdquo;</b> to generate 16 words with each
                  method and earn the <b>Rescue the Stuck Robot</b> badge!
                </div>
              )}
            </div>

            {/* Live LLMs Unplugged Classroom Workshop */}
            <UnpluggedWorkshop soundEnabled={soundEnabled} onAwardXp={awardXp} />
          </div>
        )}

        {/* TAB 3: WORD GALAXY */}
        {tab === "galaxy" && (
          <WordGalaxy soundEnabled={soundEnabled} onAwardXp={awardXp} />
        )}

        {/* TAB 4: MISSIONS & QUIZ */}
        {tab === "missions" && (
          <QuestMissions
            completedMissions={completedMissions}
            xp={xp}
            soundEnabled={soundEnabled}
            onCompleteQuiz={(sc) => awardXp(sc * 15)}
          />
        )}
      </main>
    </div>
  );
}
