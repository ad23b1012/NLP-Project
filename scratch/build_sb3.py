"""Generate a valid Scratch 3.0 / TurboWarp starter project: scratch/StoryCouncil.sb3.

Creates:
  - A bright Storybook Classroom backdrop
  - 5 Student Sprites ('Head 1' .. 'Head 5') with Awake & Sleeping (Zzz) SVG costumes
  - Pre-configured Stage variables (story, temperature, mode, repetition_penalty, score, winner_word)
  - Built-in click-to-nap scripts on every Student sprite

Run:
    python -m scratch.build_sb3
"""

from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path
from typing import Dict, Tuple

STAGE_SVG = """<svg xmlns="http://www.w3.org/2000/svg" width="480" height="360" viewBox="0 0 480 360">
  <defs>
    <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#EEF4FF"/>
      <stop offset="100%" stop-color="#DCE8FF"/>
    </linearGradient>
  </defs>
  <rect width="480" height="360" fill="url(#sky)"/>
  <rect x="24" y="18" width="432" height="122" rx="16" fill="#FFFDF4" stroke="#FFD43B" stroke-width="3"/>
  <text x="240" y="42" text-anchor="middle" font-family="sans-serif" font-size="16" font-weight="bold" fill="#2B3A67">
    The 5-Head Story Council
  </text>
  <rect x="0" y="295" width="480" height="65" fill="#C7D9FF"/>
</svg>"""


def make_head_svg(head_num: int, label: str, color: str, sleeping: bool) -> str:
    eyes = (
        '<path d="M26 36 Q32 41 38 36" stroke="#1E2440" stroke-width="3" fill="none"/>'
        '<path d="M52 36 Q58 41 64 36" stroke="#1E2440" stroke-width="3" fill="none"/>'
        '<text x="64" y="20" font-family="sans-serif" font-size="13" font-weight="bold" fill="#4C6EF5">Zzz</text>'
        if sleeping
        else '<circle cx="32" cy="36" r="5" fill="#1E2440"/><circle cx="58" cy="36" r="5" fill="#1E2440"/>'
        '<circle cx="34" cy="34" r="1.5" fill="#FFFFFF"/><circle cx="60" cy="34" r="1.5" fill="#FFFFFF"/>'
    )
    mouth = (
        '<ellipse cx="45" cy="52" rx="5" ry="3" fill="#1E2440"/>'
        if sleeping
        else '<path d="M33 50 Q45 60 57 50" stroke="#1E2440" stroke-width="3" fill="none" stroke-linecap="round"/>'
    )
    opacity = "0.65" if sleeping else "1"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="90" height="100" viewBox="0 0 90 100">
  <g opacity="{opacity}">
    <rect x="12" y="12" width="66" height="62" rx="22" fill="{color}" stroke="#1E2440" stroke-width="3"/>
    {eyes}
    {mouth}
    <rect x="10" y="76" width="70" height="20" rx="10" fill="#1E2440"/>
    <text x="45" y="90" text-anchor="middle" font-family="sans-serif" font-size="11" font-weight="bold" fill="#FFFFFF">
      H{head_num}: {label}
    </text>
  </g>
</svg>"""


def md5_asset(svg_text: str) -> Tuple[str, bytes]:
    raw = svg_text.encode("utf-8")
    digest = hashlib.md5(raw).hexdigest()
    return digest, raw


def make_costume_entry(name: str, digest: str, cx: int, cy: int) -> dict:
    return {
        "name": name,
        "bitmapResolution": 1,
        "dataFormat": "svg",
        "assetId": digest,
        "md5ext": f"{digest}.svg",
        "rotationCenterX": cx,
        "rotationCenterY": cy,
    }


def make_sprite_target(
    head_num: int,
    role_short: str,
    color: str,
    x_pos: int,
    layer_order: int,
    assets: Dict[str, bytes],
) -> dict:
    awake_svg = make_head_svg(head_num, role_short, color, sleeping=False)
    sleep_svg = make_head_svg(head_num, role_short, color, sleeping=True)
    awake_md5, awake_bytes = md5_asset(awake_svg)
    sleep_md5, sleep_bytes = md5_asset(sleep_svg)
    assets[f"{awake_md5}.svg"] = awake_bytes
    assets[f"{sleep_md5}.svg"] = sleep_bytes

    sprite_name = f"Head {head_num} ({role_short})"
    sleep_var_id = f"var_sleep_h{head_num}"

    # Clicking the character sprite toggles its Awake / Sleeping costume and local variable.
    blocks = {
        f"flag_h{head_num}": {
            "opcode": "event_whenflagclicked",
            "next": f"init_costume_h{head_num}",
            "parent": None,
            "inputs": {},
            "fields": {},
            "shadow": False,
            "topLevel": True,
            "x": 60,
            "y": 60,
        },
        f"init_costume_h{head_num}": {
            "opcode": "looks_switchcostumeto",
            "next": f"init_var_h{head_num}",
            "parent": f"flag_h{head_num}",
            "inputs": {"COSTUME": [1, f"costume_menu_awake_h{head_num}"]},
            "fields": {},
            "shadow": False,
            "topLevel": False,
        },
        f"costume_menu_awake_h{head_num}": {
            "opcode": "looks_costume",
            "next": None,
            "parent": f"init_costume_h{head_num}",
            "inputs": {},
            "fields": {"COSTUME": ["awake", None]},
            "shadow": True,
            "topLevel": False,
        },
        f"init_var_h{head_num}": {
            "opcode": "data_setvariableto",
            "next": None,
            "parent": f"init_costume_h{head_num}",
            "inputs": {"VALUE": [1, [10, "no"]]},
            "fields": {"VARIABLE": ["sleeping", sleep_var_id]},
            "shadow": False,
            "topLevel": False,
        },
        f"click_h{head_num}": {
            "opcode": "event_whenthisspriteclicked",
            "next": f"next_costume_h{head_num}",
            "parent": None,
            "inputs": {},
            "fields": {},
            "shadow": False,
            "topLevel": True,
            "x": 60,
            "y": 260,
        },
        f"next_costume_h{head_num}": {
            "opcode": "looks_nextcostume",
            "next": f"say_nap_h{head_num}",
            "parent": f"click_h{head_num}",
            "inputs": {},
            "fields": {},
            "shadow": False,
            "topLevel": False,
        },
        f"say_nap_h{head_num}": {
            "opcode": "looks_sayforsecs",
            "next": None,
            "parent": f"next_costume_h{head_num}",
            "inputs": {
                "MESSAGE": [1, [10, "Nap Time toggled!"]],
                "SECS": [1, [4, "1"]],
            },
            "fields": {},
            "shadow": False,
            "topLevel": False,
        },
    }

    return {
        "isStage": False,
        "name": sprite_name,
        "variables": {sleep_var_id: ["sleeping", "no"]},
        "lists": {},
        "broadcasts": {},
        "blocks": blocks,
        "comments": {},
        "currentCostume": 0,
        "costumes": [
            make_costume_entry("awake", awake_md5, 45, 50),
            make_costume_entry("sleeping", sleep_md5, 45, 50),
        ],
        "sounds": [],
        "volume": 100,
        "layerOrder": layer_order,
        "visible": True,
        "x": x_pos,
        "y": -75,
        "size": 100,
        "direction": 90,
        "draggable": False,
        "rotationStyle": "left-right",
    }


def build_sb3(out_path: Path) -> Path:
    assets: Dict[str, bytes] = {}
    stage_md5, stage_bytes = md5_asset(STAGE_SVG)
    assets[f"{stage_md5}.svg"] = stage_bytes

    stage_target = {
        "isStage": True,
        "name": "Stage",
        "variables": {
            "var_story": ["story", "Once upon a time, a little dog"],
            "var_temp": ["temperature", 0.8],
            "var_mode": ["mode", "transformer"],
            "var_rep": ["repetition_penalty", 1.2],
            "var_winner": ["winner_word", ""],
            "var_score": ["score", 0],
            "var_friends": ["word_friends", ""],
        },
        "lists": {},
        "broadcasts": {"bc_ask": "ask_council"},
        "blocks": {
            "stage_flag": {
                "opcode": "event_whenflagclicked",
                "next": "stage_reset_story",
                "parent": None,
                "inputs": {},
                "fields": {},
                "shadow": False,
                "topLevel": True,
                "x": 60,
                "y": 60,
            },
            "stage_reset_story": {
                "opcode": "data_setvariableto",
                "next": None,
                "parent": "stage_flag",
                "inputs": {"VALUE": [1, [10, "Once upon a time, a little dog"]]},
                "fields": {"VARIABLE": ["story", "var_story"]},
                "shadow": False,
                "topLevel": False,
            },
        },
        "comments": {},
        "currentCostume": 0,
        "costumes": [make_costume_entry("storybook_stage", stage_md5, 240, 180)],
        "sounds": [],
        "volume": 100,
        "layerOrder": 0,
        "tempo": 60,
        "videoTransparency": 50,
        "videoState": "on",
        "textToSpeechLanguage": None,
    }

    head_specs = [
        (1, "Who", "#74C0FC", -180),
        (2, "Action", "#63E6BE", -90),
        (3, "Link", "#FFD43B", 0),
        (4, "Scene", "#FFA8A8", 90),
        (5, "Story", "#B197FC", 180),
    ]

    targets = [stage_target]
    for idx, (h_num, role, color, x_pos) in enumerate(head_specs, start=1):
        targets.append(make_sprite_target(h_num, role, color, x_pos, idx, assets))

    project_json = {
        "targets": targets,
        "monitors": [
            {
                "id": "var_story",
                "mode": "large",
                "opcode": "data_variable",
                "params": {"VARIABLE": "story"},
                "spriteName": None,
                "value": "Once upon a time, a little dog",
                "width": 410,
                "height": 84,
                "x": 35,
                "y": 54,
                "visible": True,
            },
            {
                "id": "var_temp",
                "mode": "slider",
                "opcode": "data_variable",
                "params": {"VARIABLE": "temperature"},
                "spriteName": None,
                "value": 0.8,
                "x": 16,
                "y": 310,
                "visible": True,
                "sliderMin": 0,
                "sliderMax": 1.5,
                "isDiscrete": False,
            },
        ],
        "extensions": [],
        "meta": {"semver": "3.0.0", "vm": "0.2.0", "agent": "StoryCouncilBuilder"},
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("project.json", json.dumps(project_json, indent=2))
        for filename, content in assets.items():
            zf.writestr(filename, content)

    return out_path


def main() -> None:
    out = build_sb3(Path("scratch/StoryCouncil.sb3"))
    print(f"Generated starter Scratch/TurboWarp project -> {out}")


if __name__ == "__main__":
    main()
