#!/usr/bin/env bash
# round 2: (a) same inputs as round 1 + --previous (gate), (b) scale-matched variant (ref mpp assumed 0.004)
cd /private/tmp/claude-501/s/905589569560/scratchpad/kit-space
E=projects/noclip-protocol/elements/l0-escalator-atrium/work; R=$E/refs/batch_2026-12-15_commons; O=/private/tmp/claude-501/s/905589569560/scratchpad/critic1; N=${ROUND:-2}
run(){ s=$1; shift; a=(); for i in "$@"; do a+=(--ref "$R/ref_$i.jpg"); done
  bin/rk compare --candidate "$E/renders/round$N/$s.png" "${a[@]}" --advisory lab_mean --previous "$O/compare-$s.json" --out "$O/r$N-compare-$s.json" > "$O/r$N-log-$s.txt" 2>&1; echo "$s a rc=$?"
  bin/rk compare --candidate "$E/renders/round$N/$s.png" --cand-index "$E/renders/round$N/render-index.json" --shot $s "${a[@]}" --ref-mpp 0.004 --advisory lab_mean --out "$O/r$N-scaled-$s.json" > "$O/r$N-slog-$s.txt" 2>&1; echo "$s b rc=$?"; }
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
