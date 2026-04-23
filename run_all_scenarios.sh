#!/bin/bash
# ================================================================
# run_all_scenarios.sh — Chay ca 3 kich ban lien tiep, tong hop ket qua
# ================================================================
echo "================================================================"
echo "  CHAY TAT CA KICH BAN: 20 / 30 / 40 xe                        "
echo "================================================================"

LOG_DIR="results"
mkdir -p "$LOG_DIR"

for YAML in scenarios/scenario_20.yaml scenarios/scenario_30.yaml scenarios/scenario_40.yaml; do
    NAME=$(basename "$YAML" .yaml)
    LOG="$LOG_DIR/${NAME}.log"
    echo -e "\n>>> Chay $NAME ..."
    bash run_scenario.sh "$YAML" 2>&1 | tee "$LOG"
done

echo -e "\n================================================================"
echo "  TONG HOP KET QUA (Throughput & Packet Loss)                   "
echo "================================================================"
printf "%-15s %-20s %-20s\n" "KICH BAN" "THROUGHPUT(Kbps)" "PACKET LOSS(%)"
echo "----------------------------------------------------------------"
for LOG in "$LOG_DIR"/*.log; do
    NAME=$(basename "$LOG" .log)
    TP=$(grep "Throughput" "$LOG" | tail -1 | awk '{print $3}')
    PL=$(grep "Packet Loss" "$LOG" | tail -1 | awk '{print $4}')
    printf "%-15s %-20s %-20s\n" "$NAME" "${TP:-N/A}" "${PL:-N/A}"
done