// =============================================================
// VANET DoS Experiment — Beacon Timer + PHY Fixed
// =============================================================
#include "ns3/core-module.h"
#include "ns3/network-module.h"
#include "ns3/mobility-module.h"
#include "ns3/wifi-module.h"
#include "ns3/internet-module.h"
#include "ns3/applications-module.h"
#include "ns3/netanim-module.h"
#include <iomanip>
#include <fstream>
#include <sstream>

using namespace ns3;

static const uint32_t NORM_SIZE = 400;
static const uint32_t DOS_SIZE  = 1024;
static const uint16_t BCN_PORT = 9;
static const uint16_t DOS_PORT = 9999;

static uint32_t g_txBeacon=0;
static uint32_t g_rxBeacon=0;
static uint64_t g_rxBeaconBytes=0;

static std::ofstream tsFile;
static uint64_t g_lastTx = 0, g_lastRx = 0, g_lastRxBytes = 0;
static uint32_t g_N = 0;
static double g_coverage_ratio = 1.0;

void LogStats() {
  if (!tsFile.is_open()) return;
  uint64_t tx = g_txBeacon, rx = g_rxBeacon, rxBytes = g_rxBeaconBytes;
  double tp = (rxBytes - g_lastRxBytes) * 8.0 / (10.0 * 1000000.0);
  uint64_t expected = (tx - g_lastTx) * (g_N - 1);
  if (expected == 0) expected = 1;
  double pl = (expected > (rx - g_lastRx)) ? 100.0 * (expected - (rx - g_lastRx)) / (double)expected : 0.0;
  tsFile << Simulator::Now().GetSeconds() << "," << tp << "," << pl << "\n";
  g_lastTx = tx; g_lastRx = rx; g_lastRxBytes = rxBytes;
}

class BeaconSender : public Application
{
public:
  BeaconSender() {}
  virtual ~BeaconSender() {}
  void Setup(Ptr<Socket> socket, double interval) {
    m_socket = socket;
    m_interval = interval;
  }
private:
  virtual void StartApplication() {
    m_socket->SetAllowBroadcast(true); // KHẮC PHỤC 1: Bắt buộc cấp quyền Broadcast
    m_socket->Bind();
    m_socket->Connect(InetSocketAddress(Ipv4Address("10.1.1.255"), BCN_PORT));
    SendPacket();
  }
  virtual void StopApplication() {
    if (m_sendEvent.IsRunning()) Simulator::Cancel(m_sendEvent);
    m_socket->Close();
  }
  void SendPacket() {
    Ptr<Packet> p = Create<Packet>(NORM_SIZE);
    g_txBeacon++; // KHẮC PHỤC 2: Đếm trực tiếp số gói tin gửi đi tại đây
    m_socket->Send(p);
    m_sendEvent = Simulator::Schedule(Seconds(m_interval), &BeaconSender::SendPacket, this);
  }
  Ptr<Socket> m_socket;
  double m_interval;
  EventId m_sendEvent;
};

void SinkRxCb(Ptr<const Packet> p, const Address&) {
  if (p->GetSize() == NORM_SIZE) {
    g_rxBeacon++;
    g_rxBeaconBytes += p->GetSize();
  }
}

struct Res { double tp, pl; uint32_t txN, rxN; };

Res runSim(bool withDos)
{
  g_txBeacon=0; g_rxBeacon=0; g_rxBeaconBytes=0;
  g_lastTx = g_lastRx = g_lastRxBytes = 0;
  const uint32_t N = 40;
  const double simTime = 200.0;

  NodeContainer nodes; nodes.Create(N);
  Ns2MobilityHelper ns2("vanetmobility.tcl"); ns2.Install();

  YansWifiChannelHelper ch;
  ch.SetPropagationDelay("ns3::ConstantSpeedPropagationDelayModel");
  ch.AddPropagationLoss("ns3::RangePropagationLossModel", "MaxRange", DoubleValue(300.0));
  YansWifiPhyHelper phy = YansWifiPhyHelper::Default();
  phy.SetChannel(ch.Create());
  phy.Set("TxPowerStart", DoubleValue(33.0));
  phy.Set("TxPowerEnd", DoubleValue(33.0));

  WifiHelper wifi;
  wifi.SetStandard(WIFI_PHY_STANDARD_80211_10MHZ);
  WifiMacHelper mac; mac.SetType("ns3::OcbWifiMac");
  wifi.SetRemoteStationManager("ns3::ConstantRateWifiManager", "DataMode", StringValue("OfdmRate6MbpsBW10MHz"), "ControlMode", StringValue("OfdmRate6MbpsBW10MHz"));
  NetDeviceContainer devs = wifi.Install(phy, mac, nodes);

  InternetStackHelper internet; internet.Install(nodes);
  Ipv4AddressHelper addr; addr.SetBase("10.1.1.0","255.255.255.0"); addr.Assign(devs);

  PacketSinkHelper sink("ns3::UdpSocketFactory", InetSocketAddress(Ipv4Address::GetAny(), BCN_PORT));
  ApplicationContainer sinkApps;
  for (uint32_t i = 0; i < N; ++i) sinkApps.Add(sink.Install(nodes.Get(i)));
  sinkApps.Start(Seconds(0.5));

  // --- Beacon timer ---
  for (uint32_t i = 0; i < N; ++i) {
    if (withDos && i == 0) continue;
    Ptr<Socket> sock = Socket::CreateSocket(nodes.Get(i), UdpSocketFactory::GetTypeId());
    Ptr<BeaconSender> app = CreateObject<BeaconSender>();
    app->Setup(sock, 0.100);
    nodes.Get(i)->AddApplication(app);
    app->SetStartTime(Seconds(1.0 + 0.001*i));
    app->SetStopTime(Seconds(simTime - 1.0));
  }

  // --- DoS flood (giu nguyen OnOffApplication de tan cong manh) ---
  if (withDos) {
    OnOffHelper flood("ns3::UdpSocketFactory", InetSocketAddress(Ipv4Address("10.1.1.255"), DOS_PORT));
    flood.SetAttribute("DataRate", StringValue("7Mbps"));
    flood.SetAttribute("PacketSize", UintegerValue(DOS_SIZE));
    flood.SetAttribute("OnTime", StringValue("ns3::ConstantRandomVariable[Constant=1.0]"));
    flood.SetAttribute("OffTime", StringValue("ns3::ConstantRandomVariable[Constant=0.0]"));
    auto da = flood.Install(nodes.Get(0));
    da.Start(Seconds(1.5));
    da.Stop(Seconds(simTime - 1.0));
  }

  // --- Callbacks ---
  for (uint32_t i = 0; i < N; ++i) {
    std::ostringstream rx;
    rx << "/NodeList/" << i << "/ApplicationList/*/$ns3::PacketSink/Rx";
    Config::ConnectWithoutContext(rx.str(), MakeCallback(&SinkRxCb));
  }

  // ---- Timeseries log ----
  g_N = N;
  double coverage_ratio = std::min(1.0, (2.0 * 300.0) / 2000.0);
  g_coverage_ratio = coverage_ratio;

  if (!withDos) {
    tsFile.open("timeseries_normal.csv", std::ios::out);
    tsFile << "Time,Throughput,PacketLoss\n";
  } else {
    tsFile.open("timeseries_dos.csv", std::ios::out);
    tsFile << "Time,Throughput,PacketLoss\n";
  }

  for (double t = 10.0; t < simTime; t += 10.0) {
    Simulator::Schedule(Seconds(t), &LogStats);
  }

  Simulator::Stop(Seconds(simTime));
  Simulator::Run();
  Simulator::Destroy();

  Res r;
  r.txN = g_txBeacon; r.rxN = g_rxBeacon;
  double effTime = simTime - 2.0;
  r.tp = effTime > 0 ? (g_rxBeaconBytes * 8.0) / (effTime * 1000000.0) : 0;

  uint64_t expRx = (uint64_t)g_txBeacon * (N - 1);
  if (expRx > g_rxBeacon)
    r.pl = 100.0 * (expRx - g_rxBeacon) / (double)expRx;
  else
    r.pl = 0.0;

  if (tsFile.is_open()) tsFile.close();
  return r;
}

int main(int argc, char* argv[])
{
  Res r1 = runSim(false);
  Res r2 = runSim(true);

  std::cout << std::fixed << std::setprecision(4);
  std::cout << "\n========== THAM SO DAU VAO ==========\n";
  std::cout << "So xe                : " << 40 << "\n";
  std::cout << "Thoi gian mo phong   : " << 200 << " s\n";
  std::cout << "Chuan WiFi           : " << "80211P" << "\n";
  std::cout << "Pham vi truyen       : " << "300.0" << " m\n";
  std::cout << "=========================================\n\n";

  std::cout << "========== KET QUA THONG KE ==========\n";
  std::cout << "--------------------------------------------------\n";
  std::cout << "Trang thai         Throughput(Mbps)   PacketLoss(%)\n";
  std::cout << "--------------------------------------------------\n";
  std::cout << "Binh thuong        " << std::setw(10) << r1.tp << "        " << std::setw(10) << r1.pl << "\n";
  std::cout << "Co DoS             " << std::setw(10) << r2.tp << "        " << std::setw(10) << r2.pl << "\n";
  std::cout << "=========================================\n";

  std::ofstream csv("results.csv", std::ios::app);
  csv << "scenario_40," << r1.tp << "," << r1.pl << "," << r2.tp << "," << r2.pl << "\n";
  csv.close();

  return 0;
}