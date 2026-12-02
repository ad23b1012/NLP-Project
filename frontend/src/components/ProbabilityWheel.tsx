"use client";

import React from "react";
import { WordCandidate, formatTokenLabel } from "@/lib/api";

const SLICE_COLORS = ["#4263EB", "#10B981", "#F59E0B", "#EC4899", "#8B5CF6", "#94A3B8"];

interface ProbabilityWheelProps {
  candidates: WordCandidate[];
  temperature: number;
  isSpinning: boolean;
  lastWinner: string | null;
  lastWinnerProbability: number | null;
  selectedBet: string | null;
  onSelectBet: (word: string) => void;
}

function polarToCartesian(cx: number, cy: number, radius: number, angleDeg: number) {
  const radians = ((angleDeg - 90) * Math.PI) / 180;
  return { x: cx + radius * Math.cos(radians), y: cy + radius * Math.sin(radians) };
}

function describeArc(cx: number, cy: number, radius: number, startAngle: number, endAngle: number) {
  const start = polarToCartesian(cx, cy, radius, endAngle);
  const end = polarToCartesian(cx, cy, radius, startAngle);
  const largeArc = endAngle - startAngle <= 180 ? "0" : "1";
  return `M ${cx} ${cy} L ${start.x} ${start.y} A ${radius} ${radius} 0 ${largeArc} 0 ${end.x} ${end.y} Z`;
}

/**
 * The Story Arena always commits candidate #1. Weighted sampling remains in
 * the dedicated Dice-vs-Brain lesson so the visible list can never disagree
 * with the generated story word.
 */
export function ProbabilityWheel({
  candidates,
  temperature,
  isSpinning,
  lastWinner,
  lastWinnerProbability,
  selectedBet,
  onSelectBet,
}: ProbabilityWheelProps) {
  const top5 = candidates.slice(0, 5);
  const sumTop = top5.reduce((sum, candidate) => sum + Math.max(0.1, candidate.probability), 0);
  const rest = Math.max(0, 100 - sumTop);
  const slices = top5.map((candidate, index) => ({
    label: formatTokenLabel(candidate.word),
    rawWord: candidate.word,
    weight: Math.max(0.5, candidate.probability),
    color: SLICE_COLORS[index % SLICE_COLORS.length],
  }));
  if (rest > 1.5 && temperature > 0.05) {
    slices.push({ label: "other", rawWord: "", weight: rest, color: SLICE_COLORS[5] });
  }

  const totalWeight = slices.reduce((sum, slice) => sum + slice.weight, 0) || 1;
  let cursor = 0;

  return (
    <div className="rounded-3xl border-2 border-indigo-100 bg-white p-4 shadow-md">
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="font-display text-base font-bold text-slate-800">Most-Likely Meter</h3>
          <p className="text-xs text-slate-500">
            {temperature <= 0.05
              ? "Robot Mode (0.0): the biggest slice is always selected."
              : "The #1 top word is always added. Sampling is demonstrated in the comparison lab."}
          </p>
        </div>
        {lastWinner && (
          <span className="rounded-full border border-emerald-300 bg-emerald-100 px-2.5 py-1 text-xs font-extrabold text-emerald-800 animate-pop-in">
            Added #1: &ldquo;{formatTokenLabel(lastWinner)}&rdquo;
            {lastWinnerProbability !== null ? ` (${lastWinnerProbability}%)` : ""}
          </span>
        )}
      </div>

      <div className="flex flex-col items-center gap-4 sm:flex-row">
        <div className="relative shrink-0">
          <div className="absolute -top-1 left-1/2 z-10 -translate-x-1/2">
            <div className="h-0 w-0 border-l-[8px] border-r-[8px] border-t-[14px] border-l-transparent border-r-transparent border-t-rose-500 drop-shadow" />
          </div>
          <svg
            width="164"
            height="164"
            viewBox="0 0 180 180"
            className={`transition-transform duration-500 ease-out ${isSpinning ? "rotate-[390deg]" : "rotate-0"}`}
          >
            {slices.map((slice, index) => {
              const span = (slice.weight / totalWeight) * 360;
              const start = cursor;
              const end = cursor + Math.min(359.9, span);
              cursor += span;
              const labelPosition = polarToCartesian(90, 90, 52, start + span / 2);
              return (
                <g key={`${slice.label}-${index}`}>
                  <path
                    d={describeArc(90, 90, 80, start, end)}
                    fill={slice.color}
                    stroke="#FFFFFF"
                    strokeWidth="2.5"
                    className={slice.rawWord ? "cursor-pointer hover:opacity-90" : ""}
                    onClick={() => slice.rawWord && onSelectBet(slice.rawWord)}
                  />
                  {span > 26 && (
                    <text
                      x={labelPosition.x}
                      y={labelPosition.y}
                      textAnchor="middle"
                      dominantBaseline="middle"
                      fill="#FFFFFF"
                      fontSize="10.5"
                      fontWeight="800"
                      className="pointer-events-none"
                    >
                      {slice.label.slice(0, 8)}
                    </text>
                  )}
                </g>
              );
            })}
            <circle cx="90" cy="90" r="16" fill="#FFFFFF" stroke="#1E293B" strokeWidth="3" />
            <circle cx="90" cy="90" r="5" fill="#1E293B" />
          </svg>
        </div>

        <div className="w-full flex-1 space-y-1.5">
          <div className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
            Pick a word to test your prediction
          </div>
          {top5.map((candidate, index) => {
            const isBet = selectedBet === candidate.word;
            return (
              <button
                key={candidate.word}
                type="button"
                onClick={() => onSelectBet(candidate.word)}
                className={`toy-btn flex w-full items-center justify-between rounded-xl border px-3 py-1.5 text-xs font-bold ${
                  isBet
                    ? "border-amber-400 bg-amber-100 text-amber-950"
                    : "border-slate-200 bg-slate-50 text-slate-700 hover:bg-indigo-50"
                }`}
              >
                <span className="flex items-center gap-2">
                  <span
                    className="inline-block h-2.5 w-2.5 rounded-full"
                    style={{ backgroundColor: SLICE_COLORS[index % SLICE_COLORS.length] }}
                  />
                  <span>{formatTokenLabel(candidate.word)}</span>
                  {index === 0 && (
                    <span className="rounded bg-emerald-200 px-1.5 text-[10px] font-extrabold text-emerald-950">
                      WILL ADD
                    </span>
                  )}
                  {isBet && (
                    <span className="rounded bg-amber-400/60 px-1.5 text-[10px] font-extrabold">YOUR BET</span>
                  )}
                </span>
                <span className="font-extrabold text-slate-900">{candidate.probability}%</span>
              </button>
            );
          })}
        </div>
      </div>
    </div>
  );
}
