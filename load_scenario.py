#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys, os, random, argparse

try:
    import yaml
except ImportError:
    print("[LOI] sudo apt install python3-yaml"); sys.exit(1)

def load_cfg(path):
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def gen_trips(cfg, out_path):
    sc = cfg["scenario"]
    veh = cfg["vehicle"]
    dist = veh["distribution"]
    spd = veh["speed"]
    acc = veh["accel"]
    dec = veh["decel"]
    
    colors = {"sedan": "0,100,255", "suv": "0,180,255",
              "pickup": "255,140,0", "minivan": "160,32,240"}
    lengths = {"sedan": 4.5, "suv": 4.8, "pickup": 5.3, "minivan": 4.6}
    widths  = {"sedan": 1.8, "suv": 1.95, "pickup": 1.9, "minivan": 1.85}

    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<routes xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
             'xsi:noNamespaceSchemaLocation="http://sumo.dlr.de/xsd/routes_file.xsd">', '']

    for vt in ["sedan", "suv", "pickup", "minivan"]:
        lines.append('    <vType id="{}" vClass="passenger" color="{}" '
                     'length="{}" width="{}" minGap="2.5" accel="{}" decel="{}" '
                     'sigma="0.5" maxSpeed="{}" guiShape="passenger"/>'.format(
            vt, colors[vt], lengths[vt], widths[vt],
            acc[vt]["max"], dec[vt]["max"], spd[vt]["max"]))

    lines += ['', '    <route id="route_AtoB" edges="AtoB"/>',
              '    <route id="route_BtoA" edges="BtoA"/>', '']

    random.seed(42)
    depart_time = 0.0
    idx_A = idx_B = 0
    for vt in ["sedan", "suv", "pickup", "minivan"]:
        for i in range(dist.get(vt, 0)):
            v_init = random.uniform(spd[vt]["min"], spd[vt]["max"])
            if i % 2 == 0:
                vid, route = "{}_A{:02d}".format(vt, idx_A), "route_AtoB"
                idx_A += 1
            else:
                vid, route = "{}_B{:02d}".format(vt, idx_B), "route_BtoA"
                idx_B += 1
            lines.append('    <vehicle id="{}" type="{}" route="{}" '
                         'depart="{:.2f}" departLane="0" departPos="0" '
                         'departSpeed="{:.2f}"/>'.format(
                vid, vt, route, depart_time, v_init))
            depart_time += 2.0

    lines += ['', '</routes>']
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("[OK] trips: {}".format(out_path))

def gen_tcl(cfg, out_path):
    sc = cfg["scenario"]
    road = cfg["road"]
    veh = cfg["vehicle"]
    dist = veh["distribution"]
    spd = veh["speed"]
    sim_time = sc["sim_time"]
    road_len = road["length"]

    Y_OFFSET = 100.0
    LANE1_Y = road.get("lane_y_AtoB", -1.6) + Y_OFFSET
    LANE2_Y = road.get("lane_y_BtoA",  1.6) + Y_OFFSET

    random.seed(42)
    node_cfg = []
    for vt in ["sedan", "suv", "pickup", "minivan"]:
        for i in range(dist.get(vt, 0)):
            v = random.uniform(spd[vt]["min"], spd[vt]["max"])
            nid = len(node_cfg)
            if i % 2 == 0:
                x0 = -(nid // 2 * 50.0)
                node_cfg.append((v, LANE1_Y, x0, road_len))
            else:
                x0 = road_len + (nid // 2 * 50.0)
                node_cfg.append((v, LANE2_Y, x0, 0.0))

    dt = 0.5
    lines = ["# TCL - {} node".format(sc["num_vehicles"]), "",
             "# --- Initial positions ---"]
    for i, (v, y, x0, x1) in enumerate(node_cfg):
        lines += ["$node_({}) set X_ {:.4f}".format(i, x0),
                  "$node_({}) set Y_ {:.4f}".format(i, y),
                  "$node_({}) set Z_ 0.0000".format(i)]
    lines.append("\n# --- Waypoints ---")
    for i, (v, y, x0, x1) in enumerate(node_cfg):
        x, t = x0, 0.0
        going = (x1 > x0)
        while t <= sim_time:
            lines.append('$ns_ at {:.2f} "$node_({}) setdest {:.4f} {:.4f} {:.4f}"'
                         .format(t, i, x, y, v))
            if going:
                x = min(x + v * dt, x1)
                if x >= x1:
                    lines.append('$ns_ at {:.2f} "$node_({}) setdest {:.4f} {:.4f} 0.0"'
                                 .format(t + dt, i, x1, y))
                    break
            else:
                x = max(x - v * dt, x1)
                if x <= x1:
                    lines.append('$ns_ at {:.2f} "$node_({}) setdest {:.4f} {:.4f} 0.0"'
                                 .format(t + dt, i, x1, y))
                    break
            t += dt

    with open(out_path, "w") as f:
        f.write("\n".join(lines))
    print("[OK] tcl: {}".format(out_path))

def gen_ns3(cfg, out_path):
    sc = cfg["scenario"]
    road = cfg["road"]
    net = cfg.get("vanet", {})
    N = sc["num_vehicles"]
    T = sc["sim_time"]
    road_len = road["length"]
    sc_name = sc["name"]

    wifi_std = net.get("wifi_standard", "80211p").lower()
    data_rate = net.get("data_rate", "OfdmRate6MbpsBW10MHz")
    tx_range = net.get("tx_range", 300.0)
    NORM_PKT = net.get("packet_size", 400)
    beacon_interval = net.get("beacon_interval", 0.1)
    dos_rate = net.get("dos_data_rate", "20Mbps")
    loss_model = net.get("loss_model", "nakagami")
    port = net.get("port", 9)

    DOS_PKT = 1024
    BCN_PORT = port
    DOS_PORT = 9999

    L = []
    def w(s=""): L.append(s)

    w("// =============================================================")
    w("// VANET DoS Experiment — Beacon Timer + PHY Fixed")
    w("// =============================================================")
    w('#include "ns3/core-module.h"')
    w('#include "ns3/network-module.h"')
    w('#include "ns3/mobility-module.h"')
    w('#include "ns3/wifi-module.h"')
    w('#include "ns3/internet-module.h"')
    w('#include "ns3/applications-module.h"')
    w('#include "ns3/netanim-module.h"')
    w('#include <iomanip>')
    w('#include <fstream>')
    w('#include <sstream>')
    w()
    w("using namespace ns3;")
    w()
    w("static const uint32_t NORM_SIZE = {};".format(NORM_PKT))
    w("static const uint32_t DOS_SIZE  = {};".format(DOS_PKT))
    w("static const uint16_t BCN_PORT = {};".format(BCN_PORT))
    w("static const uint16_t DOS_PORT = {};".format(DOS_PORT))
    w()
    w("static uint32_t g_txBeacon=0;")
    w("static uint32_t g_rxBeacon=0;")
    w("static uint64_t g_rxBeaconBytes=0;")
    w()
    w("static std::ofstream tsFile;")
    w("static uint64_t g_lastTx = 0, g_lastRx = 0, g_lastRxBytes = 0;")
    w("static uint32_t g_N = 0;")
    w("static double g_coverage_ratio = 1.0;")
    w()
    w("void LogStats() {")
    w("  if (!tsFile.is_open()) return;")
    w("  uint64_t tx = g_txBeacon, rx = g_rxBeacon, rxBytes = g_rxBeaconBytes;")
    w("  double tp = (rxBytes - g_lastRxBytes) * 8.0 / (10.0 * 1000000.0);")
    w("  uint64_t expected = (tx - g_lastTx) * (g_N - 1);")
    w("  if (expected == 0) expected = 1;")
    w("  double pl = (expected > (rx - g_lastRx)) ? 100.0 * (expected - (rx - g_lastRx)) / (double)expected : 0.0;")
    w("  tsFile << Simulator::Now().GetSeconds() << \",\" << tp << \",\" << pl << \"\\n\";")
    w("  g_lastTx = tx; g_lastRx = rx; g_lastRxBytes = rxBytes;")
    w("}")
    w()
    w("class BeaconSender : public Application")
    w("{")
    w("public:")
    w("  BeaconSender() {}")
    w("  virtual ~BeaconSender() {}")
    w("  void Setup(Ptr<Socket> socket, double interval) {")
    w("    m_socket = socket;")
    w("    m_interval = interval;")
    w("  }")
    w("private:")
    w("  virtual void StartApplication() {")
    w("    m_socket->SetAllowBroadcast(true); // KHẮC PHỤC 1: Bắt buộc cấp quyền Broadcast")
    w("    m_socket->Bind();")
    w("    m_socket->Connect(InetSocketAddress(Ipv4Address(\"10.1.1.255\"), BCN_PORT));")
    w("    SendPacket();")
    w("  }")
    w("  virtual void StopApplication() {")
    w("    if (m_sendEvent.IsRunning()) Simulator::Cancel(m_sendEvent);")
    w("    m_socket->Close();")
    w("  }")
    w("  void SendPacket() {")
    w("    Ptr<Packet> p = Create<Packet>(NORM_SIZE);")
    w("    g_txBeacon++; // KHẮC PHỤC 2: Đếm trực tiếp số gói tin gửi đi tại đây")
    w("    m_socket->Send(p);")
    w("    m_sendEvent = Simulator::Schedule(Seconds(m_interval), &BeaconSender::SendPacket, this);")
    w("  }")
    w("  Ptr<Socket> m_socket;")
    w("  double m_interval;")
    w("  EventId m_sendEvent;")
    w("};")
    w()
    w("void SinkRxCb(Ptr<const Packet> p, const Address&) {")
    w("  if (p->GetSize() == NORM_SIZE) {")
    w("    g_rxBeacon++;")
    w("    g_rxBeaconBytes += p->GetSize();")
    w("  }")
    w("}")
    w()
    w("struct Res { double tp, pl; uint32_t txN, rxN; };")
    w()
    w("Res runSim(bool withDos)")
    w("{")
    w("  g_txBeacon=0; g_rxBeacon=0; g_rxBeaconBytes=0;")
    w("  g_lastTx = g_lastRx = g_lastRxBytes = 0;")
    w("  const uint32_t N = {:d};".format(N))
    w("  const double simTime = {:.1f};".format(T))
    w()
    w('  NodeContainer nodes; nodes.Create(N);')
    w('  Ns2MobilityHelper ns2("vanetmobility.tcl"); ns2.Install();')
    w()
    w("  YansWifiChannelHelper ch;")
    w('  ch.SetPropagationDelay("ns3::ConstantSpeedPropagationDelayModel");')
    if loss_model == "range":
        w('  ch.AddPropagationLoss("ns3::RangePropagationLossModel", "MaxRange", DoubleValue({:.1f}));'.format(tx_range))
    else:
        w('  ch.AddPropagationLoss("ns3::LogDistancePropagationLossModel", "Exponent", DoubleValue(2.5));')
        w('  ch.AddPropagationLoss("ns3::NakagamiPropagationLossModel", "m0", DoubleValue(3.0), "m1", DoubleValue(3.0), "m2", DoubleValue(3.0));')
    
    w("  YansWifiPhyHelper phy = YansWifiPhyHelper::Default();")
    w("  phy.SetChannel(ch.Create());")
    w('  phy.Set("TxPowerStart", DoubleValue(33.0));')
    w('  phy.Set("TxPowerEnd", DoubleValue(33.0));')
    w()
    w("  WifiHelper wifi;")
    w("  wifi.SetStandard(WIFI_PHY_STANDARD_80211_10MHZ);")
    w('  WifiMacHelper mac; mac.SetType("ns3::OcbWifiMac");')
    w('  wifi.SetRemoteStationManager("ns3::ConstantRateWifiManager", "DataMode", StringValue("{}"), "ControlMode", StringValue("{}"));'.format(data_rate, data_rate))
    w("  NetDeviceContainer devs = wifi.Install(phy, mac, nodes);")
    w()
    w("  InternetStackHelper internet; internet.Install(nodes);")
    w('  Ipv4AddressHelper addr; addr.SetBase("10.1.1.0","255.255.255.0"); addr.Assign(devs);')
    w()
    w('  PacketSinkHelper sink("ns3::UdpSocketFactory", InetSocketAddress(Ipv4Address::GetAny(), BCN_PORT));')
    w("  ApplicationContainer sinkApps;")
    w("  for (uint32_t i = 0; i < N; ++i) sinkApps.Add(sink.Install(nodes.Get(i)));")
    w("  sinkApps.Start(Seconds(0.5));")
    w()
    w("  // --- Beacon timer ---")
    w("  for (uint32_t i = 0; i < N; ++i) {")
    w("    if (withDos && i == 0) continue;")
    w("    Ptr<Socket> sock = Socket::CreateSocket(nodes.Get(i), UdpSocketFactory::GetTypeId());")
    w("    Ptr<BeaconSender> app = CreateObject<BeaconSender>();")
    w("    app->Setup(sock, {:.3f});".format(beacon_interval))
    w("    nodes.Get(i)->AddApplication(app);")
    w("    app->SetStartTime(Seconds(1.0 + 0.001*i));")
    w("    app->SetStopTime(Seconds(simTime - 1.0));")
    w("  }")
    w()
    w("  // --- DoS flood (giu nguyen OnOffApplication de tan cong manh) ---")
    w("  if (withDos) {")
    w('    OnOffHelper flood("ns3::UdpSocketFactory", InetSocketAddress(Ipv4Address("10.1.1.255"), DOS_PORT));')
    w('    flood.SetAttribute("DataRate", StringValue("{}"));'.format(dos_rate))
    w("    flood.SetAttribute(\"PacketSize\", UintegerValue(DOS_SIZE));")
    w('    flood.SetAttribute("OnTime", StringValue("ns3::ConstantRandomVariable[Constant=1.0]"));')
    w('    flood.SetAttribute("OffTime", StringValue("ns3::ConstantRandomVariable[Constant=0.0]"));')
    w("    auto da = flood.Install(nodes.Get(0));")
    w("    da.Start(Seconds(1.5));")
    w("    da.Stop(Seconds(simTime - 1.0));")
    w("  }")
    w()
    w("  // --- Callbacks ---")
    w("  for (uint32_t i = 0; i < N; ++i) {")
    w("    std::ostringstream rx;")
    w('    rx << "/NodeList/" << i << "/ApplicationList/*/$ns3::PacketSink/Rx";')
    w("    Config::ConnectWithoutContext(rx.str(), MakeCallback(&SinkRxCb));")
    w("  }")
    w()
    w("  // ---- Timeseries log ----")
    w("  g_N = N;")
    w("  double coverage_ratio = std::min(1.0, (2.0 * {:.1f}) / {:.1f});".format(tx_range, road_len))
    w("  g_coverage_ratio = coverage_ratio;")
    w()
    w("  if (!withDos) {")
    w("    tsFile.open(\"timeseries_normal.csv\", std::ios::out);")
    w("    tsFile << \"Time,Throughput,PacketLoss\\n\";")
    w("  } else {")
    w("    tsFile.open(\"timeseries_dos.csv\", std::ios::out);")
    w("    tsFile << \"Time,Throughput,PacketLoss\\n\";")
    w("  }")
    w()
    w("  for (double t = 10.0; t < simTime; t += 10.0) {")
    w("    Simulator::Schedule(Seconds(t), &LogStats);")
    w("  }")
    w()
    w("  Simulator::Stop(Seconds(simTime));")
    w("  Simulator::Run();")
    w("  Simulator::Destroy();")
    w()
    w("  Res r;")
    w("  r.txN = g_txBeacon; r.rxN = g_rxBeacon;")
    w("  double effTime = simTime - 2.0;")
    w("  r.tp = effTime > 0 ? (g_rxBeaconBytes * 8.0) / (effTime * 1000000.0) : 0;")
    w()
    w("  uint64_t expRx = (uint64_t)g_txBeacon * (N - 1);")
    w("  if (expRx > g_rxBeacon)")
    w("    r.pl = 100.0 * (expRx - g_rxBeacon) / (double)expRx;")
    w("  else")
    w("    r.pl = 0.0;")
    w()
    w("  if (tsFile.is_open()) tsFile.close();")
    w("  return r;")
    w("}")
    w()
    w("int main(int argc, char* argv[])")
    w("{")
    w("  Res r1 = runSim(false);")
    w("  Res r2 = runSim(true);")
    w()
    w("  std::cout << std::fixed << std::setprecision(4);")
    w('  std::cout << "\\n========== THAM SO DAU VAO ==========\\n";')
    w('  std::cout << "So xe                : " << {:d} << "\\n";'.format(N))
    w('  std::cout << "Thoi gian mo phong   : " << {:d} << " s\\n";'.format(int(T)))
    w('  std::cout << "Chuan WiFi           : " << "{:s}" << "\\n";'.format(wifi_std.upper()))
    w('  std::cout << "Pham vi truyen       : " << "{:.1f}" << " m\\n";'.format(tx_range))
    w('  std::cout << "=========================================\\n\\n";')
    w()
    w('  std::cout << "========== KET QUA THONG KE ==========\\n";')
    w('  std::cout << "--------------------------------------------------\\n";')
    w('  std::cout << "Trang thai         Throughput(Mbps)   PacketLoss(%)\\n";')
    w('  std::cout << "--------------------------------------------------\\n";')
    w('  std::cout << "Binh thuong        " << std::setw(10) << r1.tp << "        " << std::setw(10) << r1.pl << "\\n";')
    w('  std::cout << "Co DoS             " << std::setw(10) << r2.tp << "        " << std::setw(10) << r2.pl << "\\n";')
    w('  std::cout << "=========================================\\n";')
    w()
    w('  std::ofstream csv("results.csv", std::ios::app);')
    w('  csv << "{}," << r1.tp << "," << r1.pl << "," << r2.tp << "," << r2.pl << "\\n";'.format(sc_name))
    w('  csv.close();')
    w()
    w("  return 0;")
    w("}")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    print("[OK] ns3: {} (Final stable version with timeseries)".format(out_path))

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("scenario")
    ap.add_argument("--trips", default="osm.passenger.trips.xml")
    ap.add_argument("--tcl",   default="vanetmobility.tcl")
    ap.add_argument("--ns3",   default="vanet-highway-vn.cc")
    args = ap.parse_args()

    if not os.path.exists(args.scenario):
        print("[LOI] Không tìm thấy file: {}".format(args.scenario))
        sys.exit(1)

    cfg = load_cfg(args.scenario)
    gen_trips(cfg, args.trips)
    gen_tcl(cfg, args.tcl)
    gen_ns3(cfg, args.ns3)
    print("--- Hoàn tất ---")