"use client";

import React, { useEffect, useState } from "react";
import { Award, CheckCircle2, ClipboardCheck, Download, Rocket, Sparkles, Trash2 } from "lucide-react";
import confetti from "canvas-confetti";
import { soundFx } from "@/lib/sound";

export interface MissionDef {
  id: string;
  title: string;
  description: string;
  xp: number;
  hint: string;
}

export const MISSIONS: MissionDef[] = [
  {
    id: "first_bet",
    title: "1. Mind Reader",
    description: "Predict a candidate word, then add the Council's most-likely choice to your story.",
    xp: 30,
    hint: "In Story Arena, click any word on the Most-Likely Meter, then click Add Most-Likely Word!",
  },
  {
    id: "head_ablation",
    title: "2. The 'Eat' Detective Mystery",
    description:
      'Pick "Lily wanted to eat a big red", then put Head 1 (Scout) to sleep and watch the Council predictions change!',
    xp: 50,
    hint: "Watch Scout's eye—it looks directly at the word 'eat'!",
  },
  {
    id: "robot_loop",
    title: "3. Rescue the Stuck Robot",
    description:
      "Compare Robot Mode (Temperature 0.0, Echo Guard 1.0) vs. Storyteller Mode (Temperature 0.8, Echo Guard 1.2).",
    xp: 40,
    hint: "Open the Dice vs. Brain Lab tab or adjust the Temperature slider down to 0.0 and back up.",
  },
  {
    id: "impostor_hunter",
    title: "4. Embedding Detective",
    description: "Spot the Word Impostor inside the Word Neighbourhood Galaxy.",
    xp: 30,
    hint: "Open Word Galaxy and pick the word that lives far away from the cluster.",
  },
];

const QUIZ_QUESTIONS = [
  {
    q: "When an AI writes a story, how does it choose the next word?",
    options: [
      "It understands the story like a human brain with feelings",
      "It calculates probabilities for possible next words, then can choose the top word or sample",
      "It copies and pastes an entire book from the internet",
    ],
    correct: 1,
    explain:
      "LLMs don't think or feel—they score every word in their vocabulary, then either choose the top score or sample from probabilities.",
  },
  {
    q: "Why do we have 5 Attention Heads (5 Detectives) instead of just 1?",
    options: [
      "Each head can focus on different clues (like characters, verbs, or earlier actions)",
      "So the computer runs slower",
      "Because stories can only have 5 words",
    ],
    correct: 0,
    explain:
      "Multiple heads let the model pay attention to different clues in the sentence at the exact same time!",
  },
  {
    q: "What happens if Temperature = 0.0 and Repetition Penalty = 1.0 (Greedy Robot)?",
    options: [
      "The AI gets extra creative and silly",
      "The AI always picks the single highest-scoring word and can get stuck repeating loops",
      "The AI turns into an image generator",
    ],
    correct: 1,
    explain:
      "Always picking the #1 word makes stories predictable and prone to repeating the same phrase over and over.",
  },
  {
    q: "Why do words like 'dog', 'cat', and 'puppy' sit close together in Word Galaxy?",
    options: [
      "Because they start with the same letter",
      "Because they appear in similar story contexts, so their learned embeddings cluster together",
      "Because someone sorted the dictionary alphabetically",
    ],
    correct: 1,
    explain:
      "Word embeddings place words with similar meanings and story roles near each other in vector space.",
  },
  {
    q: "If you put ALL 5 attention heads to sleep, what can the Transformer still see?",
    options: [
      "The entire story from word 1",
      "Nothing at all—it outputs zero",
      "Only the single very last word (acting like a 1-word Markov guesser)",
    ],
    correct: 2,
    explain:
      "Attention is how the Transformer looks backward! Without attention, only the last word flows through the MLP layers.",
  },
];

interface QuestMissionsProps {
  completedMissions: string[];
  xp: number;
  soundEnabled: boolean;
  onCompleteQuiz: (score: number, total: number) => void;
}

export interface StudyEntry {
  studentId: string;
  phase: "pre" | "post";
  score: number;
  total: number;
  answers: Record<number, number>;
  openResponse: string;
  timestamp: string;
}

const STORAGE_KEY = "story_council_study_log_v1";

export function QuestMissions({
  completedMissions,
  xp,
  soundEnabled,
  onCompleteQuiz,
}: QuestMissionsProps) {
  const [studentId, setStudentId] = useState("S01");
  const [phase, setPhase] = useState<"pre" | "post">("pre");
  const [answers, setAnswers] = useState<Record<number, number>>({});
  const [openResponse, setOpenResponse] = useState("");
  const [submitted, setSubmitted] = useState(false);
  const [studyLog, setStudyLog] = useState<StudyEntry[]>([]);

  useEffect(() => {
    try {
      const raw = window.localStorage.getItem(STORAGE_KEY);
      if (raw) setStudyLog(JSON.parse(raw));
    } catch {
      // Ignore storage errors in private mode.
    }
  }, []);

  const quizScore = QUIZ_QUESTIONS.reduce(
    (acc, q, idx) => acc + (answers[idx] === q.correct ? 1 : 0),
    0
  );

  function saveEntry(entry: StudyEntry) {
    setStudyLog((prev) => {
      const filtered = prev.filter(
        (e) => !(e.studentId === entry.studentId && e.phase === entry.phase)
      );
      const next = [...filtered, entry];
      try {
        window.localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
      } catch {
        // Ignore storage errors.
      }
      return next;
    });
  }

  function submitQuiz() {
    setSubmitted(true);
    saveEntry({
      studentId: studentId.trim() || "S01",
      phase,
      score: quizScore,
      total: QUIZ_QUESTIONS.length,
      answers,
      openResponse: openResponse.trim(),
      timestamp: new Date().toISOString(),
    });
    if (quizScore >= 4) {
      soundFx.win(soundEnabled);
      confetti({ particleCount: 80, spread: 75, origin: { y: 0.65 } });
    } else {
      soundFx.pop(soundEnabled);
    }
    onCompleteQuiz(quizScore, QUIZ_QUESTIONS.length);
  }

  function downloadFile(content: string, filename: string, mime: string) {
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  }

  function exportCsv() {
    const header = "student_id,phase,score,total,q1,q2,q3,q4,q5,open_response,timestamp";
    const rows = studyLog.map((e) => {
      const qs = [0, 1, 2, 3, 4].map((i) => (e.answers[i] === QUIZ_QUESTIONS[i].correct ? 1 : 0));
      const cleanOpen = `"${(e.openResponse || "").replaceAll('"', '""')}"`;
      return `${e.studentId},${e.phase},${e.score},${e.total},${qs.join(",")},${cleanOpen},${e.timestamp}`;
    });
    downloadFile([header, ...rows].join("\n"), "story_council_study_results.csv", "text/csv");
  }

  function exportJson() {
    downloadFile(
      JSON.stringify(studyLog, null, 2),
      "story_council_study_results.json",
      "application/json"
    );
  }

  const preAvg = (() => {
    const pres = studyLog.filter((e) => e.phase === "pre");
    return pres.length ? (pres.reduce((a, b) => a + b.score, 0) / pres.length).toFixed(2) : null;
  })();
  const postAvg = (() => {
    const posts = studyLog.filter((e) => e.phase === "post");
    return posts.length ? (posts.reduce((a, b) => a + b.score, 0) / posts.length).toFixed(2) : null;
  })();

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
      {/* Missions Checklist */}
      <div className="lg:col-span-5 rounded-3xl border-2 border-indigo-200 bg-white p-5 shadow-md">
        <div className="flex items-center justify-between mb-3">
          <h2 className="font-display text-lg font-bold text-slate-800 flex items-center gap-2">
            <Rocket className="h-5 w-5 text-indigo-600" /> AI Detective Missions
          </h2>
          <span className="rounded-full bg-indigo-100 px-3 py-0.5 text-xs font-extrabold text-indigo-800">
            {completedMissions.length} / {MISSIONS.length} Done
          </span>
        </div>
        <p className="text-xs text-slate-500 mb-4">
          Experiment with the live 5-Head Transformer to unlock every mission badge! Current XP:{" "}
          <b>{xp}</b>
        </p>

        <div className="space-y-3">
          {MISSIONS.map((m) => {
            const done = completedMissions.includes(m.id);
            return (
              <div
                key={m.id}
                className={`rounded-2xl border-2 p-3.5 transition-all ${
                  done
                    ? "bg-emerald-50/80 border-emerald-300"
                    : "bg-slate-50/80 border-slate-200"
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="font-display text-sm font-bold text-slate-900 flex items-center gap-1.5">
                    {done ? (
                      <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0" />
                    ) : (
                      <Award className="h-4 w-4 text-amber-500 shrink-0" />
                    )}
                    <span>{m.title}</span>
                  </div>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[11px] font-extrabold ${
                      done ? "bg-emerald-200 text-emerald-900" : "bg-amber-100 text-amber-800"
                    }`}
                  >
                    +{m.xp} XP
                  </span>
                </div>
                <p className="mt-1 text-xs text-slate-600">{m.description}</p>
                {!done && (
                  <p className="mt-1.5 text-[11px] font-semibold text-indigo-600">
                    Hint: {m.hint}
                  </p>
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* 5-Question AI Literacy Pre/Post Quiz */}
      <div className="lg:col-span-7 rounded-3xl border-2 border-emerald-200 bg-white p-5 shadow-md">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
          <div>
            <h2 className="font-display text-lg font-bold text-slate-800 flex items-center gap-2">
              <ClipboardCheck className="h-5 w-5 text-emerald-600" /> Pre/Post AI Literacy Study Quiz
            </h2>
            <p className="text-xs text-slate-500">
              Record Pre-Play and Post-Play scores per anonymous student ID and export CSV/JSON for
              evaluation!
            </p>
          </div>
          {submitted && (
            <span className="rounded-full bg-emerald-100 border border-emerald-300 px-3 py-1 text-xs font-extrabold text-emerald-800">
              {phase.toUpperCase()} Score: {quizScore} / {QUIZ_QUESTIONS.length}
            </span>
          )}
        </div>

        {/* Study Metadata Bar */}
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-slate-200 bg-slate-50 p-3">
          <div className="flex flex-wrap items-center gap-2">
            <label className="text-xs font-extrabold text-slate-600">Student ID:</label>
            <input
              type="text"
              value={studentId}
              onChange={(e) => setStudentId(e.target.value)}
              className="w-20 rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs font-extrabold"
            />
            <div className="flex rounded-xl border border-slate-300 bg-white p-0.5">
              {(["pre", "post"] as const).map((p) => (
                <button
                  key={p}
                  type="button"
                  onClick={() => {
                    setPhase(p);
                    setAnswers({});
                    setOpenResponse("");
                    setSubmitted(false);
                  }}
                  className={`rounded-lg px-2.5 py-1 text-xs font-extrabold ${
                    phase === p ? "bg-indigo-600 text-white" : "text-slate-600 hover:bg-slate-100"
                  }`}
                >
                  {p === "pre" ? "Pre-Play" : "Post-Play"}
                </button>
              ))}
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-1.5">
            {preAvg !== null && postAvg !== null && (
              <span className="rounded-full bg-emerald-100 px-2.5 py-1 text-[11px] font-extrabold text-emerald-800">
                Avg Pre {preAvg} → Post {postAvg}
              </span>
            )}
            <button
              type="button"
              disabled={studyLog.length === 0}
              onClick={exportCsv}
              className="toy-btn flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs font-bold text-slate-700 hover:bg-slate-100 disabled:opacity-40"
            >
              <Download className="h-3.5 w-3.5" /> CSV ({studyLog.length})
            </button>
            <button
              type="button"
              disabled={studyLog.length === 0}
              onClick={exportJson}
              className="toy-btn flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs font-bold text-slate-700 hover:bg-slate-100 disabled:opacity-40"
            >
              <Download className="h-3.5 w-3.5" /> JSON
            </button>
            {studyLog.length > 0 && (
              <button
                type="button"
                onClick={() => {
                  setStudyLog([]);
                  window.localStorage.removeItem(STORAGE_KEY);
                }}
                title="Clear recorded study log"
                className="rounded-lg border border-rose-200 bg-rose-50 p-1 text-rose-600 hover:bg-rose-100"
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            )}
          </div>
        </div>

        <div className="space-y-4">
          {QUIZ_QUESTIONS.map((item, qIdx) => {
            const chosen = answers[qIdx];
            return (
              <div key={item.q} className="rounded-2xl border border-slate-200 bg-slate-50/70 p-3.5">
                <div className="text-sm font-extrabold text-slate-800 mb-2">
                  Q{qIdx + 1}. {item.q}
                </div>
                <div className="space-y-1.5">
                  {item.options.map((opt, oIdx) => {
                    const isSelected = chosen === oIdx;
                    let cls =
                      "bg-white border-slate-200 text-slate-700 hover:border-indigo-300";
                    if (submitted) {
                      if (oIdx === item.correct) {
                        cls = "bg-emerald-100 border-emerald-400 text-emerald-950 font-bold";
                      } else if (isSelected) {
                        cls = "bg-rose-100 border-rose-400 text-rose-900";
                      }
                    } else if (isSelected) {
                      cls = "bg-indigo-100 border-indigo-500 text-indigo-950 font-bold";
                    }
                    return (
                      <button
                        key={opt}
                        type="button"
                        disabled={submitted}
                        onClick={() => {
                          soundFx.pop(soundEnabled);
                          setAnswers((prev) => ({ ...prev, [qIdx]: oIdx }));
                        }}
                        className={`w-full text-left rounded-xl border-2 px-3 py-2 text-xs transition ${cls}`}
                      >
                        {opt}
                      </button>
                    );
                  })}
                </div>
                {submitted && (
                  <p className="mt-2 text-xs font-semibold text-slate-600 bg-white/80 rounded-lg px-2.5 py-1.5 border border-slate-200">
                    <Sparkles className="inline h-3.5 w-3.5 text-amber-500 mr-1" />
                    {item.explain}
                  </p>
                )}
              </div>
            );
          })}
          {/* Open-Ended Reflection Question (Pilot Study) */}
          <div className="rounded-2xl border border-indigo-200 bg-indigo-50/50 p-3.5">
            <label className="block text-sm font-extrabold text-slate-800 mb-1.5">
              Q6 (In your own words): How does the computer pick the next word?
            </label>
            <textarea
              rows={2}
              disabled={submitted}
              value={openResponse}
              onChange={(e) => setOpenResponse(e.target.value)}
              placeholder="Write 1–2 sentences in your own words (saved into CSV/JSON for the pilot study)..."
              className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-800 focus:border-indigo-500 focus:outline-none disabled:bg-slate-100"
            />
          </div>
        </div>

        <div className="mt-4 flex gap-3">
          {!submitted ? (
            <button
              type="button"
              disabled={Object.keys(answers).length < QUIZ_QUESTIONS.length}
              onClick={submitQuiz}
              className="toy-btn rounded-2xl bg-emerald-600 border-b-4 border-emerald-800 px-5 py-2.5 text-sm font-extrabold text-white hover:bg-emerald-500 disabled:opacity-50"
            >
              Check My Answers ({Object.keys(answers).length}/{QUIZ_QUESTIONS.length})
            </button>
          ) : (
            <button
              type="button"
              onClick={() => {
                setAnswers({});
                setOpenResponse("");
                setSubmitted(false);
              }}
              className="toy-btn rounded-2xl bg-slate-200 border-b-4 border-slate-400 px-5 py-2.5 text-sm font-extrabold text-slate-800"
            >
              Try Quiz Again
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
