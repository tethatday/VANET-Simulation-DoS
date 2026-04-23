with open("osm.passenger.trips.xml", "w", encoding="utf-8") as f:
    f.write('''<?xml version="1.0" encoding="UTF-8"?>
<routes xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="http://sumo.dlr.de/xsd/routes_file.xsd">

    <vType id="sedan"   vClass="passenger" color="0,100,255"   length="4.5" width="1.8"  minGap="2.5" accel="2.6" decel="4.5" sigma="0.4" maxSpeed="33.333" guiShape="passenger"/>
    <vType id="suv"     vClass="passenger" color="0,180,255"   length="4.8" width="1.95" minGap="2.5" accel="2.4" decel="4.2" sigma="0.4" maxSpeed="33.333" guiShape="passenger"/>
    <vType id="pickup"  vClass="passenger" color="255,140,0"   length="5.3" width="1.9"  minGap="3.0" accel="2.0" decel="4.0" sigma="0.45" maxSpeed="27.778" guiShape="passenger"/>
    <vType id="minivan" vClass="passenger" color="160,32,240"  length="4.6" width="1.85" minGap="2.5" accel="2.2" decel="4.0" sigma="0.4"  maxSpeed="27.778" guiShape="passenger"/>

    <route id="route_AtoB" edges="AtoB"/>

    <route id="route_BtoA" edges="BtoA"/>

    <vehicle id="sedan_00"  type="sedan"   route="route_AtoB" depart="0.00"  departLane="0" departPos="0"   departSpeed="max"/>
    <vehicle id="sedan_10"  type="sedan"   route="route_BtoA" depart="0.00"  departLane="0" departPos="0"   departSpeed="max"/>

    <vehicle id="sedan_01"  type="sedan"   route="route_AtoB" depart="2.00"  departLane="0" departPos="0"   departSpeed="max"/>
    <vehicle id="sedan_11"  type="sedan"   route="route_BtoA" depart="2.00"  departLane="0" departPos="0"   departSpeed="max"/>

    <vehicle id="sedan_02"  type="sedan"   route="route_AtoB" depart="4.00"  departLane="0" departPos="0"   departSpeed="max"/>
    <vehicle id="sedan_12"  type="sedan"   route="route_BtoA" depart="4.00"  departLane="0" departPos="0"   departSpeed="max"/>

    <vehicle id="sedan_03"  type="sedan"   route="route_AtoB" depart="6.00"  departLane="0" departPos="0"   departSpeed="max"/>
    <vehicle id="suv_10"    type="suv"     route="route_BtoA" depart="6.00"  departLane="0" departPos="0"   departSpeed="max"/>

    <vehicle id="suv_00"    type="suv"     route="route_AtoB" depart="8.00"  departLane="0" departPos="0"   departSpeed="max"/>
    <vehicle id="suv_11"    type="suv"     route="route_BtoA" depart="8.00"  departLane="0" departPos="0"   departSpeed="max"/>

    <vehicle id="suv_01"    type="suv"     route="route_AtoB" depart="10.00" departLane="0" departPos="0"   departSpeed="max"/>
    <vehicle id="pickup_10" type="pickup"  route="route_BtoA" depart="10.00" departLane="0" departPos="0"   departSpeed="max"/>

    <vehicle id="pickup_00" type="pickup"  route="route_AtoB" depart="12.00" departLane="0" departPos="0"   departSpeed="max"/>
    <vehicle id="pickup_11" type="pickup"  route="route_BtoA" depart="12.00" departLane="0" departPos="0"   departSpeed="max"/>

    <vehicle id="pickup_01" type="pickup"  route="route_AtoB" depart="14.00" departLane="0" departPos="0"   departSpeed="max"/>
    <vehicle id="minivan_10" type="minivan" route="route_BtoA" depart="14.00" departLane="0" departPos="0"  departSpeed="max"/>

    <vehicle id="minivan_00" type="minivan" route="route_AtoB" depart="16.00" departLane="0" departPos="0"  departSpeed="max"/>
    <vehicle id="minivan_11" type="minivan" route="route_BtoA" depart="16.00" departLane="0" departPos="0"  departSpeed="max"/>

</routes>
''')

print("[OK] Da tao file xe: osm.passenger.trips.xml")
print("     Lan 1 (A→B): 9 xe | Lan 2 (B→A): 9 xe")