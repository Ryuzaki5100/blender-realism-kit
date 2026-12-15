#!/usr/bin/env bash
E=projects/noclip-protocol/elements/l0-escalator-atrium/work; R=$E/refs/batch_2026-12-15_commons; O=/private/tmp/claude-501/s/905589569560/scratchpad/critic1
run(){ s=$1; shift; a=(); for i in "$@"; do a+=(--ref "$R/ref_$i.jpg"); done; bin/rk compare --candidate "$E/renders/round1/$s.png" "${a[@]}" --out "$O/compare-$s.json" > "$O/log-$s.txt" 2>&1; echo "$s rc=$?"; }
run eye_hall 07 38 36 49 57 21 &
run slot_up 11 10 12 20 21 &
run riding 10 11 12 46 36 &
run crossing 07 21 20 45 36 38 &
wait
run overlook 23 44 57 38 29 &
run top_landing 07 49 57 36 38 &
run balcony_back 46 23 45 29 44 &
wait
