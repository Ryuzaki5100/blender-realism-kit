#!/usr/bin/env bash
# round 3: strict (same inputs as r1/r2) vs r2, --repeats 5; plus scaled vs r2 scaled
cd /private/tmp/claude-501/s/905589569560/scratchpad/kit-space
E=projects/noclip-protocol/elements/l0-escalator-atrium/work; R=$E/refs/batch_2026-12-15_commons; O=/private/tmp/claude-501/s/905589569560/scratchpad/critic1; D=round3c
run(){ s=$1; shift; a=(); for i in "$@"; do a+=(--ref "$R/ref_$i.jpg"); done
  p=(); [ -f "$O/r2-compare-$s.json" ] && p=(--previous "$O/r2-compare-$s.json")
  bin/rk compare --candidate "$E/renders/$D/$s.png" "${a[@]}" --advisory lab_mean --repeats 5 "${p[@]}" --out "$O/r3-compare-$s.json" > "$O/r3-log-$s.txt" 2>&1; echo "$s a rc=$?"
  q=(); [ -f "$O/r2-scaled-$s.json" ] && q=(--previous "$O/r2-scaled-$s.json")
  bin/rk compare --candidate "$E/renders/$D/$s.png" --cand-index "$E/renders/$D/render-index.json" --shot $s "${a[@]}" --ref-mpp 0.004 --advisory lab_mean --repeats 5 "${q[@]}" --out "$O/r3-scaled-$s.json" > "$O/r3-slog-$s.txt" 2>&1; echo "$s b rc=$?"; }
run eye_hall 07 38 36 49 57 21 &
run slot_up 11 10 12 20 21 &
run riding 10 11 12 46 36 &
wait
run crossing 07 21 20 45 36 38 &
run overlook 23 44 57 38 29 &
run top_landing 07 49 57 36 38 &
wait
run balcony_back 46 23 45 29 44 &
run pair 20 21 15 23 44 &
run column 57 19 49 36 07 &
wait
run under_long 21 20 11 10 &
run under_mid 21 20 07 38 &
run under_down 21 20 15 07 &
wait
