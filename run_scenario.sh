#!/bin/bash
# ================================================================
# run_scenario.sh — Chay 1 kich ban VANET
# Usage: bash run_scenario.sh scenarios/scenario_20.yaml [--gui]
#
# Cau truc thu muc can co:
#   ~/vanet_project/
#   ├── load_scenario.py
#   ├── run_scenario.sh
#   ├── scenarios/scenario_20.yaml  (30, 40)
#   ├── mobility/sumo2ns3_vn.py
#   └── sumo/
#       ├── osm.sumocfg
#       ├── osm.net.xml  (hoac osm_net.xml)
#       ├── generate_trips_vn.py
#       └── ...
# ================================================================
SCENARIO="$1"
if [ -z "$SCENARIO" ] || [ ! -f "$SCENARIO" ]; then
    echo "Usage: bash run_scenario.sh <kich_ban.yaml> [--gui]"
    echo "Co san:"
    ls scenarios/*.yaml 2>/dev/null | sed 's/^/  /'
    exit 1
fi

# ── Tìm NS-3 ────────────────────────────────────────────────────
NS3_DIR=$(ls -d ~/ns-allinone-3.*/ns-3.* 2>/dev/null | head -n 1)
[ -z "$NS3_DIR" ] && { echo "[LOI] Khong tim thay ns-3."; exit 1; }

# ── Đọc tham số từ YAML ──────────────────────────────────────────
NUM_VEH=$(grep "num_vehicles" "$SCENARIO" | head -1 | awk '{print $2}')
SIM_TIME=$(grep "sim_time"    "$SCENARIO" | head -1 | awk '{print $2}')

echo "======================================================"
echo "  KICH BAN : $SCENARIO"
echo "  So xe    : $NUM_VEH | SimTime: ${SIM_TIME}s"
echo "======================================================"

# ── Đổi tên file gạch dưới → dấu chấm trong sumo/ nếu cần ───────
for pair in "osm_net.xml:osm.net.xml" "osm_nod.xml:osm.nod.xml" \
            "osm_edg.xml:osm.edg.xml" "osm_poly.xml:osm.poly.xml" \
            "osm_view.xml:osm.view.xml"; do
    SRC="sumo/${pair%%:*}"; DST="sumo/${pair##*:}"
    [ -f "$SRC" ] && [ ! -f "$DST" ] && cp "$SRC" "$DST" && echo "[INFO] $SRC -> $DST"
done

# ── 1. Sinh trips + TCL + CC từ YAML ────────────────────────────
echo -e "\n[1/4] Sinh file tu kich ban..."
python3 load_scenario.py "$SCENARIO" \
    --trips sumo/osm.passenger.trips.xml \
    --tcl   vanetmobility.tcl \
    --ns3   vanet-highway-vn.cc || exit 1

# ── 2. Chạy SUMO (trips đã nằm trong sumo/) ──────────────────────
echo -e "\n[2/4] Chay SUMO..."
cd sumo
if [ "$2" == "--gui" ]; then
    sumo-gui -c osm.sumocfg
else
    sumo -c osm.sumocfg
fi
SUMO_OK=$?
cd ..

if [ $SUMO_OK -ne 0 ]; then
    echo "[WARN] SUMO that bai hoac khong co SUMO. Dung TCL sample da sinh o buoc 1."
fi

# ── 3. Nếu có FCD từ SUMO thì convert lại TCL ────────────────────
# osm.sumocfg ghi fcd-output="../sumo_fcd.xml" (thu muc cha cua sumo/)
echo -e "\n[3/4] Kiem tra FCD output..."
FCD_PATH="sumo_fcd.xml"
if [ -f "$FCD_PATH" ] && [ -s "$FCD_PATH" ]; then
    echo "[INFO] Co FCD thuc te, chuyen doi sang TCL ($NUM_VEH node)..."
    python3 mobility/sumo2ns3_vn.py \
        --fcd     "$FCD_PATH" \
        --out     vanetmobility.tcl \
        --simtime "$SIM_TIME" \
        --numnodes "$NUM_VEH"
else
    echo "[INFO] Khong co FCD, giu TCL sample ($NUM_VEH node) da sinh o buoc 1."
fi

# ── 4. Chạy NS-3 ─────────────────────────────────────────────────
echo -e "\n[4/4] Chay NS-3 ($NUM_VEH node, ${SIM_TIME}s)..."
cp vanetmobility.tcl   "$NS3_DIR/"
cp vanet-highway-vn.cc "$NS3_DIR/scratch/"

cd "$NS3_DIR"
./waf build 2>&1 | tail -3
./waf --run "vanet-highway-vn --numNodes=$NUM_VEH --simTime=$SIM_TIME"

echo -e "\n[HOAN THANH] $SCENARIO"