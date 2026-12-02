"use client";

import React, { useEffect, useState } from "react";
import { Compass, Sparkles, RefreshCw, HelpCircle, CheckCircle2, XCircle } from "lucide-react";
import confetti from "canvas-confetti";
import {
  FriendPoint,
  OddOneOutResponse,
  fetchNeighbors,
  fetchOddOneOut,
} from "@/lib/api";
import { soundFx } from "@/lib/sound";

const QUICK_WORDS = ["dog", "happy", "forest", "apple", "ran", "princess", "house", "sun"];

interface WordGalaxyProps {
  soundEnabled: boolean;
  onAwardXp: (xp: number, badgeId?: string) => void;
}

export function WordGalaxy({ soundEnabled, onAwardXp }: WordGalaxyProps) {
  const [queryWord, setQueryWord] = useState("dog");
  const [source, setSource] = useState("");
  const [friends, setFriends] = useState<FriendPoint[]>([]);
  const [loading, setLoading] = useState(false);

  const [puzzle, setPuzzle] = useState<OddOneOutResponse | null>(null);
  const [pickedWord, setPickedWord] = useState<string | null>(null);
  const [impostorStreak, setImpostorStreak] = useState(0);

  async function loadNeighbors(word: string) {
    const clean = word.trim().toLowerCase();
    if (!clean) return;
    setLoading(true);
    try {
      const res = await fetchNeighbors(clean, 7);
      setQueryWord(res.word);
      setFriends(res.friends);
      setSource(res.source);
      onAwardXp(5, "galaxy_explorer");
    } catch {
      setFriends([]);
    } finally {
      setLoading(false);
    }
  }

  async function loadPuzzle() {
    setPickedWord(null);
    try {
      const p = await fetchOddOneOut();
      setPuzzle(p);
    } catch {
      setPuzzle(null);
    }
  }

  useEffect(() => {
    loadNeighbors("dog");
    loadPuzzle();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function handleGuessImpostor(word: string) {
    if (!puzzle || pickedWord !== null) return;
    setPickedWord(word);
    if (word === puzzle.outlier) {
      soundFx.win(soundEnabled);
      setImpostorStreak((s) => s + 1);
      onAwardXp(25, "impostor_hunter");
      confetti({ particleCount: 55, spread: 60, origin: { y: 0.7 } });
    } else {
      soundFx.miss(soundEnabled);
      setImpostorStreak(0);
    }
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
      {/* Left: 2D Word Neighbourhood Constellation */}
      <div className="lg:col-span-7 rounded-3xl border-2 border-indigo-200 bg-white p-5 shadow-md">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
          <div>
            <h2 className="font-display text-lg font-bold text-slate-800 flex items-center gap-2">
              <Compass className="h-5 w-5 text-indigo-600" /> Word Neighbourhood Galaxy
            </h2>
            <p className="text-xs text-slate-500">
              Your AI learned coordinates for every word! Words used in similar stories sit close
              together.
            </p>
          </div>
          {source && (
            <span className="rounded-full bg-indigo-50 border border-indigo-200 px-2.5 py-0.5 text-[11px] font-bold text-indigo-700">
              {source}
            </span>
          )}
        </div>

        <div className="flex gap-2 mb-3">
          <input
            type="text"
            value={queryWord}
            onChange={(e) => setQueryWord(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && loadNeighbors(queryWord)}
            placeholder="Try dog, happy, forest, apple..."
            className="flex-1 rounded-xl border-2 border-slate-200 px-3 py-2 text-sm font-bold focus:border-indigo-500 focus:outline-none"
          />
          <button
            type="button"
            onClick={() => {
              soundFx.pop(soundEnabled);
              loadNeighbors(queryWord);
            }}
            className="toy-btn rounded-xl bg-indigo-600 border-b-4 border-indigo-800 px-4 py-2 text-sm font-extrabold text-white hover:bg-indigo-500"
          >
            {loading ? "Scanning..." : "Explore"}
          </button>
        </div>

        <div className="flex flex-wrap gap-1.5 mb-3">
          {QUICK_WORDS.map((w) => (
            <button
              key={w}
              type="button"
              onClick={() => {
                soundFx.pop(soundEnabled);
                loadNeighbors(w);
              }}
              className={`toy-btn rounded-full px-3 py-1 text-xs font-extrabold border ${
                queryWord === w
                  ? "bg-amber-300 border-amber-500 text-amber-950"
                  : "bg-slate-100 border-slate-200 text-slate-700 hover:bg-indigo-50"
              }`}
            >
              {w}
            </button>
          ))}
        </div>

        {/* Space Constellation SVG */}
        <svg
          viewBox="-185 -125 370 250"
          className="w-full h-72 rounded-2xl bg-gradient-to-br from-slate-900 via-indigo-950 to-slate-900 border-2 border-indigo-900 shadow-inner"
        >
          {/* Orbit rings */}
          <circle cx="0" cy="0" r="45" fill="none" stroke="#334155" strokeDasharray="3,4" />
          <circle cx="0" cy="0" r="90" fill="none" stroke="#334155" strokeDasharray="3,4" />
          <circle cx="0" cy="0" r="135" fill="none" stroke="#1E293B" strokeDasharray="3,4" />

          {/* Links */}
          {friends.map((f) => {
            const x = (f.x ?? 0) * 1.05;
            const y = (f.y ?? 0) * 0.72;
            return (
              <line
                key={`line-${f.word}`}
                x1="0"
                y1="0"
                x2={x}
                y2={y}
                stroke="#6366F1"
                strokeOpacity="0.6"
                strokeWidth="2"
              />
            );
          })}

          {/* Center Star */}
          <circle cx="0" cy="0" r="11" fill="#F59E0B" stroke="#FEF3C7" strokeWidth="3" />
          <text
            x="0"
            y="-16"
            textAnchor="middle"
            fill="#FDE68A"
            fontSize="13"
            fontWeight="900"
          >
            {queryWord}
          </text>

          {/* Neighbor Planets */}
          {friends.map((f) => {
            const x = (f.x ?? 0) * 1.05;
            const y = (f.y ?? 0) * 0.72;
            return (
              <g
                key={f.word}
                className="cursor-pointer group"
                onClick={() => {
                  soundFx.pop(soundEnabled);
                  loadNeighbors(f.word);
                }}
              >
                <circle
                  cx={x}
                  cy={y}
                  r="7.5"
                  fill="#38BDF8"
                  stroke="#E0F2FE"
                  strokeWidth="2"
                />
                <text
                  x={x}
                  y={y - 11}
                  textAnchor="middle"
                  fill="#FFFFFF"
                  fontSize="11"
                  fontWeight="800"
                >
                  {f.word} ({f.similarity}%)
                </text>
              </g>
            );
          })}
        </svg>

        {friends.length === 0 && !loading && (
          <p className="mt-2 text-xs font-bold text-rose-600">
            That word wasn&apos;t in the 4,096-word story vocabulary—try one of the quick buttons above!
          </p>
        )}
      </div>

      {/* Right: Word Impostor Mini-Game */}
      <div className="lg:col-span-5 rounded-3xl border-2 border-amber-200 bg-gradient-to-b from-amber-50/70 to-white p-5 shadow-md flex flex-col justify-between">
        <div>
          <div className="flex items-center justify-between gap-2 mb-3">
            <h2 className="font-display text-lg font-bold text-slate-800 flex items-center gap-2">
              <HelpCircle className="h-5 w-5 text-amber-600" /> Spot the Word Impostor!
            </h2>
            <span className="rounded-full bg-amber-200 px-3 py-0.5 text-xs font-extrabold text-amber-900">
              Streak: {impostorStreak}
            </span>
          </div>

          <p className="text-sm text-slate-600 mb-4">
            Three of these words live in the same neighborhood inside the AI&apos;s brain. One word
            lives far away! Can you spot the impostor?
          </p>

          {puzzle ? (
            <div className="grid grid-cols-2 gap-3">
              {puzzle.words.map((w) => {
                const isPicked = pickedWord === w;
                const isOutlier = w === puzzle.outlier;
                let btnStyle =
                  "bg-white border-slate-200 border-b-4 text-slate-800 hover:border-indigo-400 hover:bg-indigo-50";
                if (pickedWord !== null) {
                  if (isOutlier) {
                    btnStyle = "bg-emerald-100 border-emerald-500 border-b-4 text-emerald-950";
                  } else if (isPicked) {
                    btnStyle = "bg-rose-100 border-rose-400 border-b-4 text-rose-900";
                  } else {
                    btnStyle = "bg-slate-50 border-slate-200 text-slate-400 opacity-75";
                  }
                }
                return (
                  <button
                    key={w}
                    type="button"
                    disabled={pickedWord !== null}
                    onClick={() => handleGuessImpostor(w)}
                    className={`toy-btn rounded-2xl border-2 py-5 px-3 font-display text-lg font-bold flex items-center justify-center gap-2 ${btnStyle}`}
                  >
                    <span>{w}</span>
                    {pickedWord !== null && isOutlier && (
                      <CheckCircle2 className="h-5 w-5 text-emerald-600" />
                    )}
                    {pickedWord !== null && isPicked && !isOutlier && (
                      <XCircle className="h-5 w-5 text-rose-600" />
                    )}
                  </button>
                );
              })}
            </div>
          ) : (
            <div className="rounded-2xl bg-slate-100 p-6 text-center text-sm text-slate-500">
              Connect the Python backend to play Word Impostor!
            </div>
          )}

          {pickedWord !== null && puzzle && (
            <div
              className={`mt-4 rounded-2xl p-3.5 text-sm font-bold border animate-pop-in ${
                pickedWord === puzzle.outlier
                  ? "bg-emerald-50 border-emerald-200 text-emerald-900"
                  : "bg-rose-50 border-rose-200 text-rose-900"
              }`}
            >
              {pickedWord === puzzle.outlier ? (
                <span>
                  <Sparkles className="inline h-4 w-4 mr-1" />
                  Spot on! <b>&ldquo;{puzzle.outlier}&rdquo;</b> was far from the neighborhood of{" "}
                  <b>{puzzle.cluster.join(", ")}</b> (+25 XP!)
                </span>
              ) : (
                <span>
                  Nice try! The impostor was <b>&ldquo;{puzzle.outlier}&rdquo;</b>—the other three (
                  <b>{puzzle.cluster.join(", ")}</b>) sit close together in embedding space!
                </span>
              )}
            </div>
          )}
        </div>

        <button
          type="button"
          onClick={() => {
            soundFx.pop(soundEnabled);
            loadPuzzle();
          }}
          className="toy-btn mt-5 w-full flex items-center justify-center gap-2 rounded-2xl bg-amber-500 border-b-4 border-amber-700 py-3 text-sm font-extrabold text-white hover:bg-amber-400"
        >
          <RefreshCw className="h-4 w-4" /> Next Impostor Puzzle
        </button>
      </div>
    </div>
  );
}
