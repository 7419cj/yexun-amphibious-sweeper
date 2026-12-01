# Fill with AS5600 raw readings measured with feeler gauges at 0 and 2.4 mm.
# The shorter angular arc between the stops must be below 180 degrees.
ANGLE_ZERO=None
ANGLE_2P4=None
SHUNT_OHM=None  # Read marking on the actual INA219 board, then verify against a meter.

# Set True on the inflatable variant. GPIO41 must receive the independent READY signal.
AIR_READY_REQUIRED=False
RUN_OK_PIN=38  # Legacy wiring. Signal board A1 uses GPIO42.
