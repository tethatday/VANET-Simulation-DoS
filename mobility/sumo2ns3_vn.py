#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import xml.etree.ElementTree as ET
import argparse, os, random
from collections import defaultdict

ROAD_LEN = 2000.0   # m
LANE1_Y  =  2.875   # lan A->B
LANE2_Y  = -2.875   # lan B->A
Y_OFFSET = 100.0    # offset hien thi NetAnim

def vid_to_node(vid: str, vehicle_map: dict) -> int:
    return vehicle_map.get(vid, -1)

def convert(fcd_file: str, out_file: str, num_nodes: int, vehicle_map: dict):
    print("Converting {} -> {}".format(fcd_file, out_file))
    tree = ET.parse(fcd_file)
    root = tree.getroot()

    init_pos  = {}
    waypoints = defaultdict(list)

    for ts in root.findall("timestep"):
        t = float(ts.get("time", 0))
        for v in ts.findall("vehicle"):
            nid = vid_to_node(v.get("id", ""), vehicle_map)
            if nid < 0:
                continue
            x = float(v.get("x", 0))
            y = float(v.get("y", 0)) + Y_OFFSET
            s = float(v.get("speed", 0))
            waypoints[nid].append((t, x, y, s))
            if nid not in init_pos:
                init_pos[nid] = (x, y)

    _write_tcl(out_file, init_pos, waypoints, num_nodes)

def sample(out_file: str, sim_time: float, num_nodes: int,
           speeds_atob: list, speeds_btoa: list):
    """
    Sinh mobility mau cho num_nodes node.
    speeds_atob: list toc do (m/s) cho moi node AtoB (nua dau)
    speeds_btoa: list toc do (m/s) cho moi node BtoA (nua sau)
    """
    print("Generating sample mobility -> {} ({} nodes)".format(out_file, num_nodes))
    n_atob = len(speeds_atob)
    n_btoa = len(speeds_btoa)
    assert n_atob + n_btoa == num_nodes, \
        "n_atob({}) + n_btoa({}) != num_nodes({})".format(n_atob, n_btoa, num_nodes)

    init_pos  = {}
    waypoints = defaultdict(list)
    dt = 0.5

    # Node 0..(n_atob-1): lan AtoB
    for i, speed in enumerate(speeds_atob):
        nid = i
        x0 = -(i * 50.0)          # xuat phat truoc diem A, rai deu
        x_end = ROAD_LEN
        y = LANE1_Y + Y_OFFSET
        init_pos[nid] = (x0, y)
        x, t = x0, 0.0
        while t <= sim_time:
            waypoints[nid].append((t, x, y, speed))
            x = min(x + speed * dt, x_end)
            if x >= x_end:
                waypoints[nid].append((t + dt, x_end, y, 0.0))
                break
            t += dt

    # Node n_atob..(num_nodes-1): lan BtoA
    for i, speed in enumerate(speeds_btoa):
        nid = n_atob + i
        x0 = ROAD_LEN + (i * 50.0)  # xuat phat sau diem B, rai deu
        x_end = 0.0
        y = LANE2_Y + Y_OFFSET
        init_pos[nid] = (x0, y)
        x, t = x0, 0.0
        while t <= sim_time:
            waypoints[nid].append((t, x, y, speed))
            x = max(x - speed * dt, x_end)
            if x <= x_end:
                waypoints[nid].append((t + dt, x_end, y, 0.0))
                break
            t += dt

    _write_tcl(out_file, init_pos, waypoints, num_nodes)

def _write_tcl(out_file, init_pos, waypoints, num_nodes):
    with open(out_file, "w") as f:
        f.write("# NS-3 Ns2MobilityHelper TCL\n\n")
        f.write("# --- Initial positions ---\n")
        for nid in range(num_nodes):
            x, y = init_pos.get(nid, (0.0, Y_OFFSET))
            f.write("$node_({}) set X_ {:.4f}\n".format(nid, x))
            f.write("$node_({}) set Y_ {:.4f}\n".format(nid, y))
            f.write("$node_({}) set Z_ 0.0000\n".format(nid))
        f.write("\n# --- Waypoints ---\n")
        for nid in sorted(waypoints.keys()):
            for (t, x, y, speed) in waypoints[nid]:
                f.write('$ns_ at {:.2f} "$node_({}) setdest {:.4f} {:.4f} {:.4f}"\n'
                        .format(t, nid, x, y, speed))

    lines = sum(1 for _ in open(out_file))
    print("  Written {} ({:,} lines, {} nodes)".format(out_file, lines, num_nodes))

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--fcd",      default="../output/sumo_fcd.xml")
    ap.add_argument("--out",      default="vanetmobility.tcl")
    ap.add_argument("--sample",   action="store_true")
    ap.add_argument("--simtime",  type=float, default=200.0)
    ap.add_argument("--numnodes", type=int,   default=18,
                    help="Tong so node (phai khop voi numNodes trong NS-3)")
    args = ap.parse_args()

    if args.sample or not os.path.exists(args.fcd):
        # Sinh toc do ngau nhien dua tren so node, chia doi 2 lan
        random.seed(42)
        n_atob = args.numnodes // 2 + args.numnodes % 2
        n_btoa = args.numnodes // 2
        speeds_ab = [random.uniform(23.0, 33.0) for _ in range(n_atob)]
        speeds_ba = [random.uniform(23.0, 33.0) for _ in range(n_btoa)]
        sample(args.out, args.simtime, args.numnodes, speeds_ab, speeds_ba)
    else:
        # Khi convert tu FCD, xay dung vehicle_map dong tu FCD
        tree = ET.parse(args.fcd)
        root = tree.getroot()
        vids = []
        for ts in root.findall("timestep"):
            for v in ts.findall("vehicle"):
                vid = v.get("id", "")
                if vid not in vids:
                    vids.append(vid)
        vehicle_map = {vid: i for i, vid in enumerate(vids)}
        num_nodes = min(len(vids), args.numnodes)
        convert(args.fcd, args.out, num_nodes, vehicle_map)